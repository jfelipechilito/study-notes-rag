import logging

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api import auth, notes, query
from app.core.database import get_db
from app.services.gemini import GeminiError

logger = logging.getLogger(__name__)

app = FastAPI(title="Study Notes RAG API")

app.include_router(auth.router)
app.include_router(notes.router)
app.include_router(query.router)


@app.exception_handler(GeminiError)
async def handle_gemini_error(request: Request, exc: GeminiError) -> JSONResponse:
    """Upstream detail goes to the logs; clients get a clean 502 instead of a traceback."""
    logger.error("Gemini call failed: %s", exc)
    return JSONResponse(
        status_code=502,
        content={"detail": "The AI service is temporarily unavailable. Please retry."},
    )


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.error("Health check failed: %s", exc)
        return JSONResponse(status_code=503, content={"status": "database unavailable"})
    return {"status": "ok"}
