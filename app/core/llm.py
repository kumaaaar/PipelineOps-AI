"""The ONLY place that talks to Ollama.

Why one file? (1) The host from .env is really used (the `ollama` module-level
functions ignore it). (2) Tests replace these two functions with fakes, so the
whole app can be tested without Ollama running.
"""

from typing import Any

from app.core.config import CHAT_MODEL, EMBED_MODEL, OLLAMA_HOST

_client = None


def _get_client():
    global _client
    if _client is None:
        import ollama  # imported lazily so unit tests do not need it

        _client = ollama.Client(host=OLLAMA_HOST)
    return _client


def chat(messages: list[dict[str, str]], temperature: float = 0.1) -> str:
    """Send a chat request and return only the text of the answer."""
    response = _get_client().chat(
        model=CHAT_MODEL,
        messages=messages,
        options={"temperature": temperature},
    )
    message = response["message"] if isinstance(response, dict) else response.message
    return message["content"] if isinstance(message, dict) else message.content


def embed(texts: list[str]) -> list[list[float]]:
    """Turn texts into vectors (lists of numbers) using the local embedding model."""
    if not texts:
        return []
    response = _get_client().embed(model=EMBED_MODEL, input=texts)
    vectors = (
        response.get("embeddings", [])
        if isinstance(response, dict)
        else getattr(response, "embeddings", [])
    )
    if len(vectors) != len(texts):
        raise RuntimeError(f"Ollama returned {len(vectors)} vectors for {len(texts)} texts.")
    return [list(v) for v in vectors]


def list_models() -> list[str]:
    response = _get_client().list()
    models: Any = (
        response.get("models", []) if isinstance(response, dict) else getattr(response, "models", [])
    )
    names = []
    for item in models:
        if isinstance(item, dict):
            names.append(item.get("model") or item.get("name", ""))
        else:
            names.append(getattr(item, "model", None) or getattr(item, "name", ""))
    return names
