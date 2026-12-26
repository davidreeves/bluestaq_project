"""Dictionaries behind the storage ports. Keeps unit tests fast and proves the ports
do not depend on a database."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, fields, replace
from datetime import datetime
from threading import RLock
from uuid import UUID

from app.domain.errors import AlreadyMember, DuplicateUser, LastAdmin, NotFound, VersionConflict
from app.domain.models import (
    Comment,
    Member,
    Note,
    NoteFilter,
    NoteSummary,
    Page,
    Role,
    Team,
    TeamMembership,
    User,
    Visibility,
)
from app.domain.ports import Repositories


@dataclass
class _Store:
    users: dict[UUID, User] = field(default_factory=dict)
    teams: dict[UUID, Team] = field(default_factory=dict)
    roles: dict[tuple[UUID, UUID], Role] = field(default_factory=dict)
    notes: dict[UUID, Note] = field(default_factory=dict)
    comments: dict[UUID, Comment] = field(default_factory=dict)
    lock: RLock = field(default_factory=RLock)


def memory_repositories() -> Repositories:
    store = _Store()
    return Repositories(
        users=MemoryUsers(store),
        teams=MemoryTeams(store),
        notes=MemoryNotes(store),
        comments=MemoryComments(store),
    )


def _page[T](items: Sequence[T], limit: int, offset: int) -> Page[T]:
    return Page(tuple(items[offset : offset + limit]), len(items))


class MemoryUsers:
    def __init__(self, store: _Store) -> None:
        self._store = store

    def get(self, user_id: UUID) -> User | None:
        return self._store.users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        with self._store.lock:
            return next((u for u in self._store.users.values() if u.email == email), None)

    def get_by_subject(self, subject: str) -> User | None:
        with self._store.lock:
            return next((u for u in self._store.users.values() if u.subject == subject), None)

    def add(self, user: User) -> None:
        with self._store.lock:
            if self.get_by_email(user.email) or (
                user.subject is not None and self.get_by_subject(user.subject)
            ):
                raise DuplicateUser("User already exists.")
            self._store.users[user.id] = user

    def link(self, user: User) -> None:
        with self._store.lock:
            taken = user.subject is not None and self.get_by_subject(user.subject)
            if taken or self._store.users[user.id].subject is not None:
                raise DuplicateUser("User is already linked.")
            self._store.users[user.id] = user

    def change_email(self, user_id: UUID, email: str) -> None:
        with self._store.lock:
            holder = self.get_by_email(email)
            if holder is not None and holder.id != user_id:
                if holder.subject is not None:
                    raise DuplicateUser("This email belongs to another account.")
                self._take_over_invitation(holder.id, user_id)
            self._store.users[user_id] = replace(self._store.users[user_id], email=email)

    def _take_over_invitation(self, invited_id: UUID, user_id: UUID) -> None:
        roles = self._store.roles
        for team_id, member_id in list(roles):
            if member_id == invited_id:
                role = roles.pop((team_id, invited_id))
                if role is Role.ADMIN or (team_id, user_id) not in roles:
                    roles[team_id, user_id] = role
        del self._store.users[invited_id]


class MemoryTeams:
    def __init__(self, store: _Store) -> None:
        self._store = store

    def create(self, team: Team, admin_id: UUID) -> None:
        with self._store.lock:
            self._store.teams[team.id] = team
            self._store.roles[team.id, admin_id] = Role.ADMIN

    def ensure(self, team: Team) -> None:
        with self._store.lock:
            self._store.teams.setdefault(team.id, team)

    def teams_of(self, user_id: UUID) -> tuple[TeamMembership, ...]:
        with self._store.lock:
            found = [
                TeamMembership(self._store.teams[team_id], role)
                for (team_id, member_id), role in self._store.roles.items()
                if member_id == user_id
            ]
        return tuple(sorted(found, key=lambda entry: (entry.team.name, entry.team.id)))

    def role_of(self, team_id: UUID, user_id: UUID) -> Role | None:
        return self._store.roles.get((team_id, user_id))

    def members(self, team_id: UUID, *, limit: int, offset: int) -> Page[Member]:
        with self._store.lock:
            found = [
                Member(self._store.users[user_id], role)
                for (member_team_id, user_id), role in self._store.roles.items()
                if member_team_id == team_id
            ]
        return _page(sorted(found, key=lambda member: member.user.email), limit, offset)

    def add_member(self, team_id: UUID, user_id: UUID, role: Role) -> None:
        with self._store.lock:
            if (team_id, user_id) in self._store.roles:
                raise AlreadyMember("They are already in this team.")
            self._store.roles[team_id, user_id] = role

    def change_role(self, team_id: UUID, user_id: UUID, role: Role) -> None:
        with self._store.lock:
            if role is not Role.ADMIN:
                self._require_another_admin(team_id, user_id)
            elif (team_id, user_id) not in self._store.roles:
                raise NotFound("Member not found.")
            self._store.roles[team_id, user_id] = role

    def remove_member(self, team_id: UUID, user_id: UUID) -> None:
        with self._store.lock:
            self._require_another_admin(team_id, user_id)
            del self._store.roles[team_id, user_id]

    def _require_another_admin(self, team_id: UUID, leaving_id: UUID) -> None:
        role = self.role_of(team_id, leaving_id)
        if role is None:
            raise NotFound("Member not found.")
        admins = [
            user_id
            for (member_team_id, user_id), other in self._store.roles.items()
            if member_team_id == team_id and other is Role.ADMIN
        ]
        if admins == [leaving_id]:
            raise LastAdmin("A team must keep at least one admin.")


class MemoryNotes:
    def __init__(self, store: _Store) -> None:
        self._store = store

    def add(self, note: Note) -> None:
        with self._store.lock:
            self._store.notes[note.id] = note

    def get(self, note_id: UUID) -> Note | None:
        return self._store.notes.get(note_id)

    def search(
        self, viewer_id: UUID, team_ids: frozenset[UUID], criteria: NoteFilter
    ) -> Page[NoteSummary]:
        def visible(note: Note) -> bool:
            if note.team_id is None:
                return note.author_id == viewer_id
            return note.team_id in team_ids

        with self._store.lock:
            found = [
                note
                for note in self._store.notes.values()
                if visible(note) and _matches(note, criteria)
            ]
        found.sort(key=lambda note: (note.updated_at, note.id), reverse=True)
        return _page([_summary(note) for note in found], criteria.limit, criteria.offset)

    def update(self, note: Note, *, expected_version: int) -> None:
        with self._store.lock:
            stored = self._store.notes.get(note.id)
            if stored is None or stored.version != expected_version:
                raise VersionConflict("The note has changed. Reload it and try again.")
            self._store.notes[note.id] = note

    def delete(self, note_id: UUID, deleted_at: datetime) -> None:
        with self._store.lock:
            self._store.notes.pop(note_id, None)


def _summary(note: Note) -> NoteSummary:
    return NoteSummary(**{f.name: getattr(note, f.name) for f in fields(NoteSummary)})


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


def _matches(note: Note, criteria: NoteFilter) -> bool:
    return (
        (criteria.team_id is None or note.team_id == criteria.team_id)
        and (
            criteria.visibility is None
            or (criteria.visibility is Visibility.PRIVATE) == (note.team_id is None)
        )
        and (criteria.tag is None or criteria.tag in note.tags)
        and (criteria.text is None or _words(criteria.text) <= _words(f"{note.title} {note.body}"))
    )


class MemoryComments:
    def __init__(self, store: _Store) -> None:
        self._store = store

    def add(self, comment: Comment) -> None:
        with self._store.lock:
            self._store.comments[comment.id] = comment

    def get(self, note_id: UUID, comment_id: UUID) -> Comment | None:
        comment = self._store.comments.get(comment_id)
        return comment if comment is not None and comment.note_id == note_id else None

    def list(self, note_id: UUID, *, limit: int, offset: int) -> Page[Comment]:
        with self._store.lock:
            found = [c for c in self._store.comments.values() if c.note_id == note_id]
        return _page(sorted(found, key=lambda c: (c.created_at, c.id)), limit, offset)

    def update(self, comment: Comment) -> None:
        with self._store.lock:
            if comment.id in self._store.comments:
                self._store.comments[comment.id] = comment

    def delete(self, comment_id: UUID, deleted_at: datetime) -> None:
        with self._store.lock:
            self._store.comments.pop(comment_id, None)
