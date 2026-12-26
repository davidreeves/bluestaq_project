"""Core concepts. Nothing here knows about HTTP, tokens or databases."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum, StrEnum
from uuid import UUID


class Role(StrEnum):
    MEMBER = "member"
    ADMIN = "admin"


class Visibility(StrEnum):
    PRIVATE = "private"
    TEAM = "team"


class Unset(Enum):
    """Marks a field the caller left out, as opposed to one explicitly set to None."""

    UNSET = "unset"


UNSET = Unset.UNSET


@dataclass(frozen=True, slots=True)
class Page[T]:
    items: tuple[T, ...]
    total: int


@dataclass(frozen=True, slots=True)
class Identity:
    """Who the identity provider says is calling."""

    subject: str
    email: str | None
    email_verified: bool
    name: str | None


@dataclass(frozen=True, slots=True)
class User:
    """`subject` is None until someone who was added by email first signs in."""

    id: UUID
    email: str
    name: str | None = None
    subject: str | None = None


@dataclass(frozen=True, slots=True)
class Team:
    id: UUID
    name: str


@dataclass(frozen=True, slots=True)
class TeamMembership:
    """A team, seen from one of its members."""

    team: Team
    role: Role


@dataclass(frozen=True, slots=True)
class Member:
    """A member, seen from their team."""

    user: User
    role: Role


@dataclass(frozen=True, slots=True)
class DefaultTeam:
    """Single-team deployments: everyone who signs in joins this team."""

    name: str
    admin_email: str

    # Fixed, so renaming the setting never creates a second team.
    ID = UUID("00000000-0000-4000-8000-000000000001")

    def as_team(self) -> Team:
        return Team(self.ID, self.name)

    def role_for(self, user: User) -> Role:
        return Role.ADMIN if user.email == self.admin_email.lower() else Role.MEMBER


@dataclass(frozen=True, slots=True, kw_only=True)
class NoteSummary:
    """A note without its body, for listings. No `team_id` means private to the author."""

    id: UUID
    author_id: UUID
    updated_by: UUID
    team_id: UUID | None
    title: str
    tags: tuple[str, ...]
    version: int
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class Note(NoteSummary):
    body: str


@dataclass(frozen=True, slots=True)
class NoteDraft:
    title: str
    body: str
    tags: tuple[str, ...] = ()
    team_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class NoteChanges:
    title: str | Unset = UNSET
    body: str | Unset = UNSET
    tags: tuple[str, ...] | Unset = UNSET
    team_id: UUID | Unset | None = UNSET


@dataclass(frozen=True, slots=True, kw_only=True)
class NoteFilter:
    limit: int
    offset: int
    team_id: UUID | None = None
    visibility: Visibility | None = None
    tag: str | None = None
    text: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Comment:
    id: UUID
    note_id: UUID
    author_id: UUID
    body: str
    created_at: datetime
    updated_at: datetime
