from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest

from app.domain.errors import VersionConflict
from app.domain.models import NoteFilter, Visibility
from tests.support import START, make_comment, make_note, make_team, make_user


@pytest.fixture
def notes(repositories):
    return repositories.notes


@pytest.fixture
def comments(repositories):
    return repositories.comments


@pytest.fixture
def alice(repositories):
    user = make_user("alice")
    repositories.users.add(user)
    return user


@pytest.fixture
def bob(repositories):
    user = make_user("bob")
    repositories.users.add(user)
    return user


@pytest.fixture
def team(repositories, alice):
    team = make_team()
    repositories.teams.create(team, alice.id)
    return team


def search(notes, viewer, team_ids=(), **filters):
    values = {"limit": 20, "offset": 0} | filters
    return notes.search(viewer.id, frozenset(team_ids), NoteFilter(**values))


def ids(page):
    return [note.id for note in page.items]


def test_note_round_trips(notes, alice, team):
    note = make_note(alice.id, team_id=team.id, tags=("b", "a"), title="Ünïcode ✓")
    notes.add(note)
    assert notes.get(note.id) == note
    assert notes.get(uuid4()) is None


def test_update_requires_the_expected_version(notes, alice):
    note = make_note(alice.id)
    notes.add(note)
    second = replace(note, title="Second", version=2)
    notes.update(second, expected_version=1)
    with pytest.raises(VersionConflict):
        notes.update(replace(note, title="Stale", version=2), expected_version=1)
    assert notes.get(note.id) == second


def test_only_one_of_many_simultaneous_edits_wins(notes, alice):
    note = make_note(alice.id)
    notes.add(note)

    def edit(number):
        try:
            notes.update(replace(note, title=f"Edit {number}", version=2), expected_version=1)
        except VersionConflict:
            return None
        return f"Edit {number}"

    with ThreadPoolExecutor(5) as pool:
        winners = [title for title in pool.map(edit, range(10)) if title]
    assert winners == [notes.get(note.id).title]


def test_deleted_notes_disappear(notes, alice):
    note = make_note(alice.id)
    notes.add(note)
    notes.delete(note.id, START)
    assert notes.get(note.id) is None
    assert search(notes, alice).total == 0
    with pytest.raises(VersionConflict):
        notes.update(replace(note, version=2), expected_version=1)


def test_search_returns_own_private_and_team_notes(notes, alice, bob, team):
    private = make_note(alice.id)
    shared = make_note(bob.id, team_id=team.id)
    hidden = make_note(bob.id)
    for note in (private, shared, hidden):
        notes.add(note)
    assert set(ids(search(notes, alice, [team.id]))) == {private.id, shared.id}
    # Writing a team note does not grant access once you are no longer a member.
    assert ids(search(notes, bob)) == [hidden.id]


def test_filters(notes, alice, team):
    private = make_note(alice.id, tags=("ops",), title="Deploy guide", body="press the button")
    shared = make_note(alice.id, team_id=team.id, tags=("ops", "urgent"), title="Rota")
    for note in (private, shared):
        notes.add(note)

    def found(**filters):
        return set(ids(search(notes, alice, [team.id], **filters)))

    assert found(team_id=team.id) == {shared.id}
    assert found(visibility=Visibility.PRIVATE) == {private.id}
    assert found(visibility=Visibility.TEAM) == {shared.id}
    assert found(tag="ops") == {private.id, shared.id}
    assert found(tag="urgent") == {shared.id}
    assert found(tag="urg") == set()
    assert found(text="deploy") == {private.id}
    assert found(text="BUTTON guide") == {private.id}
    assert found(text="deploy rota") == set()
    assert found(text="deploy", team_id=team.id) == set()


def test_pages_are_newest_first_with_stable_ties(notes, alice):
    created = [make_note(alice.id, updated_at=START + timedelta(hours=i // 2)) for i in range(6)]
    for note in created:
        notes.add(note)
    pages = [search(notes, alice, limit=2, offset=offset) for offset in (0, 2, 4, 6)]
    assert [page.total for page in pages] == [6, 6, 6, 6]
    seen = [note_id for page in pages for note_id in ids(page)]
    expected = sorted(created, key=lambda note: (note.updated_at, note.id), reverse=True)
    assert seen == [note.id for note in expected]


def test_comments_are_oldest_first_and_paged(notes, comments, alice):
    note, other = make_note(alice.id), make_note(alice.id)
    notes.add(note)
    notes.add(other)
    created = [
        make_comment(note.id, alice.id, created_at=START + timedelta(hours=i)) for i in (2, 0, 1)
    ]
    for comment in [*created, make_comment(other.id, alice.id)]:
        comments.add(comment)
    page = comments.list(note.id, limit=2, offset=0)
    assert page.total == 3
    assert list(page.items) == [created[1], created[2]]
    assert list(comments.list(note.id, limit=2, offset=2).items) == [created[0]]


def test_comment_update_and_delete(notes, comments, alice):
    note = make_note(alice.id)
    notes.add(note)
    comment = make_comment(note.id, alice.id)
    comments.add(comment)
    edited = replace(comment, body="Edited", updated_at=START + timedelta(hours=1))
    comments.update(edited)
    assert comments.get(note.id, comment.id) == edited
    assert comments.get(uuid4(), comment.id) is None
    comments.delete(comment.id, START)
    assert comments.get(note.id, comment.id) is None
    assert comments.list(note.id, limit=20, offset=0).total == 0
