from dataclasses import asdict, fields
from datetime import datetime
from uuid import UUID

from sqlalchemy import Engine, func, insert, select, update

from app.adapters.postgres.tables import comments
from app.domain.models import Comment, Page

_COLUMNS = [comments.c[field.name] for field in fields(Comment)]
_NOT_DELETED = comments.c.deleted_at.is_(None)


class PostgresComments:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def add(self, comment: Comment) -> None:
        with self._engine.begin() as connection:
            connection.execute(insert(comments).values(**asdict(comment)))

    def get(self, note_id: UUID, comment_id: UUID) -> Comment | None:
        statement = select(*_COLUMNS).where(
            comments.c.id == comment_id, comments.c.note_id == note_id, _NOT_DELETED
        )
        with self._engine.connect() as connection:
            row = connection.execute(statement).mappings().one_or_none()
        return Comment(**row) if row else None

    def list(self, note_id: UUID, *, limit: int, offset: int) -> Page[Comment]:
        conditions = (comments.c.note_id == note_id, _NOT_DELETED)
        statement = (
            select(*_COLUMNS)
            .where(*conditions)
            .order_by(comments.c.created_at, comments.c.id)
            .limit(limit)
            .offset(offset)
        )
        with self._engine.connect() as connection:
            total = connection.scalar(select(func.count()).select_from(comments).where(*conditions))
            rows = connection.execute(statement).mappings().all()
        return Page(tuple(Comment(**row) for row in rows), total or 0)

    def update(self, comment: Comment) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                update(comments)
                .where(comments.c.id == comment.id, _NOT_DELETED)
                .values(body=comment.body, updated_at=comment.updated_at)
            )

    def delete(self, comment_id: UUID, deleted_at: datetime) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                update(comments)
                .where(comments.c.id == comment_id, _NOT_DELETED)
                .values(deleted_at=deleted_at)
            )
