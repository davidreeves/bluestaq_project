"""PostgreSQL storage. Nothing outside this package knows about SQL."""

from sqlalchemy import Engine

from app.adapters.postgres.comments import PostgresComments
from app.adapters.postgres.notes import PostgresNotes
from app.adapters.postgres.teams import PostgresTeams
from app.adapters.postgres.users import PostgresUsers
from app.domain.ports import Repositories


def postgres_repositories(engine: Engine) -> Repositories:
    return Repositories(
        users=PostgresUsers(engine),
        teams=PostgresTeams(engine),
        notes=PostgresNotes(engine),
        comments=PostgresComments(engine),
    )
