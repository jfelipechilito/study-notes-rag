# CLAUDE.md

Guidance for Claude Code (claude.ai/code) in this repo.

## Commands

```bash
# setup
cp .env.example .env   # set GEMINI_API_KEY (and JWT_SECRET for docker)
python -m venv .venv
.venv\Scripts\activate  # Windows; source .venv/bin/activate on Unix
pip install -r requirements-dev.txt
alembic upgrade head

# run dev server
uvicorn app.main:app --reload   # http://localhost:8000, docs at /docs

# lint
ruff check app tests alembic

# tests
pytest -v
pytest tests/test_rag_pipeline.py -v                          # single file
pytest tests/test_rag_pipeline.py::test_ingest_note_persists_one_chunk_per_piece -v

# migrations
alembic revision --autogenerate -m "message"
alembic upgrade head
alembic downgrade -1

# docker (API + Postgres)
docker compose up --build
```

CI (`.github/workflows/ci.yml`) runs lint, tests on Python 3.12 and 3.13, `alembic upgrade head` against an empty SQLite file, and a separate job that builds the image and smoke-tests `/health` inside the container.

## Architecture

RAG pipeline over user-owned notes. No vector DB, similarity search happens in-process.

- **`app/api/`** — FastAPI routers (`auth.py`, `notes.py`, `query.py`). Auth = JWT via `OAuth2PasswordBearer`. `app/api/deps.py:get_current_user` decodes token, loads `User`, used as `Depends` in protected routes.
- **`app/core/config.py`** — single `Settings` (pydantic-settings) object loaded from `.env`, imported as `settings` everywhere. A `model_validator` refuses to start outside `ENVIRONMENT=local` with the default JWT secret or without an API key.
- **`app/core/database.py`** — SQLAlchemy `engine`/`SessionLocal`/`Base`. `get_db` = FastAPI dependency yielding one session per request. SQLite local, Postgres in docker-compose/production (`connect_args` branches on URL scheme).
- **`app/models/models.py`** — `User`, `Note`, `Chunk` (cascade delete). `Chunk.embedding` stores the vector as a JSON-encoded string, not a native vector column.
- **`app/services/text_extraction.py`** — extracts raw text from `.txt`/`.md`/`.pdf` uploads, splits into overlapping chunks (`chunk_text`).
- **`app/services/gemini.py`** — thin `httpx` wrapper on the Gemini REST API. All calls go through `_post`, which wraps transport failures and non-200 responses in `GeminiError`. No SDK, no retries.
- **`app/services/rag.py`** — core pipeline:
  - `ingest_note`: extract, chunk, embed the whole batch via `embed_texts`, persist `Note` + `Chunk` rows. Raises `EmptyNoteError` when nothing extractable came out of the file.
  - `answer_question`: bail out before embedding if the user has no chunks, otherwise embed question, cosine-rank the *requesting user's* chunks in Python (`_cosine_similarity`), take `top_k`, send to `generate_answer`, return answer + `{note_id, chunk_id}` source refs.

## Things that are the way they are on purpose

- `upload_note` in `app/api/notes.py` is **sync**, not `async`. It calls into blocking `httpx` requests, so FastAPI must run it in its threadpool. Making it `async def` again would stall the event loop for every concurrent request. Same reasoning applies to any future endpoint that reaches `app/services/gemini.py`.
- `GeminiError` is mapped to 502 by a handler in `app/main.py`. The upstream response body goes to the log only, never into the client response, and there is a test asserting that.
- The schema comes from Alembic, not `Base.metadata.create_all`. `alembic/env.py` reads the URL from `app.core.config` rather than `alembic.ini` so a `%` in a password is not parsed as configparser interpolation. `tests/conftest.py` still uses `create_all` against in-memory SQLite, which is the normal test setup.
- Similarity search scans all of a user's chunks in Python on every query. Fine at personal-notes scale, documented as a known limitation beyond that.

## Testing conventions

- `tests/conftest.py` builds one in-memory SQLite engine per test (`StaticPool` so every session shares the connection) and exposes both a `client` fixture and a `db` fixture over it, so API tests and service tests see the same database.
- The `fake_gemini` fixture patches `embed_text`, `embed_texts` and `generate_answer` **at the names `app/services/rag.py` imported them under**, not on the `gemini` module, and counts calls so tests can assert that no wasted upstream call happened. Its fake embeddings are three orthogonal vectors keyed on topic words, which makes cosine ranking exact instead of approximate.
- Tests never call the real Gemini API.

## Gotcha with Gemini model names

`settings.embedding_model` / `settings.generation_model` went stale once already (404) because Google renames and retires model IDs often. If Gemini calls start 404ing, check `GET https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY` for currently valid names before assuming the code is broken.
