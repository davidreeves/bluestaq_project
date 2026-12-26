from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.api.dependencies import AppServices, CurrentUser, ExpectedVersion, PageParams
from app.api.schemas import (
    NoteIn,
    NoteOut,
    NotePatch,
    NoteSummaryOut,
    PageOut,
    SearchText,
    Tag,
    note_out,
    note_page,
)
from app.domain.models import Note, NoteFilter, Visibility

router = APIRouter(prefix="/notes", tags=["notes"])


def _with_etag(note: Note, response: Response) -> NoteOut:
    response.headers["ETag"] = f'"{note.version}"'
    return note_out(note)


@router.post("", status_code=201)
def create_note(
    body: NoteIn, response: Response, user: CurrentUser, services: AppServices
) -> NoteOut:
    return _with_etag(services.notes.create(user.id, body.to_draft()), response)


@router.get("")
def list_notes(
    paging: PageParams,
    user: CurrentUser,
    services: AppServices,
    team_id: UUID | None = None,
    visibility: Visibility | None = None,
    tag: Tag | None = None,
    q: Annotated[SearchText | None, Query(description="Words in the title or body")] = None,
) -> PageOut[NoteSummaryOut]:
    """Your private notes and your teams' notes, most recently updated first."""
    criteria = NoteFilter(
        limit=paging.limit,
        offset=paging.offset,
        team_id=team_id,
        visibility=visibility,
        tag=tag,
        text=q,
    )
    return note_page(services.notes.search(user.id, criteria), paging.limit, paging.offset)


@router.get("/{note_id}")
def read_note(
    note_id: UUID, response: Response, user: CurrentUser, services: AppServices
) -> NoteOut:
    return _with_etag(services.notes.get(user.id, note_id), response)


@router.patch(
    "/{note_id}",
    responses={
        412: {"description": "The note changed since you read it"},
        428: {"description": "If-Match is missing"},
    },
)
def edit_note(
    note_id: UUID,
    body: NotePatch,
    expected_version: ExpectedVersion,
    response: Response,
    user: CurrentUser,
    services: AppServices,
) -> NoteOut:
    note = services.notes.update(user.id, note_id, expected_version, body.to_changes())
    return _with_etag(note, response)


@router.delete("/{note_id}", status_code=204)
def delete_note(note_id: UUID, user: CurrentUser, services: AppServices) -> None:
    services.notes.delete(user.id, note_id)
