from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import User
from app.services.rag import answer_question

router = APIRouter(prefix="/query", tags=["query"])


class QueryRequest(BaseModel):
    question: str


class SourceRef(BaseModel):
    note_id: int
    chunk_id: int


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceRef]


@router.post("", response_model=QueryResponse)
def ask_question(
    payload: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = answer_question(db, current_user.id, payload.question)
    return result
