from dataclasses import replace
from uuid import UUID, uuid4

from app.domain import policies
from app.domain.errors import Forbidden, NotFound, VersionConflict
from app.domain.models import (
    Note,
    NoteChanges,
    NoteDraft,
    NoteFilter,
    NoteSummary,
    Page,
    Unset,
)
from app.domain.ports import Clock, NoteRepository, TeamRepository
from app.services.access import NoteAccess


class NoteService:
    def __init__(
        self, notes: NoteRepository, teams: TeamRepository, access: NoteAccess, clock: Clock
    ) -> None:
        self._notes = notes
        self._teams = teams
        self._access = access
        self._clock = clock

    def create(self, user_id: UUID, draft: NoteDraft) -> Note:
        if draft.team_id is not None:
            self._require_membership(user_id, draft.team_id)
        now = self._clock()
        note = Note(
            id=uuid4(),
            author_id=user_id,
            updated_by=user_id,
            team_id=draft.team_id,
            title=draft.title,
            body=draft.body,
            tags=draft.tags,
            version=1,
            created_at=now,
            updated_at=now,
        )
        self._notes.add(note)
        return note

    def get(self, user_id: UUID, note_id: UUID) -> Note:
        note, _ = self._access.readable_note(user_id, note_id)
        return note

    def search(self, user_id: UUID, criteria: NoteFilter) -> Page[NoteSummary]:
        team_ids = frozenset(entry.team.id for entry in self._teams.teams_of(user_id))
        if criteria.team_id is not None and criteria.team_id not in team_ids:
            raise NotFound("Team not found.")
        return self._notes.search(user_id, team_ids, criteria)

    def update(
        self, user_id: UUID, note_id: UUID, expected_version: int, changes: NoteChanges
    ) -> Note:
        note, _ = self._access.readable_note(user_id, note_id)
        team_id = note.team_id if isinstance(changes.team_id, Unset) else changes.team_id
        if team_id != note.team_id:
            if not policies.can_change_note_team(note, user_id):
                raise Forbidden("Only the note's author can change who it is shared with.")
            if team_id is not None:
                self._require_membership(user_id, team_id)
        if note.version != expected_version:
            raise VersionConflict("The note has changed. Reload it and try again.")

        updated = replace(
            note,
            team_id=team_id,
            title=note.title if isinstance(changes.title, Unset) else changes.title,
            body=note.body if isinstance(changes.body, Unset) else changes.body,
            tags=note.tags if isinstance(changes.tags, Unset) else changes.tags,
            version=note.version + 1,
            updated_by=user_id,
            updated_at=self._clock(),
        )
        # The repository checks the version again, atomically, in case of a race.
        self._notes.update(updated, expected_version=expected_version)
        return updated

    def delete(self, user_id: UUID, note_id: UUID) -> None:
        note, role = self._access.readable_note(user_id, note_id)
        if not policies.can_delete_note(note, user_id, role):
            raise Forbidden("Only the note's author or a team admin can delete it.")
        self._notes.delete(note.id, self._clock())

    def _require_membership(self, user_id: UUID, team_id: UUID) -> None:
        if self._teams.role_of(team_id, user_id) is None:
            raise NotFound("Team not found.")
