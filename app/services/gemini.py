import httpx

from app.core.config import settings

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiError(Exception):
    pass


def embed_text(text: str) -> list[float]:
    url = f"{BASE_URL}/{settings.embedding_model}:embedContent"
    response = httpx.post(
        url,
        params={"key": settings.gemini_api_key},
        json={"content": {"parts": [{"text": text}]}},
        timeout=30,
    )
    if response.status_code != 200:
        raise GeminiError(f"embedding request failed: {response.status_code} {response.text}")
    return response.json()["embedding"]["values"]


def generate_answer(question: str, context_chunks: list[str]) -> str:
    context = "\n\n".join(f"[{i + 1}] {chunk}" for i, chunk in enumerate(context_chunks))
    prompt = (
        "Answer the question using only the context below. "
        "If the answer is not in the context, say you don't have that information. "
        "Cite chunk numbers like [1] when relevant.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )
    url = f"{BASE_URL}/{settings.generation_model}:generateContent"
    response = httpx.post(
        url,
        params={"key": settings.gemini_api_key},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    if response.status_code != 200:
        raise GeminiError(f"generation request failed: {response.status_code} {response.text}")
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]
