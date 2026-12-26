"""Users, teams, memberships, notes and comments."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE users (
            id      uuid PRIMARY KEY,
            email   text NOT NULL UNIQUE CHECK (email = lower(email)),
            name    text,
            subject text UNIQUE
        )
    """)
    op.execute("""
        CREATE TABLE teams (
            id   uuid PRIMARY KEY,
            name text NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE memberships (
            team_id uuid NOT NULL REFERENCES teams,
            user_id uuid NOT NULL REFERENCES users,
            role    text NOT NULL CHECK (role IN ('member', 'admin')),
            PRIMARY KEY (team_id, user_id)
        )
    """)
    op.execute("CREATE INDEX memberships_user ON memberships (user_id)")
    op.execute("""
        CREATE TABLE notes (
            id         uuid PRIMARY KEY,
            author_id  uuid NOT NULL REFERENCES users,
            updated_by uuid NOT NULL REFERENCES users,
            team_id    uuid REFERENCES teams,
            title      text NOT NULL,
            body       text NOT NULL,
            tags       text[] NOT NULL,
            version    integer NOT NULL CHECK (version > 0),
            created_at timestamptz NOT NULL,
            updated_at timestamptz NOT NULL,
            deleted_at timestamptz,
            search     tsvector NOT NULL GENERATED ALWAYS AS
                           (to_tsvector('english', title || ' ' || body)) STORED
        )
    """)
    op.execute("""
        CREATE INDEX notes_by_team ON notes (team_id, updated_at DESC, id DESC)
        WHERE deleted_at IS NULL
    """)
    op.execute("""
        CREATE INDEX notes_private ON notes (author_id, updated_at DESC, id DESC)
        WHERE deleted_at IS NULL AND team_id IS NULL
    """)
    op.execute("CREATE INDEX notes_search ON notes USING gin (search)")
    op.execute("CREATE INDEX notes_tags ON notes USING gin (tags)")
    op.execute("""
        CREATE TABLE comments (
            id         uuid PRIMARY KEY,
            note_id    uuid NOT NULL REFERENCES notes,
            author_id  uuid NOT NULL REFERENCES users,
            body       text NOT NULL,
            created_at timestamptz NOT NULL,
            updated_at timestamptz NOT NULL,
            deleted_at timestamptz
        )
    """)
    op.execute("""
        CREATE INDEX comments_by_note ON comments (note_id, created_at, id)
        WHERE deleted_at IS NULL
    """)


def downgrade() -> None:
    op.execute("DROP TABLE comments, notes, memberships, teams, users")
