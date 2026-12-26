"""The real application, wired from environment variables to PostgreSQL."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.dev import seed
from app.dev.token import issue
from app.main import create
from tests.tokens import AUDIENCE, ISSUER, SECRET


@pytest.fixture
def environment(monkeypatch, database_url, clean_engine):
    for name in ("JWT_JWKS_URL", "DEFAULT_TEAM", "DEFAULT_TEAM_ADMIN_EMAIL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("JWT_ISSUER", ISSUER)
    monkeypatch.setenv("JWT_AUDIENCE", AUDIENCE)
    monkeypatch.setenv("JWT_SECRET", SECRET)
    return monkeypatch


def sign_in(app, name):
    issued = issue(Settings(), name)
    return TestClient(app, headers={"Authorization": f"Bearer {issued}"})


def test_share_edit_conflict_and_comment(environment):
    app = create()
    alice, bob = sign_in(app, "alice"), sign_in(app, "bob")
    team_id = alice.post("/v1/teams", json={"name": "Platform"}).json()["id"]
    alice.post(f"/v1/teams/{team_id}/members", json={"email": "bob@example.com"})
    url = "/v1/notes/" + alice.post("/v1/notes", json={"title": "Deploying"}).json()["id"]

    assert bob.get(url).status_code == 404
    shared = alice.patch(url, json={"team_id": team_id}, headers={"If-Match": '"1"'})
    assert shared.status_code == 200
    # Stemming is a PostgreSQL feature: "deploy" finds "Deploying".
    assert bob.get("/v1/notes", params={"q": "deploy"}).json()["total"] == 1

    etag = shared.headers["etag"]
    assert bob.patch(url, json={"body": "Bob"}, headers={"If-Match": etag}).status_code == 200
    assert alice.patch(url, json={"body": "A"}, headers={"If-Match": etag}).status_code == 412
    assert bob.post(f"{url}/comments", json={"body": "Done"}).status_code == 201
    assert alice.get(f"{url}/comments").json()["total"] == 1


def test_largest_allowed_note_is_stored(environment):
    alice = sign_in(create(), "alice")
    words = " ".join(f"é{number:06d}" for number in range(12_000))
    response = alice.post("/v1/notes", json={"title": "Big", "body": words})
    assert response.status_code == 201
    assert alice.get(f"/v1/notes/{response.json()['id']}").json()["body"] == words


def test_default_team(environment):
    environment.setenv("DEFAULT_TEAM", "Ops")
    environment.setenv("DEFAULT_TEAM_ADMIN_EMAIL", "alice@example.com")
    app = create()
    assert sign_in(app, "alice").get("/v1/me").json()["teams"][0]["role"] == "admin"
    assert sign_in(app, "bob").get("/v1/me").json()["teams"][0]["role"] == "member"
    assert sign_in(app, "bob").post("/v1/teams", json={"name": "X"}).status_code == 403


def test_demo_data_is_added_once(environment):
    seed.main()
    seed.main()
    app = create()
    assert sign_in(app, "alice").get("/v1/notes").json()["total"] == 2
    assert sign_in(app, "bob").get("/v1/notes").json()["total"] == 1
    assert sign_in(app, "carol").get("/v1/notes").json()["total"] == 0


def test_dev_tokens_are_refused_when_a_real_identity_provider_is_used(environment):
    environment.delenv("JWT_SECRET")
    environment.setenv("JWT_JWKS_URL", "https://issuer.test/keys")
    with pytest.raises(SystemExit):
        issue(Settings(), "alice")
