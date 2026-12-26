"""Nobody can reach another team's information, or anyone else's private notes.

The endpoints come from the API's own description, so a new one that takes a note or
team ID fails here until it is covered.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.adapters.jwt import secret_verifier
from app.api import create_app
from app.services import build_services
from tests.support import TickingClock
from tests.tokens import AUDIENCE, ISSUER, SECRET, token

# A valid request for each endpoint, so that only permissions can cause a refusal.
BODIES = {
    ("post", "/v1/teams/{team_id}/members"): {"email": "mole@example.com"},
    ("patch", "/v1/teams/{team_id}/members/{user_id}"): {"role": "admin"},
    ("patch", "/v1/notes/{note_id}"): {"title": "Hacked"},
    ("post", "/v1/notes/{note_id}/comments"): {"body": "Hacked"},
    ("patch", "/v1/notes/{note_id}/comments/{comment_id}"): {"body": "Hacked"},
}


@pytest.fixture
def app(every_storage) -> FastAPI:
    return create_app(
        build_services(every_storage, clock=TickingClock()),
        secret_verifier(SECRET, issuer=ISSUER, audience=AUDIENCE),
    )


def sign_in(app, name) -> TestClient:
    return TestClient(app, headers={"Authorization": f"Bearer {token(name)}"})


class Tenant:
    """A team with an admin and a member, a shared note with a comment, and a private note."""

    def __init__(self, app, name):
        self.admin = sign_in(app, f"{name}-admin")
        self.member = sign_in(app, f"{name}-member")
        self.team_id = self.create("/v1/teams", name=name)
        member = {"email": f"{name}-member@example.com"}
        added = self.admin.post(f"/v1/teams/{self.team_id}/members", json=member)
        self.member_id = added.json()["user_id"]
        self.member.get("/v1/me")  # the first sign-in fills in their name
        self.note_id = self.create("/v1/notes", title=f"{name} plans", team_id=self.team_id)
        self.comment_id = self.create(f"/v1/notes/{self.note_id}/comments", body="Looks good")
        self.private_id = self.create("/v1/notes", title=f"{name} plans, private")
        self.private_comment_id = self.create(
            f"/v1/notes/{self.private_id}/comments", body="To self"
        )

    def create(self, url, **body):
        response = self.admin.post(url, json=body)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def snapshot(self):
        """Everything the tenant's admin can see."""
        note, private = f"/v1/notes/{self.note_id}", f"/v1/notes/{self.private_id}"
        urls = (
            "/v1/me",
            "/v1/notes",
            note,
            private,
            f"{note}/comments",
            f"{private}/comments",
            f"/v1/teams/{self.team_id}/members",
        )
        return [self.admin.get(url).json() for url in urls]


@pytest.fixture
def red(app) -> Tenant:
    return Tenant(app, "red")


@pytest.fixture
def blue(app) -> Tenant:
    return Tenant(app, "blue")


def attempt_all(app, attacker, parameter, **ids):
    """Call every endpoint whose path has `parameter`, and return the status of each."""
    results = {}
    for path, operations in app.openapi()["paths"].items():
        if f"{{{parameter}}}" not in path:
            continue
        for method in operations:
            results[method, path] = attacker.request(
                method,
                path.format(**ids),
                json=BODIES.get((method, path)),
                headers={"If-Match": '"1"'},
            ).status_code
    return results


@pytest.mark.parametrize("who", ["admin", "member"])
def test_another_teams_data_cannot_be_reached(app, red, blue, who):
    before = red.snapshot()
    ids = {
        "team_id": red.team_id,
        "user_id": red.member_id,
        "note_id": red.note_id,
        "comment_id": red.comment_id,
    }
    on_notes = attempt_all(app, getattr(blue, who), "note_id", **ids)
    on_teams = attempt_all(app, getattr(blue, who), "team_id", **ids)
    assert (len(on_notes), len(on_teams)) == (7, 4)
    assert set((on_notes | on_teams).values()) == {404}
    assert red.snapshot() == before


def test_a_private_note_cannot_be_reached_even_by_a_teammate(app, red, blue):
    before = red.snapshot()
    ids = {"note_id": red.private_id, "comment_id": red.private_comment_id}
    for attacker in (red.member, blue.admin):
        results = attempt_all(app, attacker, "note_id", **ids)
        assert len(results) == 7
        assert set(results.values()) == {404}
    assert red.snapshot() == before


def test_a_private_note_is_hidden_from_the_team_admin(app, red):
    url = "/v1/notes/" + red.member.post("/v1/notes", json={"title": "Mine"}).json()["id"]
    assert red.admin.get(url).status_code == red.admin.delete(url).status_code == 404


def test_lists_and_search_never_mix_teams(red, blue):
    def titles(client, **params):
        items = client.get("/v1/notes", params=params).json()["items"]
        return {item["title"] for item in items}

    for params in ({}, {"q": "plans"}):
        assert titles(blue.admin, **params) == {"blue plans", "blue plans, private"}
        assert titles(blue.member, **params) == {"blue plans"}
    assert blue.admin.get("/v1/notes", params={"team_id": red.team_id}).status_code == 404


def test_notes_cannot_be_pushed_into_another_team(red, blue):
    before = red.snapshot()
    body = {"title": "Spam", "team_id": red.team_id}
    assert blue.admin.post("/v1/notes", json=body).status_code == 404
    shared = blue.admin.patch(
        f"/v1/notes/{blue.note_id}", json={"team_id": red.team_id}, headers={"If-Match": '"1"'}
    )
    assert shared.status_code == 404
    assert red.snapshot() == before


def test_own_ids_cannot_be_combined_with_another_teams(red, blue):
    before = red.snapshot()
    comment = f"/v1/notes/{blue.note_id}/comments/{red.comment_id}"
    member = f"/v1/teams/{blue.team_id}/members/{red.member_id}"
    assert blue.admin.patch(comment, json={"body": "Hacked"}).status_code == 404
    assert blue.admin.delete(comment).status_code == 404
    assert blue.admin.patch(member, json={"role": "admin"}).status_code == 404
    assert blue.admin.delete(member).status_code == 404
    assert red.snapshot() == before


def test_access_ends_on_the_next_request_after_removal(red):
    note = f"/v1/notes/{red.note_id}"
    assert red.member.get(note).status_code == 200
    red.admin.delete(f"/v1/teams/{red.team_id}/members/{red.member_id}")
    assert red.member.get(note).status_code == 404
    assert red.member.get("/v1/notes").json()["total"] == 0
