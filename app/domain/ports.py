"""What the application needs from the outside world.

To support another database, implement these repositories and add them to the
contract tests. Each method is atomic; methods describe behavior, never SQL.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.domain.models import (
    Comment,
    Identity,
    Member,
    Note,
    NoteFilter,
    NoteSummary,
    Page,
    Role,
    Team,
    TeamMembership,
    User,
)

type Clock = Callable[[], datetime]


class TokenVerifier(Protocol):
    def verify(self, token: str) -> Identity:
        """Raise InvalidToken unless the token is genuine, current and meant for us."""


class UserRepository(Protocol):
    def get(self, user_id: UUID) -> User | None: ...

    def get_by_email(self, email: str) -> User | None: ...

    def get_by_subject(self, subject: str) -> User | None: ...

    def add(self, user: User) -> None:
        """Raise DuplicateUser if the email or subject is taken."""

    def link(self, user: User) -> None:
        """Save the user's subject and name. Raise DuplicateUser if already linked."""

    def change_email(self, user_id: UUID, email: str) -> None:
        """Change a linked user's email.

        If that address was invited but never signed in, the user takes over its team
        memberships, keeping the higher role where both are in a team. Raise
        DuplicateUser if the address belongs to another linked user.
        """


class TeamRepository(Protocol):
    def create(self, team: Team, admin_id: UUID) -> None: ...

    def ensure(self, team: Team) -> None:
        """Create the team, with no members, unless it exists."""

    def teams_of(self, user_id: UUID) -> tuple[TeamMembership, ...]:
        """Ordered by team name."""

    def role_of(self, team_id: UUID, user_id: UUID) -> Role | None: ...

    def members(self, team_id: UUID, *, limit: int, offset: int) -> Page[Member]:
        """Ordered by email."""

    def add_member(self, team_id: UUID, user_id: UUID, role: Role) -> None:
        """Raise AlreadyMember if they are in the team."""

    def change_role(self, team_id: UUID, user_id: UUID, role: Role) -> None:
        """Raise NotFound, or LastAdmin if the team would have no admin."""

    def remove_member(self, team_id: UUID, user_id: UUID) -> None:
        """Raise NotFound, or LastAdmin if the team would have no admin."""


class NoteRepository(Protocol):
    """Deleted notes behave as if they do not exist."""

    def add(self, note: Note) -> None: ...

    def get(self, note_id: UUID) -> Note | None: ...

    def search(
        self, viewer_id: UUID, team_ids: frozenset[UUID], criteria: NoteFilter
    ) -> Page[NoteSummary]:
        """The viewer's private notes plus those of `team_ids`, latest update first.

        `criteria.text` matches notes containing every word, ignoring case.
        """

    def update(self, note: Note, *, expected_version: int) -> None:
        """Raise VersionConflict unless the stored version is `expected_version`."""

    def delete(self, note_id: UUID, deleted_at: datetime) -> None: ...


class CommentRepository(Protocol):
    """Deleted comments behave as if they do not exist."""

    def add(self, comment: Comment) -> None: ...

    def get(self, note_id: UUID, comment_id: UUID) -> Comment | None: ...

    def list(self, note_id: UUID, *, limit: int, offset: int) -> Page[Comment]:
        """Oldest first."""

    def update(self, comment: Comment) -> None: ...

    def delete(self, comment_id: UUID, deleted_at: datetime) -> None: ...


@dataclass(frozen=True, slots=True)
class Repositories:
    users: UserRepository
    teams: TeamRepository
    notes: NoteRepository
    comments: CommentRepository
