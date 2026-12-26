import pytest
from pydantic import ValidationError

from app.config import Settings
from tests.tokens import AUDIENCE, ISSUER, SECRET

REQUIRED = {
    "DATABASE_URL": "postgresql+psycopg://localhost/notes",
    "JWT_ISSUER": ISSUER,
    "JWT_AUDIENCE": AUDIENCE,
}


@pytest.fixture
def load(monkeypatch):
    def load(**values):
        for name in Settings.model_fields:
            monkeypatch.delenv(name.upper(), raising=False)
        for name, value in (REQUIRED | values).items():
            monkeypatch.setenv(name, value)
        return Settings()

    return load


def test_blank_values_count_as_unset(load):
    settings = load(JWT_SECRET=SECRET, JWT_JWKS_URL="", DEFAULT_TEAM="")
    assert settings.jwt_jwks_url is None
    assert settings.default_team_settings() is None


def test_default_team(load):
    settings = load(
        JWT_SECRET=SECRET, DEFAULT_TEAM="Ops", DEFAULT_TEAM_ADMIN_EMAIL="boss@example.com"
    )
    team = settings.default_team_settings()
    assert team is not None
    assert (team.name, team.admin_email) == ("Ops", "boss@example.com")


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"JWT_SECRET": "too-short"},
        {"JWT_SECRET": SECRET, "JWT_JWKS_URL": "https://issuer.test/keys"},
        {"JWT_SECRET": SECRET, "DEFAULT_TEAM": "Ops"},
        {"JWT_SECRET": SECRET, "DEFAULT_TEAM_ADMIN_EMAIL": "boss@example.com"},
    ],
)
def test_unsafe_or_incomplete_settings_stop_startup(load, values):
    with pytest.raises(ValidationError) as error:
        load(**values)
    assert SECRET not in str(error.value)
