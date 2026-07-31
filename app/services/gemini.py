import httpx

from app.core.config import settings

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiError(Exception):
    """Upstream Gemini call failed. Carries detail for logs, never for API responses."""


def _post(path: str, payload: dict, timeout: int) -> dict:
    try:
        response = httpx.post(
            f"{BASE_URL}/{path}",
            params={"key": settings.gemini_api_key},
            json=payload,
            timeout=timeout,
        )
    except httpx.HTTPError as exc:
        raise GeminiError(f"{path} request failed: {exc}") from exc

    if response.status_code != 200:
        raise GeminiError(f"{path} returned {response.status_code}: {response.text}")
    return response.json()


def embed_text(text: str) -> list[float]:
    data = _post(
        f"{settings.embedding_model}:embedContent",
        {"content": {"parts": [{"text": text}]}},
        timeout=30,
    )
    return data["embedding"]["values"]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed many chunks per HTTP round trip instead of one call per chunk."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), settings.embed_batch_size):
        batch = texts[start : start + settings.embed_batch_size]
        data = _post(
            f"{settings.embedding_model}:batchEmbedContents",
            {
                "requests": [
                    {"model": settings.embedding_model, "content": {"parts": [{"text": text}]}}
                    for text in batch
                ]
            },
            timeout=120,
        )
        vectors.extend(item["values"] for item in data["embeddings"])
    return vectors


def generate_answer(question: str, context_chunks: list[str]) -> str:
    context = "\n\n".join(f"[{i + 1}] {chunk}" for i, chunk in enumerate(context_chunks))
    prompt = (
        "Answer the question using only the context below. "
        "If the answer is not in the context, say you don't have that information. "
        "Cite chunk numbers like [1] when relevant.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )
    data = _post(
        f"{settings.generation_model}:generateContent",
        {"contents": [{"parts": [{"text": prompt}]}]},
        timeout=60,
    )
    return data["candidates"][0]["content"]["parts"][0]["text"]
