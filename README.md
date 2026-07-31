# Study Notes RAG API

Backend API that lets you upload study notes (text, Markdown, or PDF) and ask questions about them. It answers using retrieval-augmented generation: your question is matched against your own uploaded notes, and only the relevant passages are sent to the language model to produce a grounded answer.

## Why this project

Built as a portfolio project to demonstrate backend engineering skills beyond CRUD boilerplate: authentication, persistence, automated testing, containerization, continuous integration, and integration with an external AI API with proper error handling.

## Tech stack

- FastAPI (Python)
- SQLAlchemy, SQLite for local development, PostgreSQL for deployment
- JWT authentication
- Google Gemini API for embeddings and generation
- pytest for automated tests
- Docker and docker-compose
- GitHub Actions for CI (lint and test on every push)

## How it works

1. You register and log in, receiving a JWT token.
2. You upload a note (`.txt`, `.md`, or `.pdf`). The text is split into chunks and each chunk is embedded using Gemini's embedding model, then stored.
3. You ask a question. The question is embedded, compared against your stored chunks using cosine similarity, and the most relevant chunks are sent to the Gemini generation model as context.
4. The API returns an answer along with references to the source chunks used.

## Running locally

Requirements: Python 3.12+, a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
cp .env.example .env
# edit .env and set GEMINI_API_KEY

python -m venv .venv
source .venv/bin/activate  # on Windows: .venv\Scripts\activate

pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

API available at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

## Running with Docker

```bash
cp .env.example .env
# edit .env and set GEMINI_API_KEY and JWT_SECRET

docker compose up --build
```

This starts the API plus a PostgreSQL database.

## Running tests

```bash
pytest -v
ruff check app tests
```

Tests use an in-memory SQLite database and do not call the real Gemini API.

## API overview

| Method | Path            | Description                          | Auth required |
|--------|-----------------|---------------------------------------|----------------|
| POST   | `/auth/register`| Create a user, returns a JWT          | No             |
| POST   | `/auth/login`   | Log in, returns a JWT                 | No             |
| POST   | `/notes`        | Upload a note (multipart file + title)| Yes            |
| GET    | `/notes`        | List your uploaded notes              | Yes            |
| POST   | `/query`        | Ask a question about your notes       | Yes            |
| GET    | `/health`       | Health check                          | No             |

## Known limitations

- Similarity search runs in Python over all stored chunks (fine for personal-scale note collections; a vector database like pgvector or a dedicated vector store would be the next step at larger scale).
- No rate limiting on the Gemini API calls yet.
