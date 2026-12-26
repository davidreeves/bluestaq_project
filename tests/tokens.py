from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

ISSUER = "https://issuer.test"
AUDIENCE = "team-notes"
SECRET = "a-test-secret-of-at-least-32-bytes!"


def claims(name: str = "alice", **overrides: Any) -> dict[str, Any]:
    """Valid claims. Pass None to leave a claim out."""
    values = {
        "sub": f"sub-{name}",
        "iss": ISSUER,
        "aud": AUDIENCE,
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        "email": f"{name}@example.com",
        "email_verified": True,
        "name": name.title(),
    }
    return {key: value for key, value in (values | overrides).items() if value is not None}


def token(name: str = "alice", *, secret: str = SECRET, **overrides: Any) -> str:
    return jwt.encode(claims(name, **overrides), secret, algorithm="HS256")
