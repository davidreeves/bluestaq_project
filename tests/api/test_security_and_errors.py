import re

import pytest
from fastapi.testclient import TestClient

from app.adapters.memory import memory_repositories
from app.api import create_app
from app.services import build_services
from tests.tokens import token


def assert_problem(response, status):
    assert response.status_code == status, response.text
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["status"] == status
    assert body["title"] and body["detail"]
    return body


def test_every_v1_route_requires_a_token(app, anonymous):
    operations = [
        (method, re.sub(r"\{.*?\}", "00000000-0000-4000-8000-000000000000", path))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if path != "/health"
    ]
    assert len(operations) == 15
    for method, path in operations:
        assert path.startswith("/v1/")
        response = anonymous.request(method, path)
        assert_problem(response, 401)
        assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("header", ["Bearer nonsense", "Basic abc", "Bearer", ""])
def test_bad_authorization_headers(anonymous, header):
    assert_problem(anonymous.get("/v1/me", headers={"Authorization": header}), 401)


def test_unverified_email_is_forbidden(anonymous):
    headers = {"Authorization": f"Bearer {token('sam', email_verified=False)}"}
    assert_problem(anonymous.get("/v1/me", headers=headers), 403)


def test_health_and_docs_are_open(anonymous):
    assert anonymous.get("/health").json() == {"status": "ok"}
    assert anonymous.get("/docs").status_code == 200


def test_docs_can_be_turned_off():
    app = create_app(build_services(memory_repositories()), None, docs_enabled=False)
    client = TestClient(app)
    assert client.get("/docs").status_code == client.get("/openapi.json").status_code == 404


def test_framework_errors_use_the_same_format(alice):
    assert_problem(alice.get("/nowhere"), 404)
    assert_problem(alice.put("/v1/me"), 405)
    assert_problem(alice.get("/v1/notes/not-a-uuid"), 422)
    broken = alice.post(
        "/v1/notes", content="{broken", headers={"Content-Type": "application/json"}
    )
    assert_problem(broken, 422)


def test_validation_errors_name_the_field_without_echoing_input(alice):
    response = alice.post("/v1/notes", json={"title": "", "body": "private words", "x": 1})
    problem = assert_problem(response, 422)
    assert {error["field"] for error in problem["errors"]} == {"body.title", "body.x"}
    assert "private words" not in response.text


def test_unexpected_errors_hide_details():
    class Broken:
        def verify(self, _token):
            raise RuntimeError("database password is hunter2")

    app = create_app(build_services(memory_repositories()), Broken())
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/v1/me", headers={"Authorization": "Bearer x"})
    assert_problem(response, 500)
    assert "hunter2" not in response.text
