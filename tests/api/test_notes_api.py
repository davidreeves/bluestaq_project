import pytest


@pytest.fixture
def note(alice, team_id):
    response = alice.post(
        "/v1/notes",
        json={"title": "Runbook", "body": "Steps", "tags": ["Ops "], "team_id": team_id},
    )
    assert response.status_code == 201
    return response.json()


def patch(client, note, version, **changes):
    return client.patch(
        f"/v1/notes/{note['id']}", json=changes, headers={"If-Match": f'"{version}"'}
    )


def test_create_and_read(alice, note, team_id):
    assert (note["version"], note["tags"], note["team_id"]) == (1, ["ops"], team_id)
    response = alice.get(f"/v1/notes/{note['id']}")
    assert response.json() == note
    assert response.headers["etag"] == '"1"'


def test_only_a_title_is_needed(alice):
    note = alice.post("/v1/notes", json={"title": " Idea "}).json()
    assert (note["title"], note["body"], note["tags"], note["team_id"]) == ("Idea", "", [], None)


def test_edit_changes_only_what_was_sent(bob, note):
    response = patch(bob, note, 1, title="Better")
    assert response.status_code == 200
    assert response.headers["etag"] == '"2"'
    edited = response.json()
    assert (edited["title"], edited["body"], edited["version"]) == ("Better", "Steps", 2)
    assert edited["updated_by"] != edited["author_id"]


def test_stale_and_missing_versions(alice, bob, note):
    assert patch(bob, note, 1, title="First").status_code == 200
    assert patch(alice, note, 1, title="Second").status_code == 412
    assert patch(alice, note, 10**17, title="Second").status_code == 412
    url = f"/v1/notes/{note['id']}"
    assert alice.patch(url, json={"title": "X"}).status_code == 428
    for bad in ("2", '"two"', "*", f'"{"9" * 5000}"'):
        assert alice.patch(url, json={"title": "X"}, headers={"If-Match": bad}).status_code == 422


def test_null_team_makes_a_note_private_but_only_for_its_author(alice, bob, note):
    assert patch(bob, note, 1, team_id=None).status_code == 403
    assert patch(alice, note, 1, team_id=None).json()["team_id"] is None
    assert bob.get(f"/v1/notes/{note['id']}").status_code == 404


def test_delete(alice, bob, note):
    url = f"/v1/notes/{note['id']}"
    assert bob.delete(url).status_code == 403
    assert alice.delete(url).status_code == 204
    assert alice.get(url).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"title": None},
        {"title": "  "},
        {"title": "x" * 201},
        {"title": "nul\x00"},
        {"body": "x" * 100_001},
        {"tags": ["x"] * 21},
        {"tags": [" "]},
        {"tags": ["nul\x00"]},
        {"author_id": "someone"},
    ],
)
def test_invalid_edits(alice, note, body):
    assert patch(alice, note, 1, **body).status_code == 422


def test_tags_are_normalized(alice):
    note = alice.post("/v1/notes", json={"title": "T", "tags": ["B", "a", " b "]}).json()
    assert note["tags"] == ["b", "a"]
    assert alice.get("/v1/notes", params={"tag": " B"}).json()["total"] == 1


def test_listing(alice, note, team_id):
    private = alice.post("/v1/notes", json={"title": "Diary", "body": "secret"}).json()
    page = alice.get("/v1/notes").json()
    assert (page["total"], page["limit"], page["offset"]) == (2, 20, 0)
    assert [item["id"] for item in page["items"]] == [private["id"], note["id"]]
    assert "body" not in page["items"][0]

    def found(**params):
        return [item["id"] for item in alice.get("/v1/notes", params=params).json()["items"]]

    assert found(team_id=team_id) == [note["id"]]
    assert found(visibility="private") == [private["id"]]
    assert found(q="secret") == [private["id"]]
    assert found(limit=1, offset=1) == [note["id"]]


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"offset": 10**20}, {"q": "\x00"}, {"q": " "}],
)
def test_invalid_list_parameters(alice, params):
    assert alice.get("/v1/notes", params=params).status_code == 422


def test_comments(alice, bob, sign_in, note):
    url = f"/v1/notes/{note['id']}/comments"
    first = bob.post(url, json={"body": "First"})
    assert first.status_code == 201
    alice.post(url, json={"body": "Second"})
    page = alice.get(url).json()
    assert (page["total"], [item["body"] for item in page["items"]]) == (2, ["First", "Second"])

    comment_url = f"{url}/{first.json()['id']}"
    assert alice.patch(comment_url, json={"body": "Mine now"}).status_code == 403
    assert bob.patch(comment_url, json={"body": "Edited"}).json()["body"] == "Edited"
    assert bob.patch(comment_url, json={"body": " "}).status_code == 422
    assert sign_in("mallory").get(url).status_code == 404
    assert alice.delete(comment_url).status_code == 204  # Alice is the team admin
    assert alice.get(url).json()["total"] == 1


def test_every_list_says_where_the_next_page_starts(alice, note, team_id):
    alice.post("/v1/notes", json={"title": "Second"})
    comments = f"/v1/notes/{note['id']}/comments"
    for body in ("One", "Two"):
        alice.post(comments, json={"body": body})

    for url in ("/v1/notes", comments, f"/v1/teams/{team_id}/members"):

        def next_offset(url=url, **params):
            return alice.get(url, params=params).json()["next_offset"]

        assert next_offset(limit=1) == 1
        assert next_offset(limit=1, offset=1) is None
        assert next_offset(limit=2) is None
        assert next_offset(offset=50) is None
