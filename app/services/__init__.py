"""Use cases: load, check the policy, change, save."""

from dataclasses import dataclass
from datetime import UTC, datetime

from app.domain.models import DefaultTeam
from app.domain.ports import Clock, Repositories
from app.services.access import NoteAccess
from app.services.comments import CommentService
from app.services.notes import NoteService
from app.services.teams import TeamService
from app.services.users import UserService


@dataclass(frozen=True, slots=True)
class Services:
    users: UserService
    teams: TeamService
    notes: NoteService
    comments: CommentService


def utc_now() -> datetime:
    return datetime.now(UTC)


def build_services(
    repositories: Repositories,
    *,
    default_team: DefaultTeam | None = None,
    clock: Clock = utc_now,
) -> Services:
    access = NoteAccess(repositories.notes, repositories.teams)
    return Services(
        users=UserService(repositories.users, repositories.teams, default_team),
        teams=TeamService(repositories.users, repositories.teams, default_team),
        notes=NoteService(repositories.notes, repositories.teams, access, clock),
        comments=CommentService(repositories.comments, access, clock),
    )
