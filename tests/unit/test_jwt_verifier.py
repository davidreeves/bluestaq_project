from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.adapters.jwt import JwtVerifier, jwks_verifier, secret_verifier
from app.domain.errors import IdentityProviderUnavailable, InvalidToken
from app.domain.models import Identity
from tests.tokens import AUDIENCE, ISSUER, SECRET, claims, token


@pytest.fixture
def verifier():
    return secret_verifier(SECRET, issuer=ISSUER, audience=AUDIENCE)


def test_valid_token_yields_the_identity(verifier):
    assert verifier.verify(token("alice")) == Identity(
        subject="sub-alice", email="alice@example.com", email_verified=True, name="Alice"
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"exp": datetime.now(UTC) - timedelta(minutes=5)},
        {"exp": None},
        {"iss": "https://evil.test"},
        {"iss": None},
        {"aud": "another-service"},
        {"aud": None},
        {"sub": None},
        {"sub": ""},
        {"sub": "a\x00b"},
        {"secret": "a-different-secret-of-32-bytes-or-more"},
    ],
)
def test_bad_tokens_are_rejected(verifier, overrides):
    with pytest.raises(InvalidToken):
        verifier.verify(token(**overrides))


def test_unsigned_and_malformed_tokens_are_rejected(verifier):
    for bad in ("", "nonsense", jwt.encode(claims(), None, algorithm="none")):
        with pytest.raises(InvalidToken):
            verifier.verify(bad)


@pytest.mark.parametrize("value", [None, False, "true", 1])
def test_email_counts_as_verified_only_when_literally_true(verifier, value):
    assert verifier.verify(token(email_verified=value)).email_verified is False


def test_public_key_tokens_are_supported_and_shared_secret_tokens_then_rejected():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    verifier = JwtVerifier(
        lambda _: key.public_key(), algorithms=("RS256",), issuer=ISSUER, audience=AUDIENCE
    )
    assert verifier.verify(jwt.encode(claims(), key, algorithm="RS256")).subject == "sub-alice"
    with pytest.raises(InvalidToken):
        verifier.verify(token(secret=SECRET))


def test_unreachable_key_server_is_not_reported_as_a_bad_token():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    signed = jwt.encode(claims(), key, algorithm="RS256", headers={"kid": "1"})
    verifier = jwks_verifier("http://127.0.0.1:1/keys", issuer=ISSUER, audience=AUDIENCE)
    with pytest.raises(IdentityProviderUnavailable):
        verifier.verify(signed)
