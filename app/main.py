"""The only place that knows which adapters are in use."""

from fastapi import FastAPI
from sqlalchemy import create_engine

from app.adapters.jwt import jwks_verifier, secret_verifier
from app.adapters.postgres import postgres_repositories
from app.api import create_app
from app.config import Settings
from app.domain.ports import TokenVerifier
from app.logs import configure_logging
from app.services import Services, build_services


def create() -> FastAPI:
    # Values come from the environment, which the type checker cannot see.
    settings = Settings()  # type: ignore[call-arg]
    configure_logging()
    return create_app(
        create_services(settings), create_verifier(settings), docs_enabled=settings.docs_enabled
    )


def create_services(settings: Settings) -> Services:
    engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)
    return build_services(
        postgres_repositories(engine), default_team=settings.default_team_settings()
    )


def create_verifier(settings: Settings) -> TokenVerifier:
    issuer, audience = settings.jwt_issuer, settings.jwt_audience
    if settings.jwt_jwks_url is not None:
        return jwks_verifier(settings.jwt_jwks_url, issuer=issuer, audience=audience)
    assert settings.jwt_secret is not None  # guaranteed by Settings
    return secret_verifier(settings.jwt_secret.get_secret_value(), issuer=issuer, audience=audience)
