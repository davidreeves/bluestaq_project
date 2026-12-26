from collections.abc import Mapping
from dataclasses import asdict, fields
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, Engine, and_, func, insert, or_, select, update

from app.adapters.postgres.tables import notes
from app.domain.errors import VersionConflict
from app.domain.models import Note, NoteFilter, NoteSummary, Page, Visibility

_NOTE_COLUMNS = [notes.c[field.name] for field in fields(Note)]
_SUMMARY_COLUMNS = [notes.c[field.name] for field in fields(NoteSummary)]
_NOT_DELETED = notes.c.deleted_at.is_(None)


class PostgresNotes:
    """Deletes are soft: rows stay in the table so mistakes can be recovered."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def add(self, note: Note) -> None:
        with self._engine.begin() as connection:
            connection.execute(insert(notes).values(**_values(note)))

    def get(self, note_id: UUID) -> Note | None:
        statement = select(*_NOTE_COLUMNS).where(notes.c.id == note_id, _NOT_DELETED)
        with self._engine.connect() as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return Note(**_fields(row)) if row else None

    def search(
        self, viewer_id: UUID, team_ids: frozenset[UUID], criteria: NoteFilter
    ) -> Page[NoteSummary]:
        conditions = [
            _NOT_DELETED,
            or_(
                and_(notes.c.team_id.is_(None), notes.c.author_id == viewer_id),
                notes.c.team_id.in_(team_ids),
            ),
            *_conditions(criteria),
        ]
        statement = (
            select(*_SUMMARY_COLUMNS)
            .where(*conditions)
            .order_by(notes.c.updated_at.desc(), notes.c.id.desc())
            .limit(criteria.limit)
            .offset(criteria.offset)
        )
        with self._engine.connect() as connection:
            total = connection.scalar(select(func.count()).select_from(notes).where(*conditions))
            rows = connection.execute(statement).mappings().all()
        return Page(tuple(NoteSummary(**_fields(row)) for row in rows), total or 0)

    def update(self, note: Note, *, expected_version: int) -> None:
        # Checking the version in the UPDATE itself is what makes this atomic.
        statement = (
            update(notes)
            .where(notes.c.id == note.id, notes.c.version == expected_version, _NOT_DELETED)
            .values(**_values(note))
        )
        with self._engine.begin() as connection:
            updated = connection.execute(statement).rowcount
        if not updated:
            raise VersionConflict("The note has changed. Reload it and try again.")

    def delete(self, note_id: UUID, deleted_at: datetime) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                update(notes)
                .where(notes.c.id == note_id, _NOT_DELETED)
                .values(deleted_at=deleted_at)
            )


def _values(note: Note) -> dict[str, Any]:
    return asdict(note) | {"tags": list(note.tags)}


def _fields(row: Mapping[Any, Any]) -> dict[str, Any]:
    return {**row, "tags": tuple(row["tags"])}


def _conditions(criteria: NoteFilter) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if criteria.team_id is not None:
        conditions.append(notes.c.team_id == criteria.team_id)
    if criteria.visibility is Visibility.PRIVATE:
        conditions.append(notes.c.team_id.is_(None))
    if criteria.visibility is Visibility.TEAM:
        conditions.append(notes.c.team_id.is_not(None))
    if criteria.tag is not None:
        conditions.append(notes.c.tags.contains([criteria.tag]))
    if criteria.text is not None:
        query = func.websearch_to_tsquery("english", criteria.text)
        conditions.append(notes.c.search.bool_op("@@")(query))
    return conditions
