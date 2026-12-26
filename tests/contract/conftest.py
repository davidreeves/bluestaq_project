"""Every test here runs against each adapter: this is what makes storage swappable."""

import pytest

from app.domain.ports import Repositories


@pytest.fixture
def repositories(every_storage: Repositories) -> Repositories:
    return every_storage
