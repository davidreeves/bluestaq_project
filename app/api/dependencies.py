"""What endpoints can ask for: the services, the current user, paging and versions."""

import re
from dataclasses import dataclass
from http import HTTPStatus
from typing import Annotated, cast

from fastapi import Depends, Header, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.domain.errors import InvalidToken
from app.domain.models import User
from app.domain.ports import TokenVerifier
from app.services import Services

_bearer = HTTPBearer(auto_error=False, description="A token from your identity provider")


def _services(request: Request) -> Services:
    return cast(Services, request.app.state.services)


def _verifier(request: Request) -> TokenVerifier:
    return cast(TokenVerifier, request.app.state.verifier)


AppServices = Annotated[Services, Depends(_services)]


def authenticate(
    request: Request,
    services: AppServices,
    verifier: Annotated[TokenVerifier, Depends(_verifier)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise InvalidToken("A bearer token is required.")
    user = services.users.authenticate(verifier.verify(credentials.credentials))
    request.state.user_id = str(user.id)  # for the request log
    return user


CurrentUser = Annotated[User, Depends(authenticate)]


@dataclass(frozen=True, slots=True)
class Paging:
    limit: Annotated[int, Query(ge=1, le=100)] = 20
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0


PageParams = Annotated[Paging, Depends()]


def _expected_version(
    if_match: Annotated[
        str | None, Header(description='The ETag of the version you are editing, e.g. `"3"`')
    ] = None,
) -> int:
    if if_match is None:
        raise HTTPException(
            HTTPStatus.PRECONDITION_REQUIRED, "Send the note's ETag in an If-Match header."
        )
    match = re.fullmatch(r'"([0-9]{1,18})"', if_match)
    if match is None:
        raise HTTPException(
            HTTPStatus.UNPROCESSABLE_ENTITY, 'If-Match must be a quoted version, such as "3".'
        )
    return int(match[1])


ExpectedVersion = Annotated[int, Depends(_expected_version)]
