from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import Note, User
from app.services.rag import ingest_note

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str


@router.post("", response_model=NoteResponse, status_code=201)
async def upload_note(
    file: UploadFile,
    title: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    raw_bytes = await file.read()
    note = ingest_note(db, current_user.id, title, file.filename, raw_bytes)
    return note


@router.get("", response_model=list[NoteResponse])
def list_notes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Note).filter(Note.owner_id == current_user.id).all()
