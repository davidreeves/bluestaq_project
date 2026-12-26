"""Stands in for an identity provider locally: python -m app.dev.token alice"""

import sys
from datetime import UTC, datetime, timedelta

import jwt

from app.config import Settings

LIFETIME = timedelta(hours=8)


def issue(settings: Settings, name: str) -> str:
    if settings.jwt_secret is None:
        raise SystemExit("Tokens come from your identity provider when JWT_JWKS_URL is set.")
    claims = {
        "sub": f"dev|{name}",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "exp": datetime.now(UTC) + LIFETIME,
        "email": f"{name}@example.com",
        "email_verified": True,
        "name": name.title(),
    }
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm="HS256")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m app.dev.token NAME")
    print(issue(Settings(), sys.argv[1].lower()))  # type: ignore[call-arg]
