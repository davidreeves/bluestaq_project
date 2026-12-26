"""Checks signed tokens from an external identity provider. We never see a password."""

from collections.abc import Callable, Sequence
from typing import Any

import jwt

from app.domain.errors import IdentityProviderUnavailable, InvalidToken
from app.domain.models import Identity


class JwtVerifier:
    def __init__(
        self,
        key_for: Callable[[str], Any],
        *,
        algorithms: Sequence[str],
        issuer: str,
        audience: str,
    ) -> None:
        self._key_for = key_for
        self._algorithms = list(algorithms)
        self._issuer = issuer
        self._audience = audience

    def verify(self, token: str) -> Identity:
        try:
            claims = jwt.decode(
                token,
                self._key_for(token),
                algorithms=self._algorithms,  # never trust the algorithm the token names
                issuer=self._issuer,
                audience=self._audience,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as error:
            raise IdentityProviderUnavailable("Sign-in cannot be checked right now.") from error
        except jwt.PyJWTError as error:
            raise InvalidToken("The token is invalid or has expired.") from error
        return _identity(claims)


def secret_verifier(secret: str, *, issuer: str, audience: str) -> JwtVerifier:
    """Shared secret: for local development and tests."""
    return JwtVerifier(lambda _: secret, algorithms=("HS256",), issuer=issuer, audience=audience)


def jwks_verifier(url: str, *, issuer: str, audience: str) -> JwtVerifier:
    """Public keys published by the identity provider: for production."""
    client = jwt.PyJWKClient(url, timeout=5)
    return JwtVerifier(
        lambda token: client.get_signing_key_from_jwt(token).key,
        algorithms=("RS256", "ES256"),
        issuer=issuer,
        audience=audience,
    )


def _identity(claims: dict[str, Any]) -> Identity:
    subject = _text(claims, "sub")
    if not subject:
        raise InvalidToken("The token does not say who it is for.")
    return Identity(
        subject=subject,
        email=_text(claims, "email"),
        email_verified=claims.get("email_verified") is True,
        name=_text(claims, "name"),
    )


def _text(claims: dict[str, Any], name: str) -> str | None:
    value = claims.get(name)
    return value if isinstance(value, str) and "\x00" not in value else None
