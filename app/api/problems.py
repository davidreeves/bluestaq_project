"""Turns every error into the same `application/problem+json` format (RFC 9457)."""

from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from app.domain import errors

_STATUSES: dict[type[errors.DomainError], HTTPStatus] = {
    errors.InvalidToken: HTTPStatus.UNAUTHORIZED,
    errors.IdentityRejected: HTTPStatus.FORBIDDEN,
    errors.IdentityProviderUnavailable: HTTPStatus.SERVICE_UNAVAILABLE,
    errors.Forbidden: HTTPStatus.FORBIDDEN,
    errors.NotFound: HTTPStatus.NOT_FOUND,
    errors.Conflict: HTTPStatus.CONFLICT,
    errors.VersionConflict: HTTPStatus.PRECONDITION_FAILED,
}


class FieldError(BaseModel):
    field: str
    message: str


class Problem(BaseModel):
    title: str
    status: int
    detail: str
    errors: list[FieldError] | None = None


RESPONSES: dict[int | str, dict[str, Any]] = {
    status: {
        "description": description,
        "content": {"application/problem+json": {"schema": Problem.model_json_schema()}},
    }
    for status, description in {
        401: "Missing or invalid token",
        403: "You can see this, but may not do that to it",
        404: "It does not exist, or you cannot see it",
        422: "Invalid input",
    }.items()
}


def install(app: FastAPI) -> None:
    @app.exception_handler(errors.DomainError)
    def domain_error(_: Request, error: errors.DomainError) -> JSONResponse:
        status = next(code for kind, code in _STATUSES.items() if isinstance(error, kind))
        headers = {"WWW-Authenticate": "Bearer"} if status == HTTPStatus.UNAUTHORIZED else None
        return _respond(status, str(error), headers=headers)

    @app.exception_handler(HTTPException)
    def http_error(_: Request, error: HTTPException) -> JSONResponse:
        return _respond(HTTPStatus(error.status_code), str(error.detail), headers=error.headers)

    @app.exception_handler(RequestValidationError)
    def validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
        fields = [
            FieldError(field=".".join(map(str, item["loc"])), message=item["msg"])
            for item in error.errors()
        ]
        return _respond(HTTPStatus.UNPROCESSABLE_ENTITY, "The request is not valid.", errors=fields)

    @app.exception_handler(Exception)
    def unexpected_error(_: Request, __: Exception) -> JSONResponse:
        # Starlette re-raises after this response, so the server still logs the traceback.
        return _respond(HTTPStatus.INTERNAL_SERVER_ERROR, "Something went wrong.")


def _respond(
    status: HTTPStatus,
    detail: str,
    *,
    errors: list[FieldError] | None = None,
    headers: Any = None,
) -> JSONResponse:
    problem = Problem(title=status.phrase, status=status, detail=detail, errors=errors)
    return JSONResponse(
        problem.model_dump(exclude_none=True),
        status_code=status,
        headers=headers,
        media_type="application/problem+json",
    )
