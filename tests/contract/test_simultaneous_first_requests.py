"""Two requests that both find no user must still end up with exactly one."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier, local

import pytest

from app.domain.models import Role
from app.services import build_services
from tests.support import make_identity, make_team, make_user


class CollidingUsers:
    """Holds each thread's first email lookup until both threads have made theirs.

    Neither can then see what the other is about to write, so they collide every time.
    """

    def __init__(self, users):
        self._users = users
        self._both_have_looked = Barrier(2, timeout=10)
        self._thread = local()

    def __getattr__(self, name):
        return getattr(self._users, name)

    def get_by_email(self, email):
        found = self._users.get_by_email(email)
        if not getattr(self._thread, "has_looked", False):
            self._thread.has_looked = True
            self._both_have_looked.wait()
        return found


@pytest.fixture
def colliding(repositories):
    return build_services(replace(repositories, users=CollidingUsers(repositories.users)))


def both(first, second):
    with ThreadPoolExecutor(2) as pool:
        return [future.result() for future in (pool.submit(first), pool.submit(second))]


def test_first_sign_in(repositories, colliding):
    def sign_in():
        return colliding.users.authenticate(make_identity("sam"))

    first, second = both(sign_in, sign_in)
    assert first == second == repositories.users.get_by_subject("sub-sam")


def test_first_sign_in_of_someone_invited(repositories, colliding):
    admin, invited, team = make_user("admin"), make_user("sam"), make_team()
    repositories.users.add(admin)
    repositories.users.add(invited)
    repositories.teams.create(team, admin.id)
    repositories.teams.add_member(team.id, invited.id, Role.MEMBER)

    def sign_in():
        return colliding.users.authenticate(make_identity("sam"))

    first, second = both(sign_in, sign_in)
    assert first == second == repositories.users.get(invited.id)
    assert repositories.teams.role_of(team.id, first.id) is Role.MEMBER


def test_two_teams_inviting_the_same_new_person(repositories, colliding):
    admin, red, blue = make_user("admin"), make_team("Red"), make_team("Blue")
    repositories.users.add(admin)
    for team in (red, blue):
        repositories.teams.create(team, admin.id)

    def invite_to(team):
        return lambda: colliding.teams.add_member(admin.id, team.id, "sam@example.com", Role.MEMBER)

    first, second = both(invite_to(red), invite_to(blue))
    assert first.user == second.user
    memberships = repositories.teams.teams_of(first.user.id)
    assert [membership.team for membership in memberships] == [blue, red]
