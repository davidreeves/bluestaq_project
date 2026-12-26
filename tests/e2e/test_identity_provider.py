"""Production sign-in: keys are downloaded from the identity provider over HTTP."""

import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt import jwks_client

from app.main import create
from tests.tokens import AUDIENCE, ISSUER, claims, token


class IdentityProvider:
    """Publishes public keys at a URL and signs tokens with the private ones."""

    def __init__(self):
        self._keys = {}
        self.downloads = 0
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                provider.downloads += 1
                body = json.dumps({"keys": provider.public_keys()}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/keys"

    def add_key(self, key_id):
        self._keys[key_id] = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def remove_key(self, key_id):
        del self._keys[key_id]

    def public_keys(self):
        return [
            jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
            | {"kid": key_id, "use": "sig", "alg": "RS256"}
            for key_id, key in self._keys.items()
        ]

    def sign(self, key_id, **overrides):
        return sign(self._keys[key_id], key_id, **overrides)


def sign(key, key_id, **overrides):
    return jwt.encode(claims(**overrides), key, algorithm="RS256", headers={"kid": key_id})


@pytest.fixture
def provider():
    provider = IdentityProvider()
    provider.add_key("key-1")
    Thread(target=provider.server.serve_forever, daemon=True).start()
    yield provider
    provider.server.shutdown()
    provider.server.server_close()


@pytest.fixture
def status_for(monkeypatch, database_url, clean_engine, provider):
    """The status /v1/me returns for a token, from the app as configured in production."""
    for name in ("JWT_SECRET", "DEFAULT_TEAM", "DEFAULT_TEAM_ADMIN_EMAIL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("JWT_ISSUER", ISSUER)
    monkeypatch.setenv("JWT_AUDIENCE", AUDIENCE)
    monkeypatch.setenv("JWT_JWKS_URL", provider.url)
    client = TestClient(create())

    def status_for(bearer):
        headers = {"Authorization": f"Bearer {bearer}"}
        return client.get("/v1/me", headers=headers).status_code

    return status_for


def test_token_signed_by_the_provider_is_accepted(provider, status_for):
    assert status_for(provider.sign("key-1")) == 200


def test_forged_tokens_are_refused(provider, status_for):
    attacker = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert status_for(sign(attacker, "key-1")) == 401  # claims to use the real key
    assert status_for(sign(attacker, "unknown-key")) == 401
    assert status_for(token()) == 401  # signed with a shared secret instead


def test_claims_are_still_checked(provider, status_for):
    assert status_for(provider.sign("key-1", aud="another-service")) == 401
    assert status_for(provider.sign("key-1", iss="https://evil.test")) == 401


def test_unknown_keys_cannot_be_used_to_flood_the_provider(provider, status_for):
    provider.add_key("unpublished")
    made_up = [provider.sign("unpublished", sub=f"sub-{n}") for n in range(5)]
    provider.remove_key("unpublished")
    assert status_for(provider.sign("key-1")) == 200
    assert {status_for(bearer) for bearer in made_up} == {401}
    assert provider.downloads == 1


def test_a_new_key_works_without_a_restart(provider, status_for, monkeypatch):
    """Keys are downloaded again for an unknown key, at most every 30 seconds."""
    assert status_for(provider.sign("key-1")) == 200
    provider.add_key("key-2")
    later = SimpleNamespace(monotonic=lambda: time.monotonic() + 31)
    monkeypatch.setattr(jwks_client, "time", later)
    assert status_for(provider.sign("key-2")) == 200
    assert provider.downloads == 2
