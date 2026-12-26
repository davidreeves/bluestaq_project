"""Logs each request without recording tokens, search text or what people wrote."""

import logging
import traceback
from collections.abc import Awaitable, Callable
from http import HTTPStatus
from time import perf_counter
from typing import Any

from fastapi import FastAPI, Request, Response

from app.api.problems import unexpected_error

_logger = logging.getLogger(__name__)


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_request(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        started = perf_counter()
        failure: dict[str, Any] = {}
        try:
            response = await call_next(request)
        except Exception as error:
            # Handled here so the web server does not log the message as well.
            failure = _describe(error)
            response = unexpected_error()

        if request.url.path != "/health" or response.status_code != HTTPStatus.OK:
            fields = {
                "method": request.method,
                "path": request.url.path,  # not the query string: it holds search text
                "status": response.status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 1),
                "user_id": getattr(request.state, "user_id", None),
            }
            level = logging.ERROR if failure else logging.INFO
            _logger.log(level, "request", extra={"fields": fields | failure})
        return response


def _describe(error: Exception) -> dict[str, Any]:
    """The type and location only: a database error's message can quote a note."""
    frames = traceback.extract_tb(error.__traceback__)
    return {
        "error": type(error).__name__,
        "trace": [f"{frame.filename}:{frame.lineno} in {frame.name}" for frame in frames],
    }
