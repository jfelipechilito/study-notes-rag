from fastapi import FastAPI

from app.api import auth, notes, query
from app.core.database import Base, engine
from app.models import models  # noqa: F401 ensures models are registered before create_all

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Study Notes RAG API")

app.include_router(auth.router)
app.include_router(notes.router)
app.include_router(query.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
