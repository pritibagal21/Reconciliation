import os


class Settings:
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://recon_user:recon_pass@db:5432/recon_db",
    )
    STORAGE_DIR: str = os.getenv("STORAGE_DIR", "/app/storage")
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "50"))

    # --- Semantic AI layer (local-only: Ollama + Sentence Transformers + pgvector) ---
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
    OLLAMA_TIMEOUT_SECONDS: float = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "60"))

    EMBEDDING_MODEL_NAME: str = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "384"))  # matches all-MiniLM-L6-v2

    # Number of semantically similar summaries to retrieve for the chatbot
    CHAT_TOP_K: int = int(os.getenv("CHAT_TOP_K", "6"))

    # If true, AI summary generation runs automatically (as a background task)
    # right after a comparison completes. If Ollama/embeddings are unreachable,
    # the pipeline logs and falls back rather than failing the upload.
    AI_PIPELINE_ENABLED: bool = os.getenv("AI_PIPELINE_ENABLED", "true").lower() == "true"


settings = Settings()

os.makedirs(settings.STORAGE_DIR, exist_ok=True)
