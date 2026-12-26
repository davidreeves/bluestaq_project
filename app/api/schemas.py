"""The public JSON format, kept apart from the domain so each can change alone."""

from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)

from app.domain.models import (
    UNSET,
    Comment,
    Member,
    Note,
    NoteChanges,
    NoteDraft,
    NoteSummary,
    Page,
    Role,
    TeamMembership,
    User,
)


def _no_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("must not contain NUL characters")
    return value


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


# The NUL check comes last: PostgreSQL cannot store NUL, and placing it earlier would
# make the length limits run before whitespace is stripped.
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    AfterValidator(_no_nul),
]
NoteBody = Annotated[str, StringConstraints(max_length=100_000), AfterValidator(_no_nul)]
CommentBody = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000),
    AfterValidator(_no_nul),
]
Tag = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=50),
    AfterValidator(_no_nul),
]
SearchText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    AfterValidator(_no_nul),
]
Tags = Annotated[list[Tag], Field(max_length=20), AfterValidator(_unique)]


class Input(BaseModel):
    """Unknown fields are rejected, so typos do not pass silently."""

    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PageOut[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int
    next_offset: int | None = Field(description="Where the next page starts, or null on the last")

    @classmethod
    def of(cls, items: list[T], total: int, limit: int, offset: int) -> Self:
        end = offset + len(items)
        return cls(
            items=items,
            total=total,
            limit=limit,
            offset=offset,
            next_offset=end if items and end < total else None,
        )


# --- users and teams ---


class TeamIn(Input):
    name: Name


class TeamOut(Output):
    id: UUID
    name: str


class MyTeamOut(TeamOut):
    role: Role

    @classmethod
    def of(cls, membership: TeamMembership) -> Self:
        return cls(id=membership.team.id, name=membership.team.name, role=membership.role)


class MeOut(BaseModel):
    id: UUID
    email: str
    name: str | None
    teams: list[MyTeamOut]

    @classmethod
    def of(cls, user: User, memberships: tuple[TeamMembership, ...]) -> Self:
        teams = [MyTeamOut.of(membership) for membership in memberships]
        return cls(id=user.id, email=user.email, name=user.name, teams=teams)


class MemberIn(Input):
    email: EmailStr
    role: Role = Role.MEMBER


class RoleIn(Input):
    role: Role


class MemberOut(BaseModel):
    user_id: UUID
    email: str
    name: str | None
    role: Role

    @classmethod
    def of(cls, member: Member) -> Self:
        user = member.user
        return cls(user_id=user.id, email=user.email, name=user.name, role=member.role)


# --- notes ---


class NoteIn(Input):
    title: Name
    body: NoteBody = ""
    tags: Tags = []
    team_id: UUID | None = Field(default=None, description="Leave out for a private note")

    def to_draft(self) -> NoteDraft:
        return NoteDraft(self.title, self.body, tuple(self.tags), self.team_id)


class NotePatch(Input):
    """Fields left out stay unchanged. Setting `team_id` to null makes the note private."""

    # The defaults are never read: only fields the caller sent are used.
    title: Name = ""
    body: NoteBody = ""
    tags: Tags = []
    team_id: UUID | None = None

    @model_validator(mode="after")
    def _not_empty(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("send at least one field to change")
        return self

    def to_changes(self) -> NoteChanges:
        sent = self.model_fields_set
        return NoteChanges(
            title=self.title if "title" in sent else UNSET,
            body=self.body if "body" in sent else UNSET,
            tags=tuple(self.tags) if "tags" in sent else UNSET,
            team_id=self.team_id if "team_id" in sent else UNSET,
        )


class NoteSummaryOut(Output):
    id: UUID
    title: str
    tags: list[str]
    team_id: UUID | None
    author_id: UUID
    updated_by: UUID
    version: int
    created_at: datetime
    updated_at: datetime


class NoteOut(NoteSummaryOut):
    body: str


# --- comments ---


class CommentIn(Input):
    body: CommentBody


class CommentOut(Output):
    id: UUID
    note_id: UUID
    author_id: UUID
    body: str
    created_at: datetime
    updated_at: datetime


def note_out(note: Note) -> NoteOut:
    return NoteOut.model_validate(note)


def note_page(page: Page[NoteSummary], limit: int, offset: int) -> PageOut[NoteSummaryOut]:
    items = [NoteSummaryOut.model_validate(note) for note in page.items]
    return PageOut.of(items, page.total, limit, offset)


def comment_out(comment: Comment) -> CommentOut:
    return CommentOut.model_validate(comment)


def comment_page(page: Page[Comment], limit: int, offset: int) -> PageOut[CommentOut]:
    items = [comment_out(comment) for comment in page.items]
    return PageOut.of(items, page.total, limit, offset)


def member_page(page: Page[Member], limit: int, offset: int) -> PageOut[MemberOut]:
    items = [MemberOut.of(member) for member in page.items]
    return PageOut.of(items, page.total, limit, offset)
