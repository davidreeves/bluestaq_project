import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text

from app.adapters.memory import memory_repositories
from app.adapters.postgres import postgres_repositories
from app.domain.ports import Repositories


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("TEST_DATABASE_URL is not set; run: docker compose run --build --rm test")
    return url


@pytest.fixture(scope="session")
def migrated_engine(database_url: str) -> Iterator[Engine]:
    """Build the schema with the real migrations, so they are tested too."""
    config = Config("alembic.ini")
    config.attributes["database_url"] = database_url
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def clean_engine(migrated_engine: Engine) -> Engine:
    with migrated_engine.begin() as connection:
        connection.execute(text("TRUNCATE users, teams, memberships, notes, comments"))
    return migrated_engine


@pytest.fixture(params=["memory", "postgres"])
def every_storage(request: pytest.FixtureRequest) -> Repositories:
    """Runs the test once for each storage adapter."""
    if request.param == "memory":
        return memory_repositories()
    return postgres_repositories(request.getfixturevalue("clean_engine"))
