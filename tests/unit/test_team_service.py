from uuid import uuid4

import pytest

from app.domain.errors import AlreadyMember, Forbidden, LastAdmin, NotFound
from app.domain.models import Role


def test_creator_becomes_admin(services, world):
    team = services.teams.create(world.outsider.id, "Security")
    [membership] = services.teams.teams_of(world.outsider.id)
    assert (membership.team, membership.role) == (team, Role.ADMIN)


def test_admin_can_add_someone_who_has_never_signed_in(services, repositories, world):
    member = services.teams.add_member(
        world.admin.id, world.team.id, "New.Person@Example.com", Role.MEMBER
    )
    assert member.user.email == "new.person@example.com"
    assert member.user.subject is None
    assert repositories.teams.role_of(world.team.id, member.user.id) is Role.MEMBER


def test_adding_an_existing_user_reuses_their_record(services, world):
    member = services.teams.add_member(
        world.admin.id, world.team.id, world.outsider.email, Role.MEMBER
    )
    assert member.user == world.outsider
    with pytest.raises(AlreadyMember):
        services.teams.add_member(world.admin.id, world.team.id, world.outsider.email, Role.MEMBER)


def test_members_cannot_manage_and_outsiders_cannot_see(services, world):
    team, target = world.team.id, world.author.id
    for actor, error in ((world.teammate.id, Forbidden), (world.outsider.id, NotFound)):
        with pytest.raises(error):
            services.teams.add_member(actor, team, "x@example.com", Role.MEMBER)
        with pytest.raises(error):
            services.teams.change_role(actor, team, target, Role.ADMIN)
        with pytest.raises(error):
            services.teams.remove_member(actor, team, target)
    assert services.teams.members(world.teammate.id, team, limit=20, offset=0).total == 3
    with pytest.raises(NotFound):
        services.teams.members(world.outsider.id, team, limit=20, offset=0)


def test_admin_can_change_roles_and_remove_members(services, repositories, world):
    changed = services.teams.change_role(world.admin.id, world.team.id, world.author.id, Role.ADMIN)
    assert (changed.user, changed.role) == (world.author, Role.ADMIN)
    services.teams.remove_member(world.author.id, world.team.id, world.admin.id)
    assert repositories.teams.role_of(world.team.id, world.admin.id) is None


def test_last_admin_cannot_leave_or_be_demoted(services, world):
    with pytest.raises(LastAdmin):
        services.teams.remove_member(world.admin.id, world.team.id, world.admin.id)
    with pytest.raises(LastAdmin):
        services.teams.change_role(world.admin.id, world.team.id, world.admin.id, Role.MEMBER)


def test_unknown_member_is_not_found(services, world):
    with pytest.raises(NotFound):
        services.teams.remove_member(world.admin.id, world.team.id, uuid4())
    with pytest.raises(NotFound):
        services.teams.change_role(world.admin.id, world.team.id, uuid4(), Role.ADMIN)
