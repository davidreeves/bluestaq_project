from uuid import uuid4

import pytest

from app.domain.errors import Forbidden, NotFound, VersionConflict
from app.domain.models import NoteChanges, NoteDraft, NoteFilter

ALL = NoteFilter(limit=20, offset=0)


@pytest.fixture
def notes(services):
    return services.notes


@pytest.fixture
def team_note(notes, world):
    return notes.create(world.author.id, NoteDraft("Runbook", "Steps", ("ops",), world.team.id))


@pytest.fixture
def private_note(notes, world):
    return notes.create(world.author.id, NoteDraft("Diary", "Secret"))


def test_new_note_is_private_and_starts_at_version_one(private_note, world):
    assert private_note.team_id is None
    assert private_note.version == 1
    assert private_note.author_id == private_note.updated_by == world.author.id


def test_cannot_create_a_note_in_someone_elses_team(notes, world):
    with pytest.raises(NotFound):
        notes.create(world.outsider.id, NoteDraft("Hi", "", (), world.team.id))


def test_private_note_is_hidden_from_everyone_else(notes, private_note, world):
    for user in (world.admin, world.teammate, world.outsider):
        with pytest.raises(NotFound):
            notes.get(user.id, private_note.id)


def test_missing_note_is_not_found(notes, world):
    with pytest.raises(NotFound):
        notes.get(world.author.id, uuid4())


def test_teammate_can_edit_content(notes, team_note, world):
    edited = notes.update(world.teammate.id, team_note.id, 1, NoteChanges(title="Better"))
    assert (edited.title, edited.body, edited.tags) == ("Better", "Steps", ("ops",))
    assert (edited.version, edited.updated_by) == (2, world.teammate.id)
    assert edited.author_id == world.author.id
    assert edited.updated_at > team_note.updated_at
    assert notes.get(world.author.id, team_note.id) == edited


def test_outsider_cannot_edit(notes, team_note, world):
    with pytest.raises(NotFound):
        notes.update(world.outsider.id, team_note.id, 1, NoteChanges(title="X"))


def test_stale_edit_is_rejected_and_changes_nothing(notes, team_note, world):
    current = notes.update(world.author.id, team_note.id, 1, NoteChanges(title="First"))
    with pytest.raises(VersionConflict):
        notes.update(world.teammate.id, team_note.id, 1, NoteChanges(title="Second"))
    assert notes.get(world.author.id, team_note.id) == current


@pytest.mark.parametrize("who", ["teammate", "admin"])
def test_only_author_can_make_a_team_note_private(notes, team_note, world, who):
    with pytest.raises(Forbidden):
        notes.update(getattr(world, who).id, team_note.id, 1, NoteChanges(team_id=None))
    assert notes.update(world.author.id, team_note.id, 1, NoteChanges(team_id=None)).team_id is None


def test_teammate_may_resend_the_unchanged_team(notes, team_note, world):
    changes = NoteChanges(title="X", team_id=world.team.id)
    assert notes.update(world.teammate.id, team_note.id, 1, changes).title == "X"


def test_author_can_share_a_private_note(notes, private_note, world):
    notes.update(world.author.id, private_note.id, 1, NoteChanges(team_id=world.team.id))
    assert notes.get(world.teammate.id, private_note.id).title == "Diary"


def test_author_cannot_share_with_a_team_they_are_not_in(notes, private_note, world):
    with pytest.raises(NotFound):
        notes.update(world.author.id, private_note.id, 1, NoteChanges(team_id=uuid4()))


def test_teammate_cannot_delete_but_admin_can(notes, team_note, world):
    with pytest.raises(Forbidden):
        notes.delete(world.teammate.id, team_note.id)
    notes.delete(world.admin.id, team_note.id)
    with pytest.raises(NotFound):
        notes.get(world.author.id, team_note.id)


def test_author_who_leaves_loses_access(notes, team_note, repositories, world):
    repositories.teams.remove_member(world.team.id, world.author.id)
    with pytest.raises(NotFound):
        notes.get(world.author.id, team_note.id)
    assert notes.get(world.teammate.id, team_note.id) == team_note


def test_listing_shows_only_visible_notes(notes, team_note, private_note, world):
    def visible_to(user):
        return {note.id for note in notes.search(user.id, ALL).items}

    assert visible_to(world.author) == {team_note.id, private_note.id}
    assert visible_to(world.teammate) == {team_note.id}
    assert visible_to(world.outsider) == set()


def test_listing_another_teams_notes_is_not_found(notes, world):
    with pytest.raises(NotFound):
        notes.search(world.outsider.id, NoteFilter(limit=20, offset=0, team_id=world.team.id))
