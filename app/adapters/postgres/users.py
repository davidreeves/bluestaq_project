from dataclasses import asdict
from uuid import UUID

from sqlalchemy import ColumnElement, Connection, Engine, delete, insert, literal, select, update
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.exc import IntegrityError

from app.adapters.postgres.tables import memberships, users
from app.domain.errors import DuplicateUser
from app.domain.models import Role, User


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

    def change_email(self, user_id: UUID, email: str) -> None:
        holder_of_email = (
            select(users.c.id, users.c.subject)
            .where(users.c.email == email, users.c.id != user_id)
            .with_for_update()
        )
        try:
            with self._engine.begin() as connection:
                holder = connection.execute(holder_of_email).one_or_none()
                if holder is not None:
                    if holder.subject is not None:
                        raise DuplicateUser("This email belongs to another account.")
                    _take_over_invitation(connection, holder.id, user_id)
                connection.execute(update(users).where(users.c.id == user_id).values(email=email))
        except IntegrityError as error:
            raise DuplicateUser("This email belongs to another account.") from error

    def _find(self, condition: ColumnElement[bool]) -> User | None:
        with self._engine.connect() as connection:
            row = connection.execute(select(users).where(condition)).mappings().one_or_none()
        return User(**row) if row else None


def _take_over_invitation(connection: Connection, invited_id: UUID, user_id: UUID) -> None:
    """Someone who never signed in has no notes or comments, only memberships."""
    invited = select(memberships.c.team_id, literal(user_id), memberships.c.role).where(
        memberships.c.user_id == invited_id
    )
    move = upsert(memberships).from_select(["team_id", "user_id", "role"], invited)
    connection.execute(
        move.on_conflict_do_update(
            index_elements=["team_id", "user_id"],
            set_={"role": move.excluded.role},
            where=move.excluded.role == Role.ADMIN,
        )
    )
    connection.execute(delete(memberships).where(memberships.c.user_id == invited_id))
    connection.execute(delete(users).where(users.c.id == invited_id))
