from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.adapters.jwt import secret_verifier
from app.adapters.memory import memory_repositories
from app.api import create_app
from app.services import build_services
from tests.support import TickingClock
from tests.tokens import AUDIENCE, ISSUER, SECRET, token

type SignIn = Callable[[str], TestClient]


@pytest.fixture
def app() -> FastAPI:
    return create_app(
        build_services(memory_repositories(), clock=TickingClock()),
        secret_verifier(SECRET, issuer=ISSUER, audience=AUDIENCE),
    )


@pytest.fixture
def anonymous(app: FastAPI) -> TestClient:
    return TestClient(app)


@pytest.fixture
def sign_in(app: FastAPI) -> SignIn:
    def sign_in(name: str) -> TestClient:
        return TestClient(app, headers={"Authorization": f"Bearer {token(name)}"})

    return sign_in


@pytest.fixture
def alice(sign_in: SignIn) -> TestClient:
    return sign_in("alice")


@pytest.fixture
def bob(sign_in: SignIn) -> TestClient:
    return sign_in("bob")


@pytest.fixture
def team_id(alice: TestClient) -> str:
    """Alice's team, which Bob is a member of."""
    team_id = alice.post("/v1/teams", json={"name": "Platform"}).json()["id"]
    response = alice.post(f"/v1/teams/{team_id}/members", json={"email": "bob@example.com"})
    assert response.status_code == 201
    return team_id
