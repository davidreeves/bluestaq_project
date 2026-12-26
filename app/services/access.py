from uuid import UUID

from app.domain import policies
from app.domain.errors import NotFound
from app.domain.models import Note, Role
from app.domain.ports import NoteRepository, TeamRepository


class NoteAccess:
    """The single gate through which every note, and its comments, is reached."""

    def __init__(self, notes: NoteRepository, teams: TeamRepository) -> None:
        self._notes = notes
        self._teams = teams

    def readable_note(self, user_id: UUID, note_id: UUID) -> tuple[Note, Role | None]:
        """Return the note and the user's role in its team, or raise NotFound."""
        note = self._notes.get(note_id)
        if note is not None:
            role = self._teams.role_of(note.team_id, user_id) if note.team_id else None
            if policies.can_read_note(note, user_id, role):
                return note, role
        raise NotFound("Note not found.")
