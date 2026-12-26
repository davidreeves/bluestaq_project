from fastapi.testclient import TestClient

from app.adapters.jwt import secret_verifier
from app.adapters.memory import memory_repositories
from app.api import create_app
from app.dev import report
from app.services import build_services
from tests.tokens import AUDIENCE, ISSUER, SECRET, token


def test_report_covers_every_endpoint_and_every_call_is_as_expected():
    app = create_app(
        build_services(memory_repositories()),
        secret_verifier(SECRET, issuer=ISSUER, audience=AUDIENCE),
    )
    client = TestClient(app)
    issued = []

    def send(method, path, headers, body):
        response = client.request(method, path, headers=headers, content=body)
        return report.Reply(response.status_code, dict(response.headers), response.text)

    def token_for(name):
        issued.append(token(name))
        return issued[-1]

    result = report.generate(send, token_for)
    paths = app.openapi()["paths"]
    assert report.covered_operations() == {(m, path) for path in paths for m in paths[path]}
    assert [(r.title, r.caller, r.reply.status) for r in result.failures] == []

    text = report.render(result)
    assert text.isascii()  # so any shell can save it without garbling it
    assert not any(secret in text for secret in issued)


def test_an_unexpected_status_stands_out():
    call = report.Call("GET", "/health")
    failed = report.Result("Check", report.NOBODY, [], call, report.Reply(500, {}, ""), 200)
    text = report.render(report.Report(scenarios=[failed]))
    assert "**500, expected 200**" in text
    assert "0 of 1 calls" in text
