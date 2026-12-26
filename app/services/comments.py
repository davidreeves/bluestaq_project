from dataclasses import replace
from uuid import UUID, uuid4

from app.domain import policies
from app.domain.errors import Forbidden, NotFound
from app.domain.models import Comment, Page
from app.domain.ports import Clock, CommentRepository
from app.services.access import NoteAccess


class CommentService:
    """Comments have no visibility of their own: every call goes through their note."""

    def __init__(self, comments: CommentRepository, access: NoteAccess, clock: Clock) -> None:
        self._comments = comments
        self._access = access
        self._clock = clock

    def add(self, user_id: UUID, note_id: UUID, body: str) -> Comment:
        self._access.readable_note(user_id, note_id)
        now = self._clock()
        comment = Comment(
            id=uuid4(),
            note_id=note_id,
            author_id=user_id,
            body=body,
            created_at=now,
            updated_at=now,
        )
        self._comments.add(comment)
        return comment

    def list(self, user_id: UUID, note_id: UUID, *, limit: int, offset: int) -> Page[Comment]:
        self._access.readable_note(user_id, note_id)
        return self._comments.list(note_id, limit=limit, offset=offset)

    def edit(self, user_id: UUID, note_id: UUID, comment_id: UUID, body: str) -> Comment:
        self._access.readable_note(user_id, note_id)
        comment = self._get(note_id, comment_id)
        if not policies.can_edit_comment(comment, user_id):
            raise Forbidden("Only the comment's author can edit it.")
        edited = replace(comment, body=body, updated_at=self._clock())
        self._comments.update(edited)
        return edited

    def delete(self, user_id: UUID, note_id: UUID, comment_id: UUID) -> None:
        _, role = self._access.readable_note(user_id, note_id)
        comment = self._get(note_id, comment_id)
        if not policies.can_delete_comment(comment, user_id, role):
            raise Forbidden("Only the comment's author or a team admin can delete it.")
        self._comments.delete(comment.id, self._clock())

    def _get(self, note_id: UUID, comment_id: UUID) -> Comment:
        comment = self._comments.get(note_id, comment_id)
        if comment is None:
            raise NotFound("Comment not found.")
        return comment
