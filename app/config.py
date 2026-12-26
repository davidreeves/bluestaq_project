from typing import Self

from pydantic import EmailStr, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.models import DefaultTeam


class Settings(BaseSettings):
    """Read from environment variables. Unsafe or incomplete settings stop startup."""

    model_config = SettingsConfigDict(env_ignore_empty=True, hide_input_in_errors=True)

    database_url: str
    jwt_issuer: str
    jwt_audience: str
    jwt_secret: SecretStr | None = Field(default=None, min_length=32)
    jwt_jwks_url: str | None = None
    default_team: str | None = None
    default_team_admin_email: EmailStr | None = None
    docs_enabled: bool = True

    @model_validator(mode="after")
    def _check_combinations(self) -> Self:
        if (self.jwt_secret is None) == (self.jwt_jwks_url is None):
            raise ValueError("Set exactly one of JWT_SECRET and JWT_JWKS_URL")
        if (self.default_team is None) != (self.default_team_admin_email is None):
            raise ValueError("Set DEFAULT_TEAM and DEFAULT_TEAM_ADMIN_EMAIL together")
        return self

    def default_team_settings(self) -> DefaultTeam | None:
        if self.default_team is None or self.default_team_admin_email is None:
            return None
        return DefaultTeam(self.default_team, self.default_team_admin_email)
