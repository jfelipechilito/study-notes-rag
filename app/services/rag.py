import json
import math

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Chunk, Note
from app.services.gemini import embed_text, generate_answer
from app.services.text_extraction import chunk_text, extract_text


def ingest_note(db: Session, owner_id: int, title: str, filename: str, raw_bytes: bytes) -> Note:
    text = extract_text(filename, raw_bytes)
    pieces = chunk_text(text, settings.chunk_size, settings.chunk_overlap)

    note = Note(owner_id=owner_id, title=title)
    db.add(note)
    db.flush()

    for piece in pieces:
        vector = embed_text(piece)
        db.add(Chunk(note_id=note.id, content=piece, embedding=json.dumps(vector)))

    db.commit()
    db.refresh(note)
    return note


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def answer_question(db: Session, owner_id: int, question: str) -> dict:
    question_vector = embed_text(question)

    chunks = (
        db.query(Chunk)
        .join(Note)
        .filter(Note.owner_id == owner_id)
        .all()
    )

    scored = [
        (chunk, _cosine_similarity(question_vector, json.loads(chunk.embedding)))
        for chunk in chunks
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    top_chunks = [chunk for chunk, _score in scored[: settings.top_k]]

    if not top_chunks:
        return {
            "answer": "No hay apuntes cargados todavia para responder esta pregunta.",
            "sources": [],
        }

    answer = generate_answer(question, [c.content for c in top_chunks])
    sources = [{"note_id": c.note_id, "chunk_id": c.id} for c in top_chunks]
    return {"answer": answer, "sources": sources}
