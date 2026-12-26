# Team Notes

A REST service where several small teams capture, share and discuss notes.

- Notes are private to their author until shared with a team.
- Anyone on the team can read, edit and comment on a shared note.
- Comments belong to the person who wrote them.
- If two people edit the same note at once, nobody's work is silently overwritten.

Built with Python, FastAPI and PostgreSQL.

## Running the service

You need Docker with Compose. Nothing else has to be installed.

**1. Start it.** This starts PostgreSQL, creates the tables, then starts the API.

```bash
docker compose up --build --wait
```

Interactive API docs are at <http://localhost:8000/docs>. If port 8000 is taken, set `API_PORT`.

**2. Add demo data.** Alice (admin) and Bob share a team called Platform. Carol is not in it.

```bash
docker compose exec -T api python -m app.dev.seed
```

**3. Get tokens.** This command stands in for a real identity provider. To use `/docs` instead of
the examples below, print a token and paste it into **Authorize**.

```bash
ALICE=$(docker compose exec -T api python -m app.dev.token alice)
BOB=$(docker compose exec -T api python -m app.dev.token bob)
```

**4. Try it.** These examples use a Bash shell (Git Bash works on Windows).

```bash
API=http://localhost:8000/v1

# Alice writes a private note, and looks up her team
NOTE=$(curl -s $API/notes -H "Authorization: Bearer $ALICE" -H "Content-Type: application/json" \
  -d '{"title": "On-call guide", "body": "Check the dashboard."}' | sed -E 's/.*"id":"([^"]+)".*/\1/')
TEAM=$(curl -s $API/me -H "Authorization: Bearer $ALICE" | sed -E 's/.*"id":"([^"]+)".*/\1/')

# Bob cannot see it yet: 404
curl -i $API/notes/$NOTE -H "Authorization: Bearer $BOB"

# Alice shares it with the team, saying she is editing version 1: 200, now version 2
curl -i -X PATCH $API/notes/$NOTE -H "Authorization: Bearer $ALICE" -H 'If-Match: "1"' \
  -H "Content-Type: application/json" -d "{\"team_id\": \"$TEAM\"}"

# Bob edits version 2: 200, now version 3
curl -i -X PATCH $API/notes/$NOTE -H "Authorization: Bearer $BOB" -H 'If-Match: "2"' \
  -H "Content-Type: application/json" -d '{"body": "Check the dashboard, then the logs."}'

# Alice also edits version 2, which is now out of date: 412, and Bob's edit is safe
curl -i -X PATCH $API/notes/$NOTE -H "Authorization: Bearer $ALICE" -H 'If-Match: "2"' \
  -H "Content-Type: application/json" -d '{"body": "Call Bob."}'

# Bob comments
curl -i $API/notes/$NOTE/comments -H "Authorization: Bearer $BOB" \
  -H "Content-Type: application/json" -d '{"body": "Added the logs."}'
```

**5. Run the tests.** They use their own in-memory database, never your notes.

```bash
docker compose run --build --rm test
```

**6. Stop it.** Add `-v` to erase the notes as well.

```bash
docker compose --profile test down
```

### Settings

Set these in the environment or a `.env` file. The defaults in `compose.yaml` are for local
development only.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Where PostgreSQL is. Compose sets this for you |
| `POSTGRES_PASSWORD` | Password for the Compose database, fixed when its volume is first created |
| `JWT_ISSUER`, `JWT_AUDIENCE` | Who must have issued a token, and for which service |
| `JWT_JWKS_URL` | Your identity provider's public keys. Use this in production |
| `JWT_SECRET` | A shared secret of 32 bytes or more, for development. Set it blank when using `JWT_JWKS_URL` |
| `DEFAULT_TEAM`, `DEFAULT_TEAM_ADMIN_EMAIL` | Optional. Run one deployment per team: everyone who signs in joins this team |
| `DOCS_ENABLED` | Set to `false` to turn off `/docs` |
| `API_PORT` | Port on your machine. Defaults to 8000 |

**In production**, put HTTPS in front of the service, because anyone who intercepts a bearer token
can use it until it expires. With `DEFAULT_TEAM`, make sure your identity provider issues tokens
only to that team. For another architecture, build with
`docker buildx build --platform linux/amd64,linux/arm64 .`

## API

Everything under `/v1` needs an `Authorization: Bearer` token. Only `/health` and `/docs` do not.

| Method and path | Purpose | Who |
|---|---|---|
| `GET /v1/me` | Your profile, teams and roles | Anyone signed in |
| `POST /v1/teams` | Create a team and become its admin | Anyone signed in |
| `GET /v1/teams/{id}/members` | List members | Team members |
| `POST /v1/teams/{id}/members` | Add someone by email, even before they first sign in | Team admins |
| `PATCH`, `DELETE /v1/teams/{id}/members/{user_id}` | Change a role, or remove someone | Team admins |
| `POST /v1/notes` | Create a note, private unless `team_id` is given | Anyone signed in |
| `GET /v1/notes` | List by `team_id`, `visibility`, `tag` or search text `q` | Shows only what you can see |
| `GET`, `PATCH /v1/notes/{id}` | Read or edit. Editing needs `If-Match` | Author if private, else team members |
| `DELETE /v1/notes/{id}` | Delete | Author or team admin |
| `GET`, `POST /v1/notes/{id}/comments` | List or add comments | Anyone who can read the note |
| `PATCH /v1/notes/{id}/comments/{comment_id}` | Edit a comment | Its author |
| `DELETE /v1/notes/{id}/comments/{comment_id}` | Delete a comment | Its author or a team admin |

Every list takes `limit` (up to 100) and `offset`, and returns `next_offset`, which is `null` on the
last page. Errors use `application/problem+json`.

## Design choices

### 1. The storage can be replaced without touching the rules

```text
app/
  api/        HTTP only: routes, JSON formats, error mapping
  services/   Use cases: load, check the policy, change, save
  domain/     Concepts, permission rules, and the interfaces (ports) for storage and tokens
  adapters/   PostgreSQL, in-memory and JWT implementations of those interfaces
  main.py     The only place that chooses adapters
```

The interfaces describe behavior, not SQL. "Update this note only if it is still version 3" must be
atomic, for example, but each adapter decides how. One set of
[contract tests](tests/contract) runs against both the PostgreSQL and in-memory adapters, which
shows the boundary is real and gives any new adapter a specification to meet.

**The tradeoff:** more files than a small service strictly needs, so I added interfaces only where
something external could change: storage and identity. Swapping databases is still work. It needs an
adapter, a schema and a data migration, and search would behave a little differently.

### 2. A note is the team's document, but a comment is one person's words

Teammates can improve a shared note without waiting for its author, while nobody can rewrite what
someone else said. Two rules follow from that:

- Only the author can change who a note is shared with. Otherwise a teammate could hide it from
  everyone else.
- A note you cannot see returns `404`, not `403`, so its existence is not revealed.

A note belongs to one team or none, so it lives at `/notes/{id}` and its address does not change when
it is shared. Comments cannot exist without a note, so they are nested under it and always follow its
visibility.

**The tradeoff:** a note cannot be shared with two teams, and there is no read-only role.

**What happens when things change:**

| Event | Result |
|---|---|
| A note's author leaves the team | The note stays with the team and they are still its author, but they cannot reach it unless they rejoin. Nobody else can make it private |
| An admin deletes someone's note | It disappears for everyone, along with its comments |
| A note is made private | Only its author can see it or its comments. Sharing it again brings the comments back |
| Someone's email changes | They keep their account, and an invitation sent to the new address reaches them at their next request |
| A team is no longer needed | Teams cannot be deleted yet. The database refuses to remove one that still has members or notes |

Mistakes here would expose another team's information, so [the isolation tests](tests/security) try
every endpoint that takes a note or team ID as a member and an admin of a different team, on both
storage adapters.

### 3. Simultaneous edits are rejected, not merged or lost

Since a whole team can edit a note, two people will eventually do so at once. Every edit must say
which version it was based on, using the standard `ETag` and `If-Match` headers. If the note has moved
on, the edit gets `412` and nothing is overwritten. PostgreSQL checks the version inside the `UPDATE`
itself, so this holds under real concurrency without locks.

**The tradeoff:** the client has to reload and reapply the change. Live merging, as in Google Docs,
would be friendlier but far more complex than small teams need.

### Smaller decisions

- **Sign-in is external.** The service checks a token's signature, issuer, audience and expiry, and
  never handles passwords. Team membership stays in our database, so removing someone takes effect
  on their next request rather than when their token expires. The provider must include `email` and
  `email_verified` claims, because invitations are matched by verified email. After
  that first match, people are recognized by the token's permanent `sub`, not their email.
- **PostgreSQL does the searching**, so there is no second system to run or keep in sync.
- **Deletes are soft.** Rows are kept for recovery, though there is no restore endpoint yet.
- **Logs hold no private content.** Each request is one JSON line with its path, status, duration and
  user ID. Tokens, search text, note contents and error messages are left out, because a database
  error can quote the row that failed. Errors record their type and location instead.
- **Offset pagination** is simple and gives totals. A list can shift between pages if notes change.

## With more time

1. **Sync teams from the identity provider.** Today, team admins add members by email. I would import
   users and groups from the organization's identity provider (for example, Entra ID, Okta or LDAP)
   and let a service admin map each group to a team and role. Joining or leaving a group would then
   update team membership automatically. This needs a service admin role, a table of group mappings,
   and a marker for synced memberships so a sync never removes people added by hand. The main
   tradeoff is delay: someone removed from a group keeps access until the next sync, unless the
   provider can push changes through SCIM.
2. **Edit history.** `updated_by` shows only the latest editor. Keeping each version would show who
   changed what and allow restoring earlier text.
3. **Operations.** Continuous integration, an audit log, metrics, rate limiting, and a readiness check
   that includes the database.
4. **Cursor pagination**, if lists grow long enough for shifting pages to matter.
5. **A read-only role, deleting teams and restoring deleted notes**, if teams ask for them.
