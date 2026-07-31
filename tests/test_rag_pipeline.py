import json

import pytest

from app.core.config import settings
from app.core.security import hash_password
from app.models.models import Chunk, User
from app.services.rag import EmptyNoteError, answer_question, ingest_note


@pytest.fixture()
def user(db):
    user = User(email="owner@example.com", hashed_password=hash_password("irrelevant"))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_ingest_note_persists_one_chunk_per_piece(db, user, fake_gemini):
    text = "x" * (settings.chunk_size * 2)

    note = ingest_note(db, user.id, "Long note", "notes.txt", text.encode())

    chunks = db.query(Chunk).filter(Chunk.note_id == note.id).all()
    assert len(chunks) > 1
    assert all(json.loads(chunk.embedding) for chunk in chunks)
    # One batched call regardless of chunk count, not one call per chunk.
    assert fake_gemini["embed_texts"] == 1


def test_ingest_note_rejects_a_file_with_no_text(db, user, fake_gemini):
    with pytest.raises(EmptyNoteError):
        ingest_note(db, user.id, "Empty", "notes.txt", b"   \n  ")

    assert fake_gemini["embed_texts"] == 0


def test_answer_question_without_notes_does_not_call_gemini(db, user, fake_gemini):
    result = answer_question(db, user.id, "anything about mitosis?")

    assert result["sources"] == []
    assert fake_gemini["embed_text"] == 0
    assert fake_gemini["generate_answer"] == 0


def test_answer_question_ranks_the_matching_note_first(db, user, fake_gemini):
    mitosis = ingest_note(db, user.id, "Cells", "cells.txt", b"Mitosis splits one cell into two.")
    ingest_note(db, user.id, "Plants", "plants.txt", b"Photosynthesis turns light into sugar.")

    result = answer_question(db, user.id, "Explain mitosis")

    assert result["sources"][0]["note_id"] == mitosis.id
    assert fake_gemini["generate_answer"] == 1


def test_answer_question_caps_context_at_top_k(db, user, fake_gemini, monkeypatch):
    monkeypatch.setattr(settings, "top_k", 2)
    for index in range(4):
        ingest_note(db, user.id, f"Note {index}", f"note{index}.txt", b"Mitosis notes here.")

    result = answer_question(db, user.id, "Explain mitosis")

    assert len(result["sources"]) == 2
