from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import AppServices, CurrentUser, PageParams
from app.api.schemas import CommentIn, CommentOut, PageOut, comment_out, comment_page

router = APIRouter(prefix="/notes/{note_id}/comments", tags=["comments"])


@router.get("")
def list_comments(
    note_id: UUID, paging: PageParams, user: CurrentUser, services: AppServices
) -> PageOut[CommentOut]:
    """Oldest first."""
    page = services.comments.list(user.id, note_id, limit=paging.limit, offset=paging.offset)
    return comment_page(page, paging.limit, paging.offset)


@router.post("", status_code=201)
def add_comment(
    note_id: UUID, body: CommentIn, user: CurrentUser, services: AppServices
) -> CommentOut:
    return comment_out(services.comments.add(user.id, note_id, body.body))


@router.patch("/{comment_id}")
def edit_comment(
    note_id: UUID, comment_id: UUID, body: CommentIn, user: CurrentUser, services: AppServices
) -> CommentOut:
    return comment_out(services.comments.edit(user.id, note_id, comment_id, body.body))


@router.delete("/{comment_id}", status_code=204)
def delete_comment(
    note_id: UUID, comment_id: UUID, user: CurrentUser, services: AppServices
) -> None:
    services.comments.delete(user.id, note_id, comment_id)
