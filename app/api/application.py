from fastapi import APIRouter, Depends, FastAPI

from app.api import problems, request_log
from app.api.dependencies import authenticate
from app.api.routes import comments, notes, teams
from app.domain.ports import TokenVerifier
from app.services import Services


def create_app(
    services: Services, verifier: TokenVerifier, *, docs_enabled: bool = True
) -> FastAPI:
    app = FastAPI(
        title="Team Notes",
        version="1",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.services = services
    app.state.verifier = verifier
    problems.install(app)
    request_log.install(app)

    # Authentication belongs to the router, so a new endpoint cannot forget it.
    v1 = APIRouter(prefix="/v1", dependencies=[Depends(authenticate)], responses=problems.RESPONSES)
    for module in (teams, notes, comments):
        v1.include_router(module.router)
    app.include_router(v1)

    @app.get("/health", tags=["service"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
