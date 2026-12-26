from dataclasses import asdict
from uuid import UUID

from sqlalchemy import ColumnElement, Engine, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.adapters.postgres.tables import users
from app.domain.errors import DuplicateUser
from app.domain.models import User


class PostgresUsers:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get(self, user_id: UUID) -> User | None:
        return self._find(users.c.id == user_id)

    def get_by_email(self, email: str) -> User | None:
        return self._find(users.c.email == email)

    def get_by_subject(self, subject: str) -> User | None:
        return self._find(users.c.subject == subject)

    def add(self, user: User) -> None:
        try:
            with self._engine.begin() as connection:
                connection.execute(insert(users).values(**asdict(user)))
        except IntegrityError as error:
            raise DuplicateUser("User already exists.") from error

    def link(self, user: User) -> None:
        statement = (
            update(users)
            .where(users.c.id == user.id, users.c.subject.is_(None))
            .values(subject=user.subject, name=user.name)
        )
        try:
            with self._engine.begin() as connection:
                linked = connection.execute(statement).rowcount
        except IntegrityError as error:
            raise DuplicateUser("User is already linked.") from error
        if not linked:
            raise DuplicateUser("User is already linked.")

    def _find(self, condition: ColumnElement[bool]) -> User | None:
        with self._engine.connect() as connection:
            row = connection.execute(select(users).where(condition)).mappings().one_or_none()
        return User(**row) if row else None
