"""Who may do what. `role` is the caller's role in the note's team, or None."""

from uuid import UUID

from app.domain.models import Comment, Note, Role


def can_read_note(note: Note, user_id: UUID, role: Role | None) -> bool:
    """Also governs editing a note's content, and reading and adding comments."""
    if note.team_id is None:
        return note.author_id == user_id
    return role is not None


def can_change_note_team(note: Note, user_id: UUID) -> bool:
    """Otherwise a teammate could hide a note from the rest of the team."""
    return note.author_id == user_id


def can_delete_note(note: Note, user_id: UUID, role: Role | None) -> bool:
    return note.author_id == user_id or role is Role.ADMIN


def can_edit_comment(comment: Comment, user_id: UUID) -> bool:
    return comment.author_id == user_id


def can_delete_comment(comment: Comment, user_id: UUID, role: Role | None) -> bool:
    return comment.author_id == user_id or role is Role.ADMIN
