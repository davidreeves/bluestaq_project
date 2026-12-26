# API report

Generated 2026-12-26 19:35 UTC by `python -m app.dev.report`.

**80 of 80 calls returned the expected status.**

Every call below was made over HTTP to the running service, with its own new team, notes
and users. Tokens are left out.

| Caller | Who they are |
|---|---|
| Alice | team admin, and author of the note |
| Bob | team member, and author of the comment |
| Carol | signed in, but not in the team |
| No token | not signed in |

## Summary

| Endpoint | Purpose | Alice | Bob | Carol | No token |
|---|---|---|---|---|---|
| `GET /health` | Check the service is up | 200 | 200 | 200 | 200 |
| `GET /v1/me` | Your profile and teams | 200 | 200 | 200 | 401 |
| `POST /v1/teams` | Create a team | 201 | 201 | 201 | 401 |
| `GET /v1/teams/{team_id}/members` | List members | 200 | 200 | 404 | 401 |
| `POST /v1/teams/{team_id}/members` | Add Carol by email | 201 | 403 | 404 | 401 |
| `PATCH /v1/teams/{team_id}/members/{user_id}` | Make Bob an admin | 200 | 403 | 404 | 401 |
| `DELETE /v1/teams/{team_id}/members/{user_id}` | Remove Bob | 204 | 403 | 404 | 401 |
| `POST /v1/notes` | Create a note in the team | 201 | 201 | 404 | 401 |
| `GET /v1/notes` | List visible notes | 200 | 200 | 200 | 401 |
| `GET /v1/notes/{note_id}` | Read a team note | 200 | 200 | 404 | 401 |
| `PATCH /v1/notes/{note_id}` | Edit a team note | 200 | 200 | 404 | 401 |
| `DELETE /v1/notes/{note_id}` | Delete a team note | 204 | 403 | 404 | 401 |
| `GET /v1/notes/{note_id}/comments` | List comments | 200 | 200 | 404 | 401 |
| `POST /v1/notes/{note_id}/comments` | Add a comment | 201 | 201 | 404 | 401 |
| `PATCH /v1/notes/{note_id}/comments/{comment_id}` | Edit Bob's comment | 403 | 200 | 404 | 401 |
| `DELETE /v1/notes/{note_id}/comments/{comment_id}` | Delete Bob's comment | 204 | 204 | 404 | 401 |

| Scenario | Caller | Status |
|---|---|---|
| The author reads their private note | Alice | 200 |
| A teammate cannot see a private note | Bob | 404 |
| The author shares it with the team | Alice | 200 |
| The teammate can now read it | Bob | 200 |
| An edit based on an old version is refused | Alice | 412 |
| The earlier edit is safe | Alice | 200 |
| An edit must say which version it is based on | Alice | 428 |
| A blank title is invalid | Alice | 422 |
| A teammate cannot make someone's note private | Bob | 403 |
| Search finds words in notes | Bob | 200 |
| A page says where the next one starts | Bob | 200 |
| Even an admin cannot make someone's note private | Alice | 403 |
| An admin can delete a member's note | Alice | 204 |
| It is then gone for its author too | Bob | 404 |
| The last admin cannot leave | Alice | 409 |
| A removed member loses access at once | Bob | 404 |

## Every endpoint, as every caller

### GET /health

Check the service is up.

#### Alice (team admin, and author of the note)

**Setup**

None needed.

**Call**

```http
GET /health
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "status": "ok"
}
```

#### Bob (team member, and author of the comment)

**Setup**

None needed.

**Call**

```http
GET /health
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "status": "ok"
}
```

#### Carol (signed in, but not in the team)

**Setup**

None needed.

**Call**

```http
GET /health
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "status": "ok"
}
```

#### No token (not signed in)

**Setup**

None needed.

**Call**

```http
GET /health
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "status": "ok"
}
```

### GET /v1/me

Your profile and teams.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/d81652e9-ec31-436d-a3c5-80a6a54855b5/members -> 201

**Call**

```http
GET /v1/me
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "id": "5ac48f9d-b494-484d-a5e0-e7af184cbfb0",
  "email": "alice-f9fe2e68@example.com",
  "name": "Alice-F9Fe2E68",
  "teams": [
    {
      "id": "d81652e9-ec31-436d-a3c5-80a6a54855b5",
      "name": "Platform",
      "role": "admin"
    }
  ]
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/1236a3b3-6f42-4a74-97f8-da09c650ab49/members -> 201

**Call**

```http
GET /v1/me
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "id": "67597bbc-c214-4993-8b3e-854516415b71",
  "email": "bob-6e5d6e34@example.com",
  "name": "Bob-6E5D6E34",
  "teams": [
    {
      "id": "1236a3b3-6f42-4a74-97f8-da09c650ab49",
      "name": "Platform",
      "role": "member"
    }
  ]
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/e3e698d2-9700-44dd-8281-6e41109eb84d/members -> 201

**Call**

```http
GET /v1/me
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "id": "b16f8f29-8c60-4336-9360-2d6199988137",
  "email": "carol-43ab9602@example.com",
  "name": "Carol-43Ab9602",
  "teams": []
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/b1d3f5b2-f740-4532-8c8e-1a7dc985ea3b/members -> 201

**Call**

```http
GET /v1/me
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### POST /v1/teams

Create a team.

#### Alice (team admin, and author of the note)

**Setup**

None needed.

**Call**

```http
POST /v1/teams
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "name": "Security"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json

{
  "id": "60436a3f-af76-4e50-a764-01f52e35c287",
  "name": "Security"
}
```

#### Bob (team member, and author of the comment)

**Setup**

None needed.

**Call**

```http
POST /v1/teams
Authorization: Bearer <Bob's token>
Content-Type: application/json

{
  "name": "Security"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json

{
  "id": "efe5571a-0b1a-40de-9869-bc57781f099c",
  "name": "Security"
}
```

#### Carol (signed in, but not in the team)

**Setup**

None needed.

**Call**

```http
POST /v1/teams
Authorization: Bearer <Carol's token>
Content-Type: application/json

{
  "name": "Security"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json

{
  "id": "c78e3595-433f-4de9-b846-12e2bdabdd0a",
  "name": "Security"
}
```

#### No token (not signed in)

**Setup**

None needed.

**Call**

```http
POST /v1/teams
Content-Type: application/json

{
  "name": "Security"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### GET /v1/teams/{team_id}/members

List members.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c3ed1e1c-a6b5-4da4-8a05-d5d967db1193/members -> 201

**Call**

```http
GET /v1/teams/c3ed1e1c-a6b5-4da4-8a05-d5d967db1193/members
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "user_id": "f2ab0994-dfc1-488e-9ebb-be3693f8446e",
      "email": "alice-73bc37e0@example.com",
      "name": "Alice-73Bc37E0",
      "role": "admin"
    },
    {
      "user_id": "bd2233fb-5fa0-4147-b691-0f2f2bd89ab9",
      "email": "bob-73bc37e0@example.com",
      "name": null,
      "role": "member"
    }
  ],
  "total": 2,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/505e7350-1250-4e80-b21c-35326201c0fb/members -> 201

**Call**

```http
GET /v1/teams/505e7350-1250-4e80-b21c-35326201c0fb/members
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "user_id": "997d606c-194e-4df6-b49f-dfec0bf09bf1",
      "email": "alice-3a82f909@example.com",
      "name": "Alice-3A82F909",
      "role": "admin"
    },
    {
      "user_id": "ae5638b4-bbd6-4561-b244-02389d273f39",
      "email": "bob-3a82f909@example.com",
      "name": "Bob-3A82F909",
      "role": "member"
    }
  ],
  "total": 2,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/5354b71f-c84d-4569-9acc-1aaef1a94ccc/members -> 201

**Call**

```http
GET /v1/teams/5354b71f-c84d-4569-9acc-1aaef1a94ccc/members
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Team not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/3cb3cbdc-ffa7-4394-a4bd-44014a33e4a1/members -> 201

**Call**

```http
GET /v1/teams/3cb3cbdc-ffa7-4394-a4bd-44014a33e4a1/members
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### POST /v1/teams/{team_id}/members

Add Carol by email.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/815bce06-fe96-478a-8bda-326d251ab3ba/members -> 201

**Call**

```http
POST /v1/teams/815bce06-fe96-478a-8bda-326d251ab3ba/members
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "email": "carol-a3788def@example.com",
  "role": "member"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json

{
  "user_id": "05bf09f5-c463-480f-a633-d4431928b9f8",
  "email": "carol-a3788def@example.com",
  "name": null,
  "role": "member"
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/b1461054-f88b-4a2f-9203-cb735f0325d2/members -> 201

**Call**

```http
POST /v1/teams/b1461054-f88b-4a2f-9203-cb735f0325d2/members
Authorization: Bearer <Bob's token>
Content-Type: application/json

{
  "email": "carol-15635823@example.com",
  "role": "member"
}
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only a team admin can manage members."
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/5811646d-7098-47e4-9f3a-58083d88ce2f/members -> 201

**Call**

```http
POST /v1/teams/5811646d-7098-47e4-9f3a-58083d88ce2f/members
Authorization: Bearer <Carol's token>
Content-Type: application/json

{
  "email": "carol-4770f481@example.com",
  "role": "member"
}
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Team not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/1bb6c650-84cd-43ac-b169-296f7e6a186f/members -> 201

**Call**

```http
POST /v1/teams/1bb6c650-84cd-43ac-b169-296f7e6a186f/members
Content-Type: application/json

{
  "email": "carol-9f34d04d@example.com",
  "role": "member"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### PATCH /v1/teams/{team_id}/members/{user_id}

Make Bob an admin.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/24ef2111-2a7a-41d2-a4ff-8408e80b674e/members -> 201

**Call**

```http
PATCH /v1/teams/24ef2111-2a7a-41d2-a4ff-8408e80b674e/members/498ece7a-88f6-4e75-9773-a5b5f5c228f0
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "role": "admin"
}
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "user_id": "498ece7a-88f6-4e75-9773-a5b5f5c228f0",
  "email": "bob-f0cc75a2@example.com",
  "name": null,
  "role": "admin"
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/496f5958-d236-4f12-9d20-bbe16ffb3c3c/members -> 201

**Call**

```http
PATCH /v1/teams/496f5958-d236-4f12-9d20-bbe16ffb3c3c/members/9677cf27-02d1-4b47-a226-540e5dc1ea24
Authorization: Bearer <Bob's token>
Content-Type: application/json

{
  "role": "admin"
}
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only a team admin can manage members."
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/29b73b11-7e79-4e1b-bfb6-bc557a764404/members -> 201

**Call**

```http
PATCH /v1/teams/29b73b11-7e79-4e1b-bfb6-bc557a764404/members/56b04b40-c546-4349-9d67-443f95a8d330
Authorization: Bearer <Carol's token>
Content-Type: application/json

{
  "role": "admin"
}
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Team not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/58b42fd0-0d5e-476e-b96a-6e9a5624b218/members -> 201

**Call**

```http
PATCH /v1/teams/58b42fd0-0d5e-476e-b96a-6e9a5624b218/members/646a12ed-1711-4082-a965-59cd66920e17
Content-Type: application/json

{
  "role": "admin"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### DELETE /v1/teams/{team_id}/members/{user_id}

Remove Bob.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/940f5600-588c-49e2-9a9e-75ef12443a1c/members -> 201

**Call**

```http
DELETE /v1/teams/940f5600-588c-49e2-9a9e-75ef12443a1c/members/2293f24c-71d1-48ee-9e9f-e0b7a8777085
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
204 No Content
content-type: application/json
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/f2c37f71-e3d7-4483-86b7-b25d1b515a9e/members -> 201

**Call**

```http
DELETE /v1/teams/f2c37f71-e3d7-4483-86b7-b25d1b515a9e/members/eb2a1ae9-4af8-4f63-9a39-d53eb85bfa11
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only a team admin can manage members."
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/2eb7265b-1246-4fa8-a0b7-6e290a385f86/members -> 201

**Call**

```http
DELETE /v1/teams/2eb7265b-1246-4fa8-a0b7-6e290a385f86/members/59876716-5dda-4ff2-806b-422ab2d65f2d
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Team not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/9e3313e3-34a8-4e73-b8b8-47c591cab398/members -> 201

**Call**

```http
DELETE /v1/teams/9e3313e3-34a8-4e73-b8b8-47c591cab398/members/a95e94c5-7d38-4cb9-8fe3-48cd48027aa2
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### POST /v1/notes

Create a note in the team.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/64d2e8c8-9388-480e-abfb-3ce6239242fc/members -> 201

**Call**

```http
POST /v1/notes
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "title": "Rota",
  "body": "Week 1",
  "team_id": "64d2e8c8-9388-480e-abfb-3ce6239242fc"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json
etag: "1"

{
  "id": "d33c9afa-b8f9-44e1-86e0-4e6d8018dea5",
  "title": "Rota",
  "tags": [],
  "team_id": "64d2e8c8-9388-480e-abfb-3ce6239242fc",
  "author_id": "4916cf9c-3bf0-49e3-9588-270d7586f78c",
  "updated_by": "4916cf9c-3bf0-49e3-9588-270d7586f78c",
  "version": 1,
  "created_at": "2026-12-26T19:35:36.844162Z",
  "updated_at": "2026-12-26T19:35:36.844162Z",
  "body": "Week 1"
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/d0e417a8-5240-4a4d-a664-05ef460567d2/members -> 201

**Call**

```http
POST /v1/notes
Authorization: Bearer <Bob's token>
Content-Type: application/json

{
  "title": "Rota",
  "body": "Week 1",
  "team_id": "d0e417a8-5240-4a4d-a664-05ef460567d2"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json
etag: "1"

{
  "id": "fd26dbe2-6b25-4089-a689-02039f41c473",
  "title": "Rota",
  "tags": [],
  "team_id": "d0e417a8-5240-4a4d-a664-05ef460567d2",
  "author_id": "e2b91e75-ff16-445f-b3fd-51fbbcd521c5",
  "updated_by": "e2b91e75-ff16-445f-b3fd-51fbbcd521c5",
  "version": 1,
  "created_at": "2026-12-26T19:35:36.900335Z",
  "updated_at": "2026-12-26T19:35:36.900335Z",
  "body": "Week 1"
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c229490d-f472-499f-b0a3-0c3519af5925/members -> 201

**Call**

```http
POST /v1/notes
Authorization: Bearer <Carol's token>
Content-Type: application/json

{
  "title": "Rota",
  "body": "Week 1",
  "team_id": "c229490d-f472-499f-b0a3-0c3519af5925"
}
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Team not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/dd3163ce-89d0-4d4c-8bc8-1744eda272da/members -> 201

**Call**

```http
POST /v1/notes
Content-Type: application/json

{
  "title": "Rota",
  "body": "Week 1",
  "team_id": "dd3163ce-89d0-4d4c-8bc8-1744eda272da"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### GET /v1/notes

List visible notes.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/6e730365-4218-4e66-822c-dab886e587c1/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "id": "d736f2e9-9a6d-4594-9744-b597b3de8ca9",
      "title": "Deploy runbook",
      "tags": [
        "ops"
      ],
      "team_id": "6e730365-4218-4e66-822c-dab886e587c1",
      "author_id": "42f44270-40ab-4f0a-871f-75eaefd56b79",
      "updated_by": "42f44270-40ab-4f0a-871f-75eaefd56b79",
      "version": 1,
      "created_at": "2026-12-26T19:35:37.044021Z",
      "updated_at": "2026-12-26T19:35:37.044021Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/503d920f-706a-4e20-a297-1354fe499700/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "id": "3c3ee95a-8ad7-4dd5-b526-6e3ef23ff244",
      "title": "Deploy runbook",
      "tags": [
        "ops"
      ],
      "team_id": "503d920f-706a-4e20-a297-1354fe499700",
      "author_id": "1747a880-5990-4419-8d32-13ac56396a36",
      "updated_by": "1747a880-5990-4419-8d32-13ac56396a36",
      "version": 1,
      "created_at": "2026-12-26T19:35:37.133230Z",
      "updated_at": "2026-12-26T19:35:37.133230Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/cd82b84f-8671-45fe-a8d9-5e9f90ef6574/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/7537c547-581c-41d0-b971-280c53ec0a74/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### GET /v1/notes/{note_id}

Read a team note.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/714419be-91af-4049-92a7-43848571fce5/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes/dd67058a-5e05-494a-b81a-37d0da03e43c
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "1"

{
  "id": "dd67058a-5e05-494a-b81a-37d0da03e43c",
  "title": "Deploy runbook",
  "tags": [
    "ops"
  ],
  "team_id": "714419be-91af-4049-92a7-43848571fce5",
  "author_id": "065f0037-b4c0-4e5b-ab1b-64f09331f471",
  "updated_by": "065f0037-b4c0-4e5b-ab1b-64f09331f471",
  "version": 1,
  "created_at": "2026-12-26T19:35:37.398692Z",
  "updated_at": "2026-12-26T19:35:37.398692Z",
  "body": "Tell the team."
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c374537c-fb00-49ac-999d-361782585e8b/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes/11c3e82b-d442-45a7-9117-ac56bb63c643
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "1"

{
  "id": "11c3e82b-d442-45a7-9117-ac56bb63c643",
  "title": "Deploy runbook",
  "tags": [
    "ops"
  ],
  "team_id": "c374537c-fb00-49ac-999d-361782585e8b",
  "author_id": "57d9a3ab-2d21-409c-917b-4751902fba8f",
  "updated_by": "57d9a3ab-2d21-409c-917b-4751902fba8f",
  "version": 1,
  "created_at": "2026-12-26T19:35:37.511319Z",
  "updated_at": "2026-12-26T19:35:37.511319Z",
  "body": "Tell the team."
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/fe892ecb-50d5-4005-a275-b7acc5d38ef4/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes/6f6e97ce-28d6-4628-99e5-7368177cc958
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/56d71bb8-9be3-4dd6-892a-cbf190c7fa5b/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes/3c9835db-9665-489f-b194-4df27532e629
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### PATCH /v1/notes/{note_id}

Edit a team note.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/0eb6a821-6de0-40c5-98a0-55739276b4b0/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
PATCH /v1/notes/b3457028-abd4-4dba-9819-3845b2ea74db
Authorization: Bearer <Alice's token>
If-Match: "1"
Content-Type: application/json

{
  "title": "Better runbook"
}
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "2"

{
  "id": "b3457028-abd4-4dba-9819-3845b2ea74db",
  "title": "Better runbook",
  "tags": [
    "ops"
  ],
  "team_id": "0eb6a821-6de0-40c5-98a0-55739276b4b0",
  "author_id": "c36d6bd8-003b-430d-995e-d5f64ace23fb",
  "updated_by": "c36d6bd8-003b-430d-995e-d5f64ace23fb",
  "version": 2,
  "created_at": "2026-12-26T19:35:37.816126Z",
  "updated_at": "2026-12-26T19:35:37.838592Z",
  "body": "Tell the team."
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/5bd5f103-1c5a-4af5-89ca-6a42e2474a14/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
PATCH /v1/notes/2cbf90d1-4633-42d9-8169-dcd9283eaa8a
Authorization: Bearer <Bob's token>
If-Match: "1"
Content-Type: application/json

{
  "title": "Better runbook"
}
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "2"

{
  "id": "2cbf90d1-4633-42d9-8169-dcd9283eaa8a",
  "title": "Better runbook",
  "tags": [
    "ops"
  ],
  "team_id": "5bd5f103-1c5a-4af5-89ca-6a42e2474a14",
  "author_id": "cfbf773c-f027-4e69-8a64-7c968220ea40",
  "updated_by": "9a78d314-915d-4912-938a-7b6561783dfb",
  "version": 2,
  "created_at": "2026-12-26T19:35:37.897187Z",
  "updated_at": "2026-12-26T19:35:37.918211Z",
  "body": "Tell the team."
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/9d27c5bd-659d-4235-82e8-07e5816704aa/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
PATCH /v1/notes/a6618eed-19bc-4b19-8092-8e1609a83ea7
Authorization: Bearer <Carol's token>
If-Match: "1"
Content-Type: application/json

{
  "title": "Better runbook"
}
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/5b6f31a3-df4a-4cad-b0bf-06ecc74eafef/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
PATCH /v1/notes/19d8d02f-2f20-47a1-8f3a-1a6fe7af8e3f
If-Match: "1"
Content-Type: application/json

{
  "title": "Better runbook"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### DELETE /v1/notes/{note_id}

Delete a team note.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/f454e738-0cfe-4916-8bd3-05d8fc0883a9/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
DELETE /v1/notes/2c0cd0d4-4a4b-4967-89b6-5b6cc4bb5aef
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
204 No Content
content-type: application/json
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/b9166984-3653-41b5-aa1a-aaf5ed519243/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
DELETE /v1/notes/922b89de-6057-4308-941a-f4b534c5a447
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only the note's author or a team admin can delete it."
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/6f4969b7-c6c3-441b-aab3-0bead75711d0/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
DELETE /v1/notes/010c0e67-1ac4-40ef-9b82-4f2e15a5d730
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/41de97a9-b4cc-4976-8aec-29653ba2e930/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
DELETE /v1/notes/639baa1a-3268-452a-b814-0410c0bac6e7
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### GET /v1/notes/{note_id}/comments

List comments.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/80032f4b-1c82-4102-9e93-99694d75b1a6/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/c5eaaa04-109e-4c52-8130-5085ea981e7a/comments -> 201

**Call**

```http
GET /v1/notes/c5eaaa04-109e-4c52-8130-5085ea981e7a/comments
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "id": "7ed68770-db1f-4dda-bcf1-80fd179657cb",
      "note_id": "c5eaaa04-109e-4c52-8130-5085ea981e7a",
      "author_id": "37aa9682-12be-450b-aa23-e8418d30df2c",
      "body": "Rollback step?",
      "created_at": "2026-12-26T19:35:38.412461Z",
      "updated_at": "2026-12-26T19:35:38.412461Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/0678de5a-50c5-48b1-8c73-5eb909426130/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/2f72be6c-e74a-4dd5-95a4-1b899a8809a7/comments -> 201

**Call**

```http
GET /v1/notes/2f72be6c-e74a-4dd5-95a4-1b899a8809a7/comments
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "id": "34b6681f-8ca7-4dcd-b066-bbe40db3d4df",
      "note_id": "2f72be6c-e74a-4dd5-95a4-1b899a8809a7",
      "author_id": "c4e891cf-a9b4-43ad-b4a8-c54e352d884a",
      "body": "Rollback step?",
      "created_at": "2026-12-26T19:35:38.500409Z",
      "updated_at": "2026-12-26T19:35:38.500409Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/54984bac-1f80-472f-8391-eab2e54a4446/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/98758e3b-e65e-4b74-b7d7-d92f5b78204b/comments -> 201

**Call**

```http
GET /v1/notes/98758e3b-e65e-4b74-b7d7-d92f5b78204b/comments
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/28acc0b8-282a-4959-9bcb-5707909fc90b/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/27b17571-3d2e-4df6-a8c2-5a07143c710b/comments -> 201

**Call**

```http
GET /v1/notes/27b17571-3d2e-4df6-a8c2-5a07143c710b/comments
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### POST /v1/notes/{note_id}/comments

Add a comment.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/334b4a1e-dc35-4104-81db-41e237c49685/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
POST /v1/notes/10739ad0-a509-46d5-b651-76ff7170d260/comments
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "body": "Looks good"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json

{
  "id": "35d340e7-254b-4bc5-aa37-9d1e34dbb2b3",
  "note_id": "10739ad0-a509-46d5-b651-76ff7170d260",
  "author_id": "dc1abacc-7d37-4140-9da2-7d73afe82160",
  "body": "Looks good",
  "created_at": "2026-12-26T19:35:38.730085Z",
  "updated_at": "2026-12-26T19:35:38.730085Z"
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/ac19d221-f729-4f20-9403-f3f6854055bb/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
POST /v1/notes/2c1976c5-45ba-4d8d-a0d7-4920a4fb6ddd/comments
Authorization: Bearer <Bob's token>
Content-Type: application/json

{
  "body": "Looks good"
}
```

**Return** (as expected)

```http
201 Created
content-type: application/json

{
  "id": "86467cb2-3b16-4261-be14-6ac17841a4ea",
  "note_id": "2c1976c5-45ba-4d8d-a0d7-4920a4fb6ddd",
  "author_id": "dc02a725-a168-480b-b61a-d81a5d68cf7e",
  "body": "Looks good",
  "created_at": "2026-12-26T19:35:38.796378Z",
  "updated_at": "2026-12-26T19:35:38.796378Z"
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/abe6f798-d087-402a-b3dc-6aafb7dcab8d/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
POST /v1/notes/ed79dffb-5423-4783-973e-2bd55f465049/comments
Authorization: Bearer <Carol's token>
Content-Type: application/json

{
  "body": "Looks good"
}
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/b4bcf33b-dc96-4ec9-8524-2136b4e786ec/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201

**Call**

```http
POST /v1/notes/ba3ac37f-d7bc-4c42-8ba1-35a10a2f0070/comments
Content-Type: application/json

{
  "body": "Looks good"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### PATCH /v1/notes/{note_id}/comments/{comment_id}

Edit Bob's comment.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c85eb01c-1652-43a3-a31c-23618ab4146b/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/83d3bfc2-d08f-43f0-9e4b-e0f3a5cf5a7f/comments -> 201

**Call**

```http
PATCH /v1/notes/83d3bfc2-d08f-43f0-9e4b-e0f3a5cf5a7f/comments/6ab96499-8eaa-4012-a25b-86dfe20277bc
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "body": "Edited"
}
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only the comment's author can edit it."
}
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/4fca109b-4a6c-4a7d-b18c-a5be14ab818d/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/cde8902f-932d-4d23-9da8-8b3176e528e2/comments -> 201

**Call**

```http
PATCH /v1/notes/cde8902f-932d-4d23-9da8-8b3176e528e2/comments/0d14483a-d418-4006-8c7a-232dd97ac0db
Authorization: Bearer <Bob's token>
Content-Type: application/json

{
  "body": "Edited"
}
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "id": "0d14483a-d418-4006-8c7a-232dd97ac0db",
  "note_id": "cde8902f-932d-4d23-9da8-8b3176e528e2",
  "author_id": "4a5313cd-4d66-4b63-acd3-b4c5a344f3ce",
  "body": "Edited",
  "created_at": "2026-12-26T19:35:39.047529Z",
  "updated_at": "2026-12-26T19:35:39.065373Z"
}
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/4c3a2031-9a4e-4566-984d-cbb7426c1f00/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/47b3cb52-d714-49d9-b182-75c43c5ade50/comments -> 201

**Call**

```http
PATCH /v1/notes/47b3cb52-d714-49d9-b182-75c43c5ade50/comments/27aff7a5-eebb-4054-8158-4930d28e45fa
Authorization: Bearer <Carol's token>
Content-Type: application/json

{
  "body": "Edited"
}
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/f1970a41-7a35-41e7-bed4-9474fb9f8d6d/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/631cbd43-90be-44f1-978a-b2c73b3c4d51/comments -> 201

**Call**

```http
PATCH /v1/notes/631cbd43-90be-44f1-978a-b2c73b3c4d51/comments/bf9645e6-d109-4449-979c-c2bedf9ac492
Content-Type: application/json

{
  "body": "Edited"
}
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

### DELETE /v1/notes/{note_id}/comments/{comment_id}

Delete Bob's comment.

#### Alice (team admin, and author of the note)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/8256f067-df22-45be-8465-e31affa070de/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/8d280afa-521e-4883-9628-4cd203a0b667/comments -> 201

**Call**

```http
DELETE /v1/notes/8d280afa-521e-4883-9628-4cd203a0b667/comments/64f61188-9ee6-45c3-82c9-b421ce759fc8
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
204 No Content
content-type: application/json
```

#### Bob (team member, and author of the comment)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/8a7cfb44-a321-43d9-afe6-9d1475791871/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/05c59789-74bd-4c6d-8edc-d8a8efc3993d/comments -> 201

**Call**

```http
DELETE /v1/notes/05c59789-74bd-4c6d-8edc-d8a8efc3993d/comments/0983b1b4-8e11-4743-8d91-fb4331405b41
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
204 No Content
content-type: application/json
```

#### Carol (signed in, but not in the team)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/25d0b668-10b8-4fe5-9860-28eed6d4b5c5/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/8a3092ac-d1ac-421c-8ad7-c0df0d949d08/comments -> 201

**Call**

```http
DELETE /v1/notes/8a3092ac-d1ac-421c-8ad7-c0df0d949d08/comments/f05387b0-e6e8-441a-b092-5465adf4526a
Authorization: Bearer <Carol's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

#### No token (not signed in)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/f3387f4b-ed97-4fba-a41d-d12d03c0ae8f/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob comments on it: POST /v1/notes/3b0a1457-fec3-43d9-b43b-f5372cfe0a2e/comments -> 201

**Call**

```http
DELETE /v1/notes/3b0a1457-fec3-43d9-b43b-f5372cfe0a2e/comments/4b3031a3-7636-4f41-9442-8931786b25c6
```

**Return** (as expected)

```http
401 Unauthorized
content-type: application/problem+json
www-authenticate: Bearer

{
  "title": "Unauthorized",
  "status": 401,
  "detail": "A bearer token is required."
}
```

## Scenarios

### The author reads their private note (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/86cf1495-f8a2-4cca-a28b-e2822fd6e33e/members -> 201
3. Alice writes a private note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes/40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "1"

{
  "id": "40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a",
  "title": "Deploy runbook",
  "tags": [],
  "team_id": null,
  "author_id": "be36329a-f473-4f8c-9d26-5216f48d9211",
  "updated_by": "be36329a-f473-4f8c-9d26-5216f48d9211",
  "version": 1,
  "created_at": "2026-12-26T19:35:39.603783Z",
  "updated_at": "2026-12-26T19:35:39.603783Z",
  "body": "Tell the team."
}
```

### A teammate cannot see a private note (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/86cf1495-f8a2-4cca-a28b-e2822fd6e33e/members -> 201
3. Alice writes a private note: POST /v1/notes -> 201

**Call**

```http
GET /v1/notes/40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

### The author shares it with the team (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/86cf1495-f8a2-4cca-a28b-e2822fd6e33e/members -> 201
3. Alice writes a private note: POST /v1/notes -> 201

**Call**

```http
PATCH /v1/notes/40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a
Authorization: Bearer <Alice's token>
If-Match: "1"
Content-Type: application/json

{
  "team_id": "86cf1495-f8a2-4cca-a28b-e2822fd6e33e"
}
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "2"

{
  "id": "40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a",
  "title": "Deploy runbook",
  "tags": [],
  "team_id": "86cf1495-f8a2-4cca-a28b-e2822fd6e33e",
  "author_id": "be36329a-f473-4f8c-9d26-5216f48d9211",
  "updated_by": "be36329a-f473-4f8c-9d26-5216f48d9211",
  "version": 2,
  "created_at": "2026-12-26T19:35:39.603783Z",
  "updated_at": "2026-12-26T19:35:39.649386Z",
  "body": "Tell the team."
}
```

### The teammate can now read it (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/86cf1495-f8a2-4cca-a28b-e2822fd6e33e/members -> 201
3. Alice writes a private note: POST /v1/notes -> 201
4. Alice shares it: PATCH /v1/notes/40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a -> 200

**Call**

```http
GET /v1/notes/40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "2"

{
  "id": "40fb6f5c-d8cf-4c59-b8c6-734f9d5eac9a",
  "title": "Deploy runbook",
  "tags": [],
  "team_id": "86cf1495-f8a2-4cca-a28b-e2822fd6e33e",
  "author_id": "be36329a-f473-4f8c-9d26-5216f48d9211",
  "updated_by": "be36329a-f473-4f8c-9d26-5216f48d9211",
  "version": 2,
  "created_at": "2026-12-26T19:35:39.603783Z",
  "updated_at": "2026-12-26T19:35:39.649386Z",
  "body": "Tell the team."
}
```

### An edit based on an old version is refused (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc
Authorization: Bearer <Alice's token>
If-Match: "1"
Content-Type: application/json

{
  "title": "Alice's title"
}
```

**Return** (as expected)

```http
412 Precondition Failed
content-type: application/problem+json

{
  "title": "Precondition Failed",
  "status": 412,
  "detail": "The note has changed. Reload it and try again."
}
```

### The earlier edit is safe (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
GET /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json
etag: "2"

{
  "id": "7ddab7be-b41a-4dce-88dd-d887292dc7dc",
  "title": "Bob's title",
  "tags": [
    "ops"
  ],
  "team_id": "bb23eb58-891d-4f4d-bd47-22532423da04",
  "author_id": "a17d7f70-22db-47e6-b317-5bf22602c910",
  "updated_by": "adc1a663-cbaf-45c1-b7dd-2af1eca8c178",
  "version": 2,
  "created_at": "2026-12-26T19:35:39.706290Z",
  "updated_at": "2026-12-26T19:35:39.727801Z",
  "body": "Tell the team."
}
```

### An edit must say which version it is based on (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc
Authorization: Bearer <Alice's token>
Content-Type: application/json

{
  "title": "No version"
}
```

**Return** (as expected)

```http
428 Precondition Required
content-type: application/problem+json

{
  "title": "Precondition Required",
  "status": 428,
  "detail": "Send the note's ETag in an If-Match header."
}
```

### A blank title is invalid (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc
Authorization: Bearer <Alice's token>
If-Match: "2"
Content-Type: application/json

{
  "title": "  "
}
```

**Return** (as expected)

```http
422 Unprocessable Content
content-type: application/problem+json

{
  "title": "Unprocessable Content",
  "status": 422,
  "detail": "The request is not valid.",
  "errors": [
    {
      "field": "body.title",
      "message": "String should have at least 1 character"
    }
  ]
}
```

### A teammate cannot make someone's note private (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc
Authorization: Bearer <Bob's token>
If-Match: "2"
Content-Type: application/json

{
  "team_id": null
}
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only the note's author can change who it is shared with."
}
```

### Search finds words in notes (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
GET /v1/notes?q=bob
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "id": "7ddab7be-b41a-4dce-88dd-d887292dc7dc",
      "title": "Bob's title",
      "tags": [
        "ops"
      ],
      "team_id": "bb23eb58-891d-4f4d-bd47-22532423da04",
      "author_id": "a17d7f70-22db-47e6-b317-5bf22602c910",
      "updated_by": "adc1a663-cbaf-45c1-b7dd-2af1eca8c178",
      "version": 2,
      "created_at": "2026-12-26T19:35:39.706290Z",
      "updated_at": "2026-12-26T19:35:39.727801Z"
    }
  ],
  "total": 1,
  "limit": 20,
  "offset": 0,
  "next_offset": null
}
```

### A page says where the next one starts (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Bob edits version 1, making version 2: PATCH /v1/notes/7ddab7be-b41a-4dce-88dd-d887292dc7dc -> 200

**Call**

```http
GET /v1/teams/bb23eb58-891d-4f4d-bd47-22532423da04/members?limit=1
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
200 OK
content-type: application/json

{
  "items": [
    {
      "user_id": "a17d7f70-22db-47e6-b317-5bf22602c910",
      "email": "alice-8c5ab21e@example.com",
      "name": "Alice-8C5Ab21E",
      "role": "admin"
    }
  ],
  "total": 2,
  "limit": 1,
  "offset": 0,
  "next_offset": 1
}
```

### Even an admin cannot make someone's note private (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c9751125-7caf-47a8-b5ea-84aaae05b826/members -> 201
3. Bob writes a team note: POST /v1/notes -> 201

**Call**

```http
PATCH /v1/notes/f779905e-8958-46ce-bd73-5dc6462802d0
Authorization: Bearer <Alice's token>
If-Match: "1"
Content-Type: application/json

{
  "team_id": null
}
```

**Return** (as expected)

```http
403 Forbidden
content-type: application/problem+json

{
  "title": "Forbidden",
  "status": 403,
  "detail": "Only the note's author can change who it is shared with."
}
```

### An admin can delete a member's note (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c9751125-7caf-47a8-b5ea-84aaae05b826/members -> 201
3. Bob writes a team note: POST /v1/notes -> 201

**Call**

```http
DELETE /v1/notes/f779905e-8958-46ce-bd73-5dc6462802d0
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
204 No Content
content-type: application/json
```

### It is then gone for its author too (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/c9751125-7caf-47a8-b5ea-84aaae05b826/members -> 201
3. Bob writes a team note: POST /v1/notes -> 201
4. Alice deletes it: DELETE /v1/notes/f779905e-8958-46ce-bd73-5dc6462802d0 -> 204

**Call**

```http
GET /v1/notes/f779905e-8958-46ce-bd73-5dc6462802d0
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

### The last admin cannot leave (Alice)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/19bd0547-23ac-4716-be93-d195f273069d/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Alice looks up her user ID: GET /v1/me -> 200

**Call**

```http
DELETE /v1/teams/19bd0547-23ac-4716-be93-d195f273069d/members/8ae81acc-ac5e-472d-9a5c-556aee647049
Authorization: Bearer <Alice's token>
```

**Return** (as expected)

```http
409 Conflict
content-type: application/problem+json

{
  "title": "Conflict",
  "status": 409,
  "detail": "A team must keep at least one admin."
}
```

### A removed member loses access at once (Bob)

**Setup**

1. Alice creates a team: POST /v1/teams -> 201
2. Alice adds Bob: POST /v1/teams/19bd0547-23ac-4716-be93-d195f273069d/members -> 201
3. Alice writes a team note: POST /v1/notes -> 201
4. Alice looks up her user ID: GET /v1/me -> 200
5. Alice removes Bob from the team: DELETE /v1/teams/19bd0547-23ac-4716-be93-d195f273069d/members/62b48083-fc89-4123-8974-017d4d336f36 -> 204

**Call**

```http
GET /v1/notes/d753f67c-eb90-4f2f-a9fa-7873d4b64777
Authorization: Bearer <Bob's token>
```

**Return** (as expected)

```http
404 Not Found
content-type: application/problem+json

{
  "title": "Not Found",
  "status": 404,
  "detail": "Note not found."
}
```

