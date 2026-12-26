"""Every test here runs against each adapter: this is what makes storage swappable."""

import pytest

from app.adapters.memory import memory_repositories
from app.adapters.postgres import postgres_repositories
from app.domain.ports import Repositories


@pytest.fixture(params=["memory", "postgres"])
def repositories(request: pytest.FixtureRequest) -> Repositories:
    if request.param == "memory":
        return memory_repositories()
    return postgres_repositories(request.getfixturevalue("clean_engine"))
