"""The permission table from the README, as executable rules."""

from uuid import uuid4

import pytest

from app.domain import policies
from app.domain.models import Role
from tests.support import make_comment, make_note

AUTHOR, OTHER, TEAM = uuid4(), uuid4(), uuid4()


@pytest.mark.parametrize(
    ("team_id", "user_id", "role", "allowed"),
    [
        (None, AUTHOR, None, True),
        (None, OTHER, None, False),
        (TEAM, AUTHOR, Role.MEMBER, True),
        (TEAM, OTHER, Role.MEMBER, True),
        (TEAM, OTHER, Role.ADMIN, True),
        (TEAM, OTHER, None, False),
        (TEAM, AUTHOR, None, False),  # the author has left the team
    ],
)
def test_who_can_read_a_note(team_id, user_id, role, allowed):
    note = make_note(AUTHOR, team_id=team_id)
    assert policies.can_read_note(note, user_id, role) is allowed


@pytest.mark.parametrize(
    ("user_id", "role", "allowed"),
    [(AUTHOR, Role.MEMBER, True), (OTHER, Role.MEMBER, False), (OTHER, Role.ADMIN, True)],
)
def test_who_can_delete_a_note_or_comment(user_id, role, allowed):
    note = make_note(AUTHOR, team_id=TEAM)
    assert policies.can_delete_note(note, user_id, role) is allowed
    comment = make_comment(note.id, AUTHOR)
    assert policies.can_delete_comment(comment, user_id, role) is allowed


def test_only_the_author_can_change_who_sees_a_note():
    note = make_note(AUTHOR, team_id=TEAM)
    assert policies.can_change_note_team(note, AUTHOR)
    assert not policies.can_change_note_team(note, OTHER)


def test_only_the_author_can_edit_a_comment():
    comment = make_comment(uuid4(), AUTHOR)
    assert policies.can_edit_comment(comment, AUTHOR)
    assert not policies.can_edit_comment(comment, OTHER)
