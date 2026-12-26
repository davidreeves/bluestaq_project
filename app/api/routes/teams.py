from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import AppServices, CurrentUser, PageParams
from app.api.schemas import (
    MemberIn,
    MemberOut,
    MeOut,
    PageOut,
    RoleIn,
    TeamIn,
    TeamOut,
    member_page,
)

router = APIRouter(tags=["users and teams"])


@router.get("/me")
def read_me(user: CurrentUser, services: AppServices) -> MeOut:
    return MeOut.of(user, services.teams.teams_of(user.id))


@router.post("/teams", status_code=201)
def create_team(body: TeamIn, user: CurrentUser, services: AppServices) -> TeamOut:
    return TeamOut.model_validate(services.teams.create(user.id, body.name))


@router.get("/teams/{team_id}/members")
def list_members(
    team_id: UUID, paging: PageParams, user: CurrentUser, services: AppServices
) -> PageOut[MemberOut]:
    page = services.teams.members(user.id, team_id, limit=paging.limit, offset=paging.offset)
    return member_page(page, paging.limit, paging.offset)


@router.post("/teams/{team_id}/members", status_code=201)
def add_member(
    team_id: UUID, body: MemberIn, user: CurrentUser, services: AppServices
) -> MemberOut:
    return MemberOut.of(services.teams.add_member(user.id, team_id, body.email, body.role))


@router.patch("/teams/{team_id}/members/{user_id}")
def change_role(
    team_id: UUID, user_id: UUID, body: RoleIn, user: CurrentUser, services: AppServices
) -> MemberOut:
    return MemberOut.of(services.teams.change_role(user.id, team_id, user_id, body.role))


@router.delete("/teams/{team_id}/members/{user_id}", status_code=204)
def remove_member(team_id: UUID, user_id: UUID, user: CurrentUser, services: AppServices) -> None:
    services.teams.remove_member(user.id, team_id, user_id)
