from app.services.rag import _cosine_similarity
from app.services.text_extraction import chunk_text


def test_chunk_text_splits_with_overlap():
    text = "a" * 1000
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)


def test_chunk_text_empty_returns_no_chunks():
    assert chunk_text("   ", chunk_size=300, overlap=50) == []


def test_cosine_similarity_identical_vectors_is_one():
    vector = [1.0, 2.0, 3.0]
    assert abs(_cosine_similarity(vector, vector) - 1.0) < 1e-9


def test_cosine_similarity_orthogonal_vectors_is_zero():
    assert _cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0


def test_cosine_similarity_zero_vector_is_zero():
    assert _cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0
