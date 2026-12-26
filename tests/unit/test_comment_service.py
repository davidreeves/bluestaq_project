import pytest

from app.domain.errors import Forbidden, NotFound
from app.domain.models import NoteChanges, NoteDraft


@pytest.fixture
def note(services, world):
    return services.notes.create(world.author.id, NoteDraft("Runbook", "", (), world.team.id))


@pytest.fixture
def comment(services, note, world):
    return services.comments.add(world.teammate.id, note.id, "Nice")


def test_commenting_does_not_change_the_note_version(services, note, comment, world):
    assert services.notes.get(world.author.id, note.id) == note


def test_outsider_cannot_read_or_add_comments(services, note, comment, world):
    with pytest.raises(NotFound):
        services.comments.list(world.outsider.id, note.id, limit=20, offset=0)
    with pytest.raises(NotFound):
        services.comments.add(world.outsider.id, note.id, "Hi")


def test_only_its_author_can_edit_a_comment(services, note, comment, world):
    for user in (world.author, world.admin):
        with pytest.raises(Forbidden):
            services.comments.edit(user.id, note.id, comment.id, "Changed")
    edited = services.comments.edit(world.teammate.id, note.id, comment.id, "Changed")
    assert edited.body == "Changed"
    assert edited.updated_at > comment.updated_at


def test_comment_author_and_admin_can_delete(services, note, world):
    for user in (world.teammate, world.admin):
        comment = services.comments.add(world.teammate.id, note.id, "Nice")
        with pytest.raises(Forbidden):
            services.comments.delete(world.author.id, note.id, comment.id)
        services.comments.delete(user.id, note.id, comment.id)
    assert services.comments.list(world.author.id, note.id, limit=20, offset=0).total == 0


def test_comment_must_belong_to_the_note_in_the_url(services, comment, world):
    other = services.notes.create(world.teammate.id, NoteDraft("Other", ""))
    with pytest.raises(NotFound):
        services.comments.edit(world.teammate.id, other.id, comment.id, "Changed")


def test_comments_are_hidden_when_the_note_becomes_private(services, note, comment, world):
    services.notes.update(world.author.id, note.id, 1, NoteChanges(team_id=None))
    with pytest.raises(NotFound):
        services.comments.edit(world.teammate.id, note.id, comment.id, "Changed")
    assert services.comments.list(world.author.id, note.id, limit=20, offset=0).total == 1
