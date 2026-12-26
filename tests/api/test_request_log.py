import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.adapters.memory import memory_repositories
from app.api import create_app
from app.logs import JsonFormatter
from app.services import build_services
from tests.tokens import token


@pytest.fixture
def lines(caplog):
    """The log exactly as it would be written, one parsed object per line."""
    caplog.set_level(logging.INFO, logger="app")

    def lines():
        records = [record for record in caplog.records if record.name.startswith("app")]
        return [json.loads(JsonFormatter().format(record)) for record in records]

    return lines


def test_each_request_is_logged_with_who_and_how_it_went(alice, lines):
    user_id = alice.get("/v1/me").json()["id"]
    [line] = lines()
    assert line.pop("time") and line.pop("duration_ms") >= 0
    assert line == {
        "level": "INFO",
        "event": "request",
        "method": "GET",
        "path": "/v1/me",
        "status": 200,
        "user_id": user_id,
    }


def test_refused_requests_are_logged_without_a_user(anonymous, lines):
    anonymous.get("/v1/me")
    [line] = lines()
    assert (line["status"], line["user_id"]) == (401, None)


def test_health_checks_are_not_logged(anonymous, lines):
    anonymous.get("/health")
    assert lines() == []


def test_logs_never_contain_tokens_or_what_people_wrote(app, caplog):
    caplog.set_level(logging.INFO, logger="app")
    secret_token = token("alice")
    client = TestClient(app, headers={"Authorization": f"Bearer {secret_token}"})
    note = client.post("/v1/notes", json={"title": "SENSITIVE", "body": "SENSITIVE"}).json()
    client.post(f"/v1/notes/{note['id']}/comments", json={"body": "SENSITIVE"})
    client.get("/v1/notes", params={"q": "SENSITIVE", "tag": "SENSITIVE"})
    client.post("/v1/notes", json={"title": "", "body": "SENSITIVE"})
    written = " ".join(
        JsonFormatter().format(record) for record in caplog.records if record.name.startswith("app")
    )
    assert written.count('"event"') == 4
    for private in ("SENSITIVE", secret_token, "alice@example.com"):
        assert private not in written


def test_unexpected_errors_log_where_but_not_the_message(lines, caplog):
    """Database errors can quote the row that failed, so messages are not safe to log."""

    class Broken:
        def verify(self, _token):
            raise RuntimeError("row contains SENSITIVE")

    # The client re-raises anything that would reach the web server's own error log.
    client = TestClient(create_app(build_services(memory_repositories()), Broken()))
    response = client.get("/v1/me", headers={"Authorization": "Bearer x"})
    assert response.status_code == 500
    [line] = lines()
    assert (line["level"], line["status"], line["error"]) == ("ERROR", 500, "RuntimeError")
    assert "in verify" in line["trace"][-1]
    assert "SENSITIVE" not in caplog.text + json.dumps(line)
