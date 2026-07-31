from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.models import Note, User
from app.services.rag import EmptyNoteError, ingest_note

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str


def _validate_upload(filename: str | None, raw_bytes: bytes) -> None:
    if not filename or not filename.lower().endswith(settings.allowed_upload_extensions):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Supported file types: {', '.join(settings.allowed_upload_extensions)}",
        )
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_bytes} byte limit",
        )


# Sync def on purpose: ingest_note performs blocking HTTP calls to Gemini, so FastAPI
# must run this in its threadpool rather than on the event loop.
@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def upload_note(
    file: UploadFile = File(...),
    title: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    raw_bytes = file.file.read()
    _validate_upload(file.filename, raw_bytes)

    try:
        return ingest_note(db, current_user.id, title, file.filename, raw_bytes)
    except EmptyNoteError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No text could be extracted from this file",
        ) from None


@router.get("", response_model=list[NoteResponse])
def list_notes(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Note)
        .filter(Note.owner_id == current_user.id)
        .order_by(Note.id)
        .limit(limit)
        .offset(offset)
        .all()
    )


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(
    note_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Filtering by owner means another user's note is indistinguishable from a missing one.
    note = db.query(Note).filter(Note.id == note_id, Note.owner_id == current_user.id).first()
    if note is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")

    db.delete(note)
    db.commit()
