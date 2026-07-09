"""Local text embeddings via Sentence Transformers.

The model is loaded once (lazily) and reused for every embedding call. This
keeps embedding generation fully local — no OpenAI, no external API calls.
"""
from typing import List, Optional

from app.config import settings

_model = None
_load_failed = False


def _get_model():
    """Lazily load the Sentence Transformers model. Returns None if the
    library or model weights aren't available, so callers can fall back
    gracefully instead of crashing the request."""
    global _model, _load_failed
    if _model is not None or _load_failed:
        return _model
    try:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
    except Exception:  # noqa: BLE001 - model download/import can fail offline
        _load_failed = True
        _model = None
    return _model


def embed_text(text: str) -> Optional[List[float]]:
    """Return an embedding vector for a single piece of text, or None if the
    embedding model isn't available in this environment."""
    if not text or not text.strip():
        return None
    model = _get_model()
    if model is None:
        return None
    vector = model.encode(text, normalize_embeddings=True)
    return vector.tolist()


def embed_texts(texts: List[str]) -> Optional[List[List[float]]]:
    """Batch version of embed_text."""
    if not texts:
        return []
    model = _get_model()
    if model is None:
        return None
    vectors = model.encode(texts, normalize_embeddings=True)
    return [v.tolist() for v in vectors]


def is_available() -> bool:
    return _get_model() is not None
