# Team Notes

A REST service where several small teams capture, share and discuss notes. Built with Python,
FastAPI and PostgreSQL.

- Notes are private until their author shares them with a team.
- Anyone on the team can read, edit and comment on a shared note.
- Only a comment's author can edit it.

## Running the service

You only need Docker.

```bash
# Start it
docker compose up --build --wait

# Add demo data: Alice (admin) and Bob share a team, Carol is not in it
docker compose exec -T api python -m app.dev.seed

# Print a token for alice, bob or carol
docker compose exec -T api python -m app.dev.token alice
```

To try the API in your browser:

1. Open <http://localhost:8000/docs> and click **Authorize**.
2. Paste the token, without the word `Bearer`, then click **Authorize** and **Close**.
3. Open `GET /v1/me`, then click **Try it out** and **Execute**. If the token works, you get a `200`
   with that person's profile. A mistyped token gives a `401`.

   ![GET /v1/me returning 200 with Alice's profile and her admin role in the Platform team](docs/images/me-response.png)

To switch user, click **Authorize**, then **Logout**, and paste another person's token. Reloading the
page also signs you out.

When you have finished:

```bash
# Stop the service (add -v to erase the notes)
docker compose --profile test down
```

### Testing

The tests run in Docker and use their own database, never your notes.

```bash
docker compose run --build --rm test

# With code coverage
docker compose run --build --rm test pytest --cov
```

| Tests | What they check | Storage |
|---|---|---|
| [unit](tests/unit) | Permission rules, use cases, token checks and settings | In-memory |
| [contract](tests/contract) | Every storage adapter behaves the same, including simultaneous edits and sign-ins | Both |
| [api](tests/api) | Requests, responses, validation, error format, and that logs hold no private content | In-memory |
| [security](tests/security) | Nobody can reach another team's data or someone else's private notes | Both |
| [e2e](tests/e2e) | The complete service: configuration, demo data, and sign-in with an identity provider's keys | Mostly PostgreSQL |

### Settings

Set these in the environment or in a `.env` file next to `compose.yaml`.

| Variable | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | Database password |
| `JWT_ISSUER`, `JWT_AUDIENCE` | Who must have issued a token, and for which service |
| `JWT_JWKS_URL` | Your identity provider's public keys, for production |
| `JWT_SECRET` | Shared signing secret, for local use. Set it blank when using `JWT_JWKS_URL` |
| `DEFAULT_TEAM`, `DEFAULT_TEAM_ADMIN_EMAIL` | Optional: run one deployment per team, which everyone who signs in joins |
| `DOCS_ENABLED`, `API_PORT` | Turn off `/docs`, or change the local port |

> **The secrets in `compose.yaml` are for local use only.** They are public, so anyone could use them
> to sign in as any user. In production, set `JWT_JWKS_URL` so the service holds no signing secret,
> supply the database password from a secrets manager, and put HTTPS in front of the service.

## API

Everything under `/v1` needs an `Authorization: Bearer <token>` header. Requests and responses are JSON.
The full reference is at `/docs` while the service is running, and the [API report](docs/api-report.md)
shows a real request and response for every endpoint. Fields marked `?` are optional.

**Users and teams**

| Endpoint | Purpose | Send | Returns | Who |
|---|---|---|---|---|
| `GET /v1/me` | Your profile | | `200` User, with teams and roles | Anyone signed in |
| `POST /v1/teams` | Create a team and become its admin | `name` | `201` Team | Anyone signed in |
| `GET /v1/teams/{team_id}/members` | List members | | `200` List of Members | Team members |
| `POST /v1/teams/{team_id}/members` | Add someone by email | `email`, `role?` | `201` Member | Team admins |
| `PATCH /v1/teams/{team_id}/members/{user_id}` | Change a role | `role` | `200` Member | Team admins |
| `DELETE /v1/teams/{team_id}/members/{user_id}` | Remove someone | | `204` No content | Team admins |

**Notes**

| Endpoint | Purpose | Send | Returns | Who |
|---|---|---|---|---|
| `POST /v1/notes` | Create a note, private unless `team_id` is given | `title`, `body?`, `tags?`, `team_id?` | `201` Note | Anyone signed in |
| `GET /v1/notes` | List or search the notes you can see | Query: `team_id?`, `visibility?`, `tag?`, `q?` | `200` List of Notes, without `body` | Anyone signed in |
| `GET /v1/notes/{note_id}` | Read a note | | `200` Note | Author if private, otherwise team members |
| `PATCH /v1/notes/{note_id}` | Edit, share or make private | `If-Match` header, and any of `title`, `body`, `tags`, `team_id` | `200` Note | Same as reading. Only the author can change `team_id` |
| `DELETE /v1/notes/{note_id}` | Delete a note | | `204` No content | Author or team admin |

**Comments**

| Endpoint | Purpose | Send | Returns | Who |
|---|---|---|---|---|
| `GET /v1/notes/{note_id}/comments` | List comments, oldest first | | `200` List of Comments | Anyone who can read the note |
| `POST /v1/notes/{note_id}/comments` | Add a comment | `body` | `201` Comment | Anyone who can read the note |
| `PATCH /v1/notes/{note_id}/comments/{comment_id}` | Edit a comment | `body` | `200` Comment | The comment's author |
| `DELETE /v1/notes/{note_id}/comments/{comment_id}` | Delete a comment | | `204` No content | The comment's author or a team admin |

`GET /health` returns `200` and needs no token.

### Returned data

| Type | Fields |
|---|---|
| User | `id`, `email`, `name`, `teams` (each with `id`, `name`, `role`) |
| Team | `id`, `name` |
| Member | `user_id`, `email`, `name`, `role` (`member` or `admin`) |
| Note | `id`, `title`, `body`, `tags`, `team_id`, `author_id`, `updated_by`, `version`, `created_at`, `updated_at` |
| Comment | `id`, `note_id`, `author_id`, `body`, `created_at`, `updated_at` |
| List | `items`, `total`, `limit`, `offset`, `next_offset` |

- IDs are UUIDs and times are UTC. A `team_id` of `null` means the note is private.
- Lists accept `limit` (1 to 100, default 20) and `offset`. `next_offset` is `null` on the last page.
- Responses containing one full Note also have an `ETag` header, such as `"3"`. Send it back as
  `If-Match` when editing.

For example, `GET /v1/notes/{note_id}` returns:

```json
{
  "id": "7ddab7be-b41a-4dce-88dd-d887292dc7dc",
  "title": "Deploy runbook",
  "body": "Tell the team.",
  "tags": ["ops"],
  "team_id": "bb23eb58-891d-4f4d-bd47-22532423da04",
  "author_id": "e1935a3a-13db-4c5c-b86a-40f9a402ec47",
  "updated_by": "bc9cdd4a-b68a-454e-8e9d-bec6529b1d74",
  "version": 3,
  "created_at": "2026-12-26T19:08:28.512034Z",
  "updated_at": "2026-12-26T19:08:30.079871Z"
}
```

### Errors

Errors use the standard `application/problem+json` format, with `title`, `status` and `detail`. Invalid
input also returns `errors`, naming each field.

| Status | Meaning |
|---|---|
| `401` | The token is missing, invalid or expired |
| `403` | You are not allowed to do this, or your token has no verified email |
| `404` | It does not exist, or you cannot see it |
| `409` | They are already in the team, or the change would leave it without an admin |
| `412` | The note changed since you read it |
| `422` | The input is invalid |
| `428` | The `If-Match` header is missing |

## Design choices

### 1. Storage can be replaced without touching the rules

```text
app/
  api/        HTTP: routes, JSON formats, error mapping
  services/   Use cases: load, check permission, change, save
  domain/     Concepts, permission rules, and interfaces for storage and tokens
  adapters/   PostgreSQL, in-memory and JWT implementations of those interfaces
```

The business rules do not know which database is in use. One set of [contract tests](tests/contract)
runs against both the PostgreSQL and in-memory adapters, and any new adapter must pass it too.

**Tradeoff:** more files than a small service strictly needs, so only storage and identity have
interfaces. Changing database would still take a new adapter, a schema and a data migration.

### 2. A note belongs to the team, but a comment belongs to a person

Teammates can improve a shared note, but nobody can rewrite what someone else said. Only a note's
author can change who it is shared with, so a teammate cannot hide it from the team. A note you cannot
see returns `404`, so its existence is not revealed.

- If the author leaves the team, the note stays and the author loses access.
- If a note is made private or deleted, its comments are hidden with it.
- Teams cannot be deleted yet.

Mistakes here would expose another team's information, so the [isolation tests](tests/security) try
every note and team endpoint as members of a different team.

**Tradeoff:** a note belongs to at most one team, and there is no read-only role.

### 3. Simultaneous edits are rejected, not lost

Every edit must say which version it was based on, using the standard `ETag` and `If-Match` headers. If
someone else has changed the note since, the edit gets `412` and nothing is overwritten.

**Tradeoff:** the client has to reload and try again. Live merging would be friendlier, but far more
complex than small teams need.

### Technology

| Choice | Why | Tradeoff |
|---|---|---|
| **Python** | Quick to write and easy to read, so the rules are clear to anyone reviewing them | Slower than Go or Java, but a notes service spends most of its time waiting for the database |
| **FastAPI** | Quick and simple, with validation and API docs built in. It does not dictate how data is stored, unlike Django, whose models are tied to its own database layer | The project's structure is left to us |
| **PostgreSQL** | Users, teams and notes are related data, and it enforces those links. It handles simultaneous edits safely and has search built in, so there is no second system to run | More to run than SQLite, and simpler search than a dedicated engine such as Elasticsearch |
| **Docker** | Building, testing and running work the same way on any machine, with nothing else to install. The same setup can build for Intel/AMD or ARM servers | Docker itself is required, and Compose suits one machine. A larger deployment would need something like Kubernetes |

### Smaller decisions

- **Sign-in is external.** The service checks tokens but never handles passwords. Your provider must
  include a verified email, which matches people to invitations the first time they sign in.
- **Team membership is in our database, not the token**, so removing someone takes effect immediately.
- **Logs leave out tokens, search text and note contents.**

## With more time

1. **Sync teams from the identity provider.** Import users and groups (for example, from Entra ID, Okta
   or LDAP) and let a service admin map groups to teams, so nobody has to add people by hand.
2. **Edit history**, to see who changed what and restore earlier text.
3. **Operations:** continuous integration, an audit log, metrics and rate limiting.
4. **Smaller features:** a read-only role, deleting teams and restoring deleted notes.
