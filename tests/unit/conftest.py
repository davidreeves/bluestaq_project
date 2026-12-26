from dataclasses import dataclass

import pytest

from app.adapters.memory import memory_repositories
from app.domain.models import Role, Team, User
from app.domain.ports import Repositories
from app.services import Services, build_services
from tests.support import TickingClock, make_team, make_user


@pytest.fixture
def repositories() -> Repositories:
    return memory_repositories()


@pytest.fixture
def services(repositories: Repositories) -> Services:
    return build_services(repositories, clock=TickingClock())


@dataclass
class World:
    """A team with an admin and two members, plus someone outside it."""

    team: Team
    admin: User
    author: User
    teammate: User
    outsider: User


@pytest.fixture
def world(repositories: Repositories) -> World:
    world = World(
        team=make_team(),
        admin=make_user("admin"),
        author=make_user("author"),
        teammate=make_user("teammate"),
        outsider=make_user("outsider"),
    )
    for user in (world.admin, world.author, world.teammate, world.outsider):
        repositories.users.add(user)
    repositories.teams.create(world.team, world.admin.id)
    for user in (world.author, world.teammate):
        repositories.teams.add_member(world.team.id, user.id, Role.MEMBER)
    return world
