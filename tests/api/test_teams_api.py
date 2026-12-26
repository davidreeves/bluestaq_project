def test_me_lists_teams_and_roles(alice, bob, team_id):
    me = bob.get("/v1/me").json()
    assert (me["email"], me["name"]) == ("bob@example.com", "Bob")
    assert me["teams"] == [{"id": team_id, "name": "Platform", "role": "member"}]
    assert alice.get("/v1/me").json()["teams"][0]["role"] == "admin"


def test_invited_person_has_access_from_their_first_request(alice, bob, team_id):
    alice.post("/v1/notes", json={"title": "Hello", "team_id": team_id})
    assert bob.get("/v1/notes").json()["total"] == 1


def test_member_lifecycle(alice, team_id):
    members = f"/v1/teams/{team_id}/members"
    created = alice.post(members, json={"email": "Carol@Example.com", "role": "admin"})
    assert created.status_code == 201
    carol = created.json()
    assert carol == {
        "user_id": carol["user_id"],
        "email": "carol@example.com",
        "name": None,
        "role": "admin",
    }
    assert alice.post(members, json={"email": "carol@example.com"}).status_code == 409

    changed = alice.patch(f"{members}/{carol['user_id']}", json={"role": "member"})
    assert (changed.status_code, changed.json()["role"]) == (200, "member")
    page = alice.get(members, params={"limit": 2, "offset": 2}).json()
    assert (page["total"], page["limit"], page["offset"], page["next_offset"]) == (3, 2, 2, None)
    assert [member["email"] for member in page["items"]] == ["carol@example.com"]

    assert alice.delete(f"{members}/{carol['user_id']}").status_code == 204
    assert alice.get(members).json()["total"] == 2


def test_permissions_and_last_admin(alice, bob, sign_in, team_id):
    members = f"/v1/teams/{team_id}/members"
    alice_id = alice.get("/v1/me").json()["id"]
    assert bob.post(members, json={"email": "x@example.com"}).status_code == 403
    assert sign_in("mallory").get(members).status_code == 404
    assert alice.delete(f"{members}/{alice_id}").status_code == 409


def test_input_is_validated(alice, team_id):
    members = f"/v1/teams/{team_id}/members"
    assert alice.post("/v1/teams", json={"name": "   "}).status_code == 422
    assert alice.post(members, json={"email": "not-an-email"}).status_code == 422
    assert alice.post(members, json={"email": "x@example.com", "role": "king"}).status_code == 422
