"""Builders shared by every test suite."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from app.domain.models import Comment, Identity, Note, Team, User

START = datetime(2026, 1, 1, tzinfo=UTC)


class TickingClock:
    """Advances one second per call, so ordering is predictable."""

    def __init__(self) -> None:
        self._now = START

    def __call__(self) -> datetime:
        self._now += timedelta(seconds=1)
        return self._now


def make_user(name: str = "alice", *, subject: str | None = None) -> User:
    return User(id=uuid4(), email=f"{name}@example.com", name=name.title(), subject=subject)


def make_team(name: str = "Platform") -> Team:
    return Team(id=uuid4(), name=name)


def make_identity(name: str = "alice", **overrides: object) -> Identity:
    values: dict[str, object] = {
        "subject": f"sub-{name}",
        "email": f"{name}@example.com",
        "email_verified": True,
        "name": name.title(),
    }
    return Identity(**(values | overrides))  # type: ignore[arg-type]


def make_note(author_id: UUID, **overrides: object) -> Note:
    values: dict[str, object] = {
        "id": uuid4(),
        "author_id": author_id,
        "updated_by": author_id,
        "team_id": None,
        "title": "Title",
        "body": "Body",
        "tags": (),
        "version": 1,
        "created_at": START,
        "updated_at": START,
    }
    return Note(**(values | overrides))  # type: ignore[arg-type]


def make_comment(note_id: UUID, author_id: UUID, **overrides: object) -> Comment:
    values: dict[str, object] = {
        "id": uuid4(),
        "note_id": note_id,
        "author_id": author_id,
        "body": "Comment",
        "created_at": START,
        "updated_at": START,
    }
    return Comment(**(values | overrides))  # type: ignore[arg-type]
