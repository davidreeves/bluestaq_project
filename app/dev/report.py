"""Calls every endpoint as every kind of user and prints a Markdown report.

    docker compose exec -T api python -m app.dev.report

Each run signs in new users and creates its own team and notes, so existing data is not
changed, but what it creates stays in the database. Exits with an error if any response
is not the expected one.
"""

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from app.config import Settings
from app.dev.token import issue

ALICE, BOB, CAROL, NOBODY = "Alice", "Bob", "Carol", "No token"
CALLERS = {
    ALICE: "team admin, and author of the note",
    BOB: "team member, and author of the comment",
    CAROL: "signed in, but not in the team",
    NOBODY: "not signed in",
}


@dataclass(frozen=True)
class Reply:
    status: int
    headers: dict[str, str]  # lower-case names
    text: str

    def json(self) -> Any:
        return json.loads(self.text) if self.text else None


type Send = Callable[[str, str, dict[str, str], str | None], Reply]


@dataclass(frozen=True)
class Call:
    method: str
    path: str
    body: dict[str, Any] | None = None
    if_match: str | None = None


@dataclass
class Result:
    title: str
    caller: str
    setup: list[str]
    call: Call
    reply: Reply
    expected: int

    @property
    def passed(self) -> bool:
        return self.reply.status == self.expected


class World:
    """Fresh data for one call, so no call can affect another. Records its own setup."""

    def __init__(self, send: Send, token_for: Callable[[str], str]) -> None:
        self._send = send
        self._token_for = token_for
        self._run = uuid4().hex[:8]
        self._tokens: dict[str, str] = {}
        self.setup: list[str] = []
        self.ids: dict[str, str] = {}

    def email(self, caller: str) -> str:
        return f"{self._login(caller)}@example.com"

    def request(self, caller: str, call: Call) -> Reply:
        headers = {}
        if caller != NOBODY:
            if caller not in self._tokens:
                self._tokens[caller] = self._token_for(self._login(caller))
            headers["Authorization"] = f"Bearer {self._tokens[caller]}"
        if call.if_match is not None:
            headers["If-Match"] = call.if_match
        body = None
        if call.body is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(call.body)
        return self._send(call.method, call.path, headers, body)

    def prepare(self, caller: str, did: str, call: Call) -> Any:
        reply = self.request(caller, call)
        if reply.status >= 400:
            raise RuntimeError(f"Setup failed: {call.method} {call.path}: {reply.text}")
        self.setup.append(f"{caller} {did}: {call.method} {call.path} -> {reply.status}")
        return reply.json()

    def add_team(self) -> None:
        call = Call("POST", "/v1/teams", {"name": "Platform"})
        self.ids["team"] = self.prepare(ALICE, "creates a team", call)["id"]
        body = {"email": self.email(BOB), "role": "member"}
        call = Call("POST", f"/v1/teams/{self.ids['team']}/members", body)
        self.ids["bob"] = self.prepare(ALICE, "adds Bob", call)["user_id"]

    def add_note(self, author: str = ALICE, *, shared: bool = True) -> None:
        body: dict[str, Any] = {"title": "Deploy runbook", "body": "Tell the team."}
        if shared:
            body |= {"tags": ["ops"], "team_id": self.ids["team"]}
        did = "writes a team note" if shared else "writes a private note"
        self.ids["note"] = self.prepare(author, did, Call("POST", "/v1/notes", body))["id"]

    def add_comment(self) -> None:
        call = Call("POST", f"/v1/notes/{self.ids['note']}/comments", {"body": "Rollback step?"})
        self.ids["comment"] = self.prepare(BOB, "comments on it", call)["id"]

    def _login(self, caller: str) -> str:
        return f"{caller.lower()}-{self._run}"


@dataclass(frozen=True)
class Endpoint:
    """One endpoint, and the status each of the CALLERS should get, in order."""

    method: str
    path: str
    purpose: str
    needs: str
    expected: tuple[int, int, int, int]
    body: Callable[[World], dict[str, Any]] | None = None
    if_match: str | None = None


ENDPOINTS = [
    Endpoint("GET", "/health", "Check the service is up", "nothing", (200, 200, 200, 200)),
    Endpoint("GET", "/v1/me", "Your profile and teams", "team", (200, 200, 200, 401)),
    Endpoint(
        "POST",
        "/v1/teams",
        "Create a team",
        "nothing",
        (201, 201, 201, 401),
        lambda _: {"name": "Security"},
    ),
    Endpoint("GET", "/v1/teams/{team_id}/members", "List members", "team", (200, 200, 404, 401)),
    Endpoint(
        "POST",
        "/v1/teams/{team_id}/members",
        "Add Carol by email",
        "team",
        (201, 403, 404, 401),
        lambda world: {"email": world.email(CAROL), "role": "member"},
    ),
    Endpoint(
        "PATCH",
        "/v1/teams/{team_id}/members/{user_id}",
        "Make Bob an admin",
        "team",
        (200, 403, 404, 401),
        lambda _: {"role": "admin"},
    ),
    Endpoint(
        "DELETE",
        "/v1/teams/{team_id}/members/{user_id}",
        "Remove Bob",
        "team",
        (204, 403, 404, 401),
    ),
    Endpoint(
        "POST",
        "/v1/notes",
        "Create a note in the team",
        "team",
        (201, 201, 404, 401),
        lambda world: {"title": "Rota", "body": "Week 1", "team_id": world.ids["team"]},
    ),
    Endpoint("GET", "/v1/notes", "List visible notes", "note", (200, 200, 200, 401)),
    Endpoint("GET", "/v1/notes/{note_id}", "Read a team note", "note", (200, 200, 404, 401)),
    Endpoint(
        "PATCH",
        "/v1/notes/{note_id}",
        "Edit a team note",
        "note",
        (200, 200, 404, 401),
        lambda _: {"title": "Better runbook"},
        '"1"',
    ),
    Endpoint("DELETE", "/v1/notes/{note_id}", "Delete a team note", "note", (204, 403, 404, 401)),
    Endpoint(
        "GET", "/v1/notes/{note_id}/comments", "List comments", "comment", (200, 200, 404, 401)
    ),
    Endpoint(
        "POST",
        "/v1/notes/{note_id}/comments",
        "Add a comment",
        "note",
        (201, 201, 404, 401),
        lambda _: {"body": "Looks good"},
    ),
    Endpoint(
        "PATCH",
        "/v1/notes/{note_id}/comments/{comment_id}",
        "Edit Bob's comment",
        "comment",
        (403, 200, 404, 401),
        lambda _: {"body": "Edited"},
    ),
    Endpoint(
        "DELETE",
        "/v1/notes/{note_id}/comments/{comment_id}",
        "Delete Bob's comment",
        "comment",
        (204, 204, 404, 401),
    ),
]


@dataclass
class Report:
    matrix: list[tuple[Endpoint, list[Result]]] = field(default_factory=list)
    scenarios: list[Result] = field(default_factory=list)

    @property
    def results(self) -> list[Result]:
        return [result for _, results in self.matrix for result in results] + self.scenarios

    @property
    def failures(self) -> list[Result]:
        return [result for result in self.results if not result.passed]


def generate(send: Send, token_for: Callable[[str], str]) -> Report:
    report = Report()
    for endpoint in ENDPOINTS:
        results = [
            _call_endpoint(World(send, token_for), endpoint, caller, expected)
            for caller, expected in zip(CALLERS, endpoint.expected, strict=True)
        ]
        report.matrix.append((endpoint, results))
    report.scenarios = _scenarios(lambda: World(send, token_for))
    return report


def _call_endpoint(world: World, endpoint: Endpoint, caller: str, expected: int) -> Result:
    if endpoint.needs in ("team", "note", "comment"):
        world.add_team()
    if endpoint.needs in ("note", "comment"):
        world.add_note()
    if endpoint.needs == "comment":
        world.add_comment()
    path = endpoint.path.format(
        team_id=world.ids.get("team"),
        user_id=world.ids.get("bob"),
        note_id=world.ids.get("note"),
        comment_id=world.ids.get("comment"),
    )
    body = endpoint.body(world) if endpoint.body else None
    call = Call(endpoint.method, path, body, endpoint.if_match)
    return Result(
        endpoint.purpose, caller, world.setup, call, world.request(caller, call), expected
    )


def _scenarios(new_world: Callable[[], World]) -> list[Result]:
    results: list[Result] = []

    def check(world: World, title: str, caller: str, expected: int, call: Call) -> None:
        reply = world.request(caller, call)
        results.append(Result(title, caller, list(world.setup), call, reply, expected))

    world = new_world()
    world.add_team()
    world.add_note(shared=False)
    note = f"/v1/notes/{world.ids['note']}"
    check(world, "The author reads their private note", ALICE, 200, Call("GET", note))
    check(world, "A teammate cannot see a private note", BOB, 404, Call("GET", note))
    share = Call("PATCH", note, {"team_id": world.ids["team"]}, '"1"')
    check(world, "The author shares it with the team", ALICE, 200, share)
    world.setup.append(f"Alice shares it: PATCH {note} -> 200")
    check(world, "The teammate can now read it", BOB, 200, Call("GET", note))

    world = new_world()
    world.add_team()
    world.add_note()
    note = f"/v1/notes/{world.ids['note']}"
    edit = Call("PATCH", note, {"title": "Bob's title"}, '"1"')
    world.prepare(BOB, "edits version 1, making version 2", edit)
    stale = Call("PATCH", note, {"title": "Alice's title"}, '"1"')
    check(world, "An edit based on an old version is refused", ALICE, 412, stale)
    check(world, "The earlier edit is safe", ALICE, 200, Call("GET", note))
    missing = Call("PATCH", note, {"title": "No version"})
    check(world, "An edit must say which version it is based on", ALICE, 428, missing)
    blank = Call("PATCH", note, {"title": "  "}, '"2"')
    check(world, "A blank title is invalid", ALICE, 422, blank)
    unshare = Call("PATCH", note, {"team_id": None}, '"2"')
    check(world, "A teammate cannot make someone's note private", BOB, 403, unshare)
    check(world, "Search finds words in notes", BOB, 200, Call("GET", "/v1/notes?q=bob"))
    paged = Call("GET", f"/v1/teams/{world.ids['team']}/members?limit=1")
    check(world, "A page says where the next one starts", BOB, 200, paged)

    world = new_world()
    world.add_team()
    world.add_note(author=BOB)
    note = f"/v1/notes/{world.ids['note']}"
    hide = Call("PATCH", note, {"team_id": None}, '"1"')
    check(world, "Even an admin cannot make someone's note private", ALICE, 403, hide)
    check(world, "An admin can delete a member's note", ALICE, 204, Call("DELETE", note))
    world.setup.append(f"Alice deletes it: DELETE {note} -> 204")
    check(world, "It is then gone for its author too", BOB, 404, Call("GET", note))

    world = new_world()
    world.add_team()
    world.add_note()
    admin = world.prepare(ALICE, "looks up her user ID", Call("GET", "/v1/me"))["id"]
    leave = Call("DELETE", f"/v1/teams/{world.ids['team']}/members/{admin}")
    check(world, "The last admin cannot leave", ALICE, 409, leave)
    remove = Call("DELETE", f"/v1/teams/{world.ids['team']}/members/{world.ids['bob']}")
    world.prepare(ALICE, "removes Bob from the team", remove)
    read = Call("GET", f"/v1/notes/{world.ids['note']}")
    check(world, "A removed member loses access at once", BOB, 404, read)
    return results


# --- Markdown ---


def render(report: Report) -> str:
    failed = len(report.failures)
    lines = [
        "# API report",
        "",
        f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `python -m app.dev.report`.",
        "",
        f"**{len(report.results) - failed} of {len(report.results)} calls returned the expected "
        "status.**",
        "",
        "Every call below was made over HTTP to the running service, with its own new team, notes",
        "and users. Tokens are left out.",
        "",
        "| Caller | Who they are |",
        "|---|---|",
        *(f"| {caller} | {description} |" for caller, description in CALLERS.items()),
        "",
        "## Summary",
        "",
        f"| Endpoint | Purpose | {' | '.join(CALLERS)} |",
        "|---|---|" + "---|" * len(CALLERS),
    ]
    for endpoint, results in report.matrix:
        cells = " | ".join(_cell(result) for result in results)
        lines.append(f"| `{endpoint.method} {endpoint.path}` | {endpoint.purpose} | {cells} |")
    lines += ["", "| Scenario | Caller | Status |", "|---|---|---|"]
    lines += [f"| {r.title} | {r.caller} | {_cell(r)} |" for r in report.scenarios]

    lines += ["", "## Every endpoint, as every caller"]
    for endpoint, results in report.matrix:
        lines += ["", f"### {endpoint.method} {endpoint.path}", "", f"{endpoint.purpose}."]
        for result in results:
            lines += ["", f"#### {result.caller} ({CALLERS[result.caller]})", *_details(result)]
    lines += ["", "## Scenarios"]
    for result in report.scenarios:
        lines += ["", f"### {result.title} ({result.caller})", *_details(result)]
    return "\n".join(lines) + "\n"


def _cell(result: Result) -> str:
    if result.passed:
        return str(result.reply.status)
    return f"**{result.reply.status}, expected {result.expected}**"


def _details(result: Result) -> list[str]:
    call, reply = result.call, result.reply
    request = [f"{call.method} {call.path}"]
    if result.caller != NOBODY:
        request.append(f"Authorization: Bearer <{result.caller}'s token>")
    if call.if_match is not None:
        request.append(f"If-Match: {call.if_match}")
    if call.body is not None:
        request += ["Content-Type: application/json", "", json.dumps(call.body, indent=2)]

    response = [f"{reply.status} {HTTPStatus(reply.status).phrase}"]
    shown = ("content-type", "etag", "www-authenticate")
    response += [f"{name}: {reply.headers[name]}" for name in shown if name in reply.headers]
    if reply.text:
        response += ["", json.dumps(reply.json(), indent=2)]

    verdict = "as expected" if result.passed else f"FAILED, expected {result.expected}"
    return [
        "",
        "**Setup**",
        "",
        *([f"{n}. {step}" for n, step in enumerate(result.setup, 1)] or ["None needed."]),
        "",
        "**Call**",
        "",
        "```http",
        *request,
        "```",
        "",
        f"**Return** ({verdict})",
        "",
        "```http",
        *response,
        "```",
    ]


def http_sender(base_url: str) -> Send:
    def send(method: str, path: str, headers: dict[str, str], body: str | None) -> Reply:
        data = body.encode() if body is not None else None
        request = Request(base_url + path, data=data, headers=headers, method=method)
        try:
            response = urlopen(request, timeout=10)
        except HTTPError as error:
            response = error
        with response:
            found = {name.lower(): value for name, value in response.headers.items()}
            return Reply(response.status, found, response.read().decode())

    return send


def covered_operations() -> set[tuple[str, str]]:
    return {(endpoint.method.lower(), endpoint.path) for endpoint in ENDPOINTS}


def main() -> None:
    settings = Settings()  # type: ignore[call-arg]
    report = generate(http_sender("http://127.0.0.1:8000"), lambda name: issue(settings, name))
    print(render(report))
    if report.failures:
        sys.exit(f"{len(report.failures)} calls did not return the expected status.")


if __name__ == "__main__":
    main()
