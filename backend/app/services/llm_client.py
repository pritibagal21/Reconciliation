"""Local LLM client, talking to Ollama (Llama 3 / Mistral) over its REST API.

Everything runs locally: no OpenAI API, no cloud dependency. If Ollama isn't
reachable (e.g. not started yet, or model not pulled), we fall back to a
deterministic, template-based summary built directly from the report data so
the rest of the AI layer (storage, embeddings, chat retrieval) keeps working
end to end. The fallback is clearly labeled in `generation_meta.source` so
it's never confused with a real model response.
"""
import httpx

from app.config import settings


class LLMUnavailableError(Exception):
    pass


def generate(prompt: str, system: str = "") -> str:
    """Send a prompt to the local Ollama server and return the completion
    text. Raises LLMUnavailableError if Ollama cannot be reached."""
    url = f"{settings.OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    try:
        with httpx.Client(timeout=settings.OLLAMA_TIMEOUT_SECONDS) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return (data.get("response") or "").strip()
    except Exception as exc:  # noqa: BLE001 - network/model errors all map the same way
        raise LLMUnavailableError(str(exc)) from exc


def is_available() -> bool:
    try:
        with httpx.Client(timeout=3.0) as client:
            response = client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            return response.status_code == 200
    except Exception:  # noqa: BLE001
        return False
