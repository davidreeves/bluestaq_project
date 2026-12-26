import pytest

from app.domain.errors import Forbidden, IdentityRejected, MembershipIsAutomatic
from app.domain.models import DefaultTeam, Role
from app.services import build_services
from tests.support import make_identity


def test_first_request_creates_the_user_once(services):
    user = services.users.authenticate(make_identity("sam"))
    assert (user.email, user.name) == ("sam@example.com", "Sam")
    assert services.users.authenticate(make_identity("sam")) == user


def test_invited_user_is_linked_by_email_then_by_subject(services, world):
    invited = services.teams.add_member(
        world.admin.id, world.team.id, "sam@example.com", Role.MEMBER
    ).user
    user = services.users.authenticate(make_identity("sam", email="Sam@Example.com"))
    assert (user.id, user.name) == (invited.id, "Sam")
    # A later email change at the identity provider does not create a second user.
    renamed = services.users.authenticate(make_identity("sam", email="samantha@example.com"))
    assert renamed.id == invited.id


@pytest.mark.parametrize("overrides", [{"email_verified": False}, {"email": None}])
def test_unverified_email_cannot_claim_an_invitation(services, world, overrides):
    services.teams.add_member(world.admin.id, world.team.id, "sam@example.com", Role.MEMBER)
    with pytest.raises(IdentityRejected):
        services.users.authenticate(make_identity("sam", **overrides))


def test_email_already_linked_to_another_account_is_rejected(services):
    services.users.authenticate(make_identity("sam"))
    with pytest.raises(IdentityRejected):
        services.users.authenticate(make_identity("sam", subject="someone-else"))


class TestDefaultTeam:
    @pytest.fixture
    def services(self, repositories):
        return build_services(repositories, default_team=DefaultTeam("Ops", "boss@example.com"))

    def test_everyone_joins_and_the_named_admin_is_admin(self, services):
        boss = services.users.authenticate(make_identity("boss"))
        sam = services.users.authenticate(make_identity("sam"))
        services.users.authenticate(make_identity("sam"))
        [boss_team] = services.teams.teams_of(boss.id)
        [sam_team] = services.teams.teams_of(sam.id)
        assert boss_team.team == sam_team.team
        assert boss_team.team.name == "Ops"
        assert (boss_team.role, sam_team.role) == (Role.ADMIN, Role.MEMBER)

    def test_other_teams_cannot_be_created(self, services):
        sam = services.users.authenticate(make_identity("sam"))
        with pytest.raises(Forbidden):
            services.teams.create(sam.id, "Security")

    def test_removal_is_refused_because_it_would_be_undone(self, services):
        boss = services.users.authenticate(make_identity("boss"))
        sam = services.users.authenticate(make_identity("sam"))
        [membership] = services.teams.teams_of(sam.id)
        with pytest.raises(MembershipIsAutomatic):
            services.teams.remove_member(boss.id, membership.team.id, sam.id)
