from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from uuid import uuid4

import pytest

from app.domain.errors import AlreadyMember, DuplicateUser, LastAdmin, NotFound
from app.domain.models import Role
from tests.support import make_team, make_user


@pytest.fixture
def users(repositories):
    return repositories.users


@pytest.fixture
def teams(repositories):
    return repositories.teams


@pytest.fixture
def alice(users):
    user = make_user("alice", subject="sub-alice")
    users.add(user)
    return user


@pytest.fixture
def bob(users):
    user = make_user("bob")
    users.add(user)
    return user


@pytest.fixture
def team(teams, alice):
    team = make_team()
    teams.create(team, alice.id)
    return team


def test_users_are_found_by_each_key(users, alice):
    assert users.get(alice.id) == alice
    assert users.get_by_email("alice@example.com") == alice
    assert users.get_by_subject("sub-alice") == alice
    assert users.get(uuid4()) is None
    assert users.get_by_email("x@example.com") is None
    assert users.get_by_subject("x") is None


def test_email_and_subject_are_unique(users, alice):
    with pytest.raises(DuplicateUser):
        users.add(make_user("alice"))
    with pytest.raises(DuplicateUser):
        users.add(make_user("other", subject="sub-alice"))


def test_a_user_can_be_linked_only_once(users, bob):
    linked = replace(bob, subject="sub-bob", name="Robert")
    users.link(linked)
    assert users.get(bob.id) == linked
    with pytest.raises(DuplicateUser):
        users.link(replace(bob, subject="attacker"))
    assert users.get(bob.id) == linked


def test_ensure_is_idempotent(teams, alice):
    team = make_team()
    teams.ensure(team)
    teams.ensure(team)
    teams.add_member(team.id, alice.id, Role.MEMBER)
    assert [entry.team for entry in teams.teams_of(alice.id)] == [team]


def test_user_can_be_in_several_teams_with_different_roles(teams, team, alice, bob):
    second = make_team("Alpha")
    teams.create(second, bob.id)
    teams.add_member(second.id, alice.id, Role.MEMBER)
    assert [(t.team, t.role) for t in teams.teams_of(alice.id)] == [
        (second, Role.MEMBER),
        (team, Role.ADMIN),
    ]
    assert teams.role_of(team.id, bob.id) is None


def test_members_are_paged_by_email(teams, team, alice, bob):
    teams.add_member(team.id, bob.id, Role.MEMBER)
    first = teams.members(team.id, limit=1, offset=0)
    second = teams.members(team.id, limit=1, offset=1)
    assert (first.total, second.total) == (2, 2)
    assert [(m.user, m.role) for m in first.items + second.items] == [
        (alice, Role.ADMIN),
        (bob, Role.MEMBER),
    ]


def test_adding_a_member_twice_fails(teams, team, alice):
    with pytest.raises(AlreadyMember):
        teams.add_member(team.id, alice.id, Role.MEMBER)
    assert teams.role_of(team.id, alice.id) is Role.ADMIN


def test_last_admin_is_protected(teams, team, alice, bob):
    teams.add_member(team.id, bob.id, Role.MEMBER)
    with pytest.raises(LastAdmin):
        teams.remove_member(team.id, alice.id)
    with pytest.raises(LastAdmin):
        teams.change_role(team.id, alice.id, Role.MEMBER)
    teams.change_role(team.id, alice.id, Role.ADMIN)  # no change is fine
    teams.change_role(team.id, bob.id, Role.ADMIN)
    teams.remove_member(team.id, alice.id)
    assert teams.role_of(team.id, alice.id) is None


def test_unknown_members_are_not_found(teams, team):
    with pytest.raises(NotFound):
        teams.change_role(team.id, uuid4(), Role.ADMIN)
    with pytest.raises(NotFound):
        teams.remove_member(team.id, uuid4())


def test_two_admins_leaving_at_once_cannot_empty_the_team(teams, alice, bob):
    def leave(team_id, user_id):
        try:
            teams.remove_member(team_id, user_id)
        except LastAdmin:
            return "refused"
        return "left"

    with ThreadPoolExecutor(2) as pool:
        for _ in range(10):
            team = make_team()
            teams.create(team, alice.id)
            teams.add_member(team.id, bob.id, Role.ADMIN)
            results = pool.map(leave, [team.id] * 2, [alice.id, bob.id])
            assert sorted(results) == ["left", "refused"]


def test_email_can_change(users, alice):
    users.change_email(alice.id, "new@example.com")
    assert users.get(alice.id) == replace(alice, email="new@example.com")
    assert users.get_by_email("alice@example.com") is None
    users.change_email(alice.id, "new@example.com")  # repeating it is harmless


def test_changing_email_takes_over_an_invitation_sent_to_it(users, teams, team, alice, bob):
    """`bob` has never signed in: he is Alice's new address, invited as someone new."""
    second = make_team("Alpha")
    teams.create(second, bob.id)
    users.change_email(alice.id, bob.email)
    assert users.get(bob.id) is None
    assert users.get_by_email(bob.email) == replace(alice, email=bob.email)
    assert [(t.team, t.role) for t in teams.teams_of(alice.id)] == [
        (second, Role.ADMIN),
        (team, Role.ADMIN),
    ]


@pytest.mark.parametrize(
    ("current", "invited"), [(Role.MEMBER, Role.ADMIN), (Role.ADMIN, Role.MEMBER)]
)
def test_the_higher_role_wins_when_both_are_in_a_team(users, teams, alice, bob, current, invited):
    """Otherwise a team could be left without an admin."""
    team, owner = make_team(), make_user("owner")
    users.add(owner)
    teams.create(team, owner.id)
    teams.add_member(team.id, alice.id, current)
    teams.add_member(team.id, bob.id, invited)
    users.change_email(alice.id, bob.email)
    assert teams.role_of(team.id, alice.id) is Role.ADMIN
    assert teams.members(team.id, limit=20, offset=0).total == 2


def test_email_of_another_active_account_cannot_be_taken(users, alice):
    carol = make_user("carol", subject="sub-carol")
    users.add(carol)
    with pytest.raises(DuplicateUser):
        users.change_email(alice.id, carol.email)
    assert (users.get(alice.id), users.get(carol.id)) == (alice, carol)
