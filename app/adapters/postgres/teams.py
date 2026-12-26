from uuid import UUID

from sqlalchemy import Connection, Engine, delete, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.exc import IntegrityError

from app.adapters.postgres.tables import memberships, teams, users
from app.domain.errors import AlreadyMember, LastAdmin, NotFound
from app.domain.models import Member, Page, Role, Team, TeamMembership, User


class PostgresTeams:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def create(self, team: Team, admin_id: UUID) -> None:
        with self._engine.begin() as connection:
            connection.execute(insert(teams).values(id=team.id, name=team.name))
            connection.execute(
                insert(memberships).values(team_id=team.id, user_id=admin_id, role=Role.ADMIN)
            )

    def ensure(self, team: Team) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                upsert(teams).values(id=team.id, name=team.name).on_conflict_do_nothing()
            )

    def teams_of(self, user_id: UUID) -> tuple[TeamMembership, ...]:
        statement = (
            select(teams.c.id, teams.c.name, memberships.c.role)
            .join(memberships, memberships.c.team_id == teams.c.id)
            .where(memberships.c.user_id == user_id)
            .order_by(teams.c.name, teams.c.id)
        )
        with self._engine.connect() as connection:
            rows = connection.execute(statement).all()
        return tuple(TeamMembership(Team(row.id, row.name), Role(row.role)) for row in rows)

    def role_of(self, team_id: UUID, user_id: UUID) -> Role | None:
        with self._engine.connect() as connection:
            return _role(connection, team_id, user_id)

    def members(self, team_id: UUID, *, limit: int, offset: int) -> Page[Member]:
        in_team = memberships.c.team_id == team_id
        statement = (
            select(users, memberships.c.role)
            .join(memberships, memberships.c.user_id == users.c.id)
            .where(in_team)
            .order_by(users.c.email)
            .limit(limit)
            .offset(offset)
        )
        with self._engine.connect() as connection:
            total = connection.scalar(select(func.count()).select_from(memberships).where(in_team))
            rows = connection.execute(statement).all()
        return Page(
            tuple(
                Member(User(row.id, row.email, row.name, row.subject), Role(row.role))
                for row in rows
            ),
            total or 0,
        )

    def add_member(self, team_id: UUID, user_id: UUID, role: Role) -> None:
        try:
            with self._engine.begin() as connection:
                connection.execute(
                    insert(memberships).values(team_id=team_id, user_id=user_id, role=role)
                )
        except IntegrityError as error:
            raise AlreadyMember("They are already in this team.") from error

    def change_role(self, team_id: UUID, user_id: UUID, role: Role) -> None:
        with self._engine.begin() as connection:
            _lock_team(connection, team_id)
            _require_membership(connection, team_id, user_id)
            if role is not Role.ADMIN:
                _require_another_admin(connection, team_id, user_id)
            connection.execute(
                update(memberships)
                .where(memberships.c.team_id == team_id, memberships.c.user_id == user_id)
                .values(role=role)
            )

    def remove_member(self, team_id: UUID, user_id: UUID) -> None:
        with self._engine.begin() as connection:
            _lock_team(connection, team_id)
            _require_membership(connection, team_id, user_id)
            _require_another_admin(connection, team_id, user_id)
            connection.execute(
                delete(memberships).where(
                    memberships.c.team_id == team_id, memberships.c.user_id == user_id
                )
            )


def _role(connection: Connection, team_id: UUID, user_id: UUID) -> Role | None:
    role = connection.scalar(
        select(memberships.c.role).where(
            memberships.c.team_id == team_id, memberships.c.user_id == user_id
        )
    )
    return Role(role) if role is not None else None


def _lock_team(connection: Connection, team_id: UUID) -> None:
    """Admin changes queue up, so two admins cannot both leave at the same moment."""
    connection.execute(select(teams.c.id).where(teams.c.id == team_id).with_for_update())


def _require_membership(connection: Connection, team_id: UUID, user_id: UUID) -> None:
    if _role(connection, team_id, user_id) is None:
        raise NotFound("Member not found.")


def _require_another_admin(connection: Connection, team_id: UUID, leaving_id: UUID) -> None:
    admins = connection.scalars(
        select(memberships.c.user_id).where(
            memberships.c.team_id == team_id, memberships.c.role == Role.ADMIN
        )
    ).all()
    if list(admins) == [leaving_id]:
        raise LastAdmin("A team must keep at least one admin.")
