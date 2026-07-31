import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


@pytest.fixture()
def session_factory():
    # StaticPool keeps every session on the same in-memory connection, so the API
    # under test and the test body see the same database.
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield sessionmaker(autocommit=False, autoflush=False, bind=engine)
    engine.dispose()


@pytest.fixture()
def db(session_factory):
    """Direct session for exercising the service layer without going through HTTP."""
    session = session_factory()
    yield session
    session.close()


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client: TestClient, email: str, password: str = "supersecret123") -> str:
    response = client.post("/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def token(client):
    return register(client, "student@example.com")


# Three orthogonal directions so cosine ranking in tests is exact rather than fuzzy.
TOPIC_VECTORS = {
    "mitosis": [1.0, 0.0, 0.0],
    "photosynthesis": [0.0, 1.0, 0.0],
}
OTHER_VECTOR = [0.0, 0.0, 1.0]


def fake_embed_text(text: str) -> list[float]:
    lowered = text.lower()
    for topic, vector in TOPIC_VECTORS.items():
        if topic in lowered:
            return vector
    return OTHER_VECTOR


def fake_embed_texts(texts: list[str]) -> list[list[float]]:
    return [fake_embed_text(text) for text in texts]


@pytest.fixture()
def fake_gemini(monkeypatch):
    """Replace both Gemini calls at the names rag.py imported them under."""
    calls = {"embed_text": 0, "embed_texts": 0, "generate_answer": 0}

    def embed_text(text):
        calls["embed_text"] += 1
        return fake_embed_text(text)

    def embed_texts(texts):
        calls["embed_texts"] += 1
        return fake_embed_texts(texts)

    def generate_answer(question, context_chunks):
        calls["generate_answer"] += 1
        return f"answer based on {len(context_chunks)} chunks"

    monkeypatch.setattr("app.services.rag.embed_text", embed_text)
    monkeypatch.setattr("app.services.rag.embed_texts", embed_texts)
    monkeypatch.setattr("app.services.rag.generate_answer", generate_answer)
    return calls
