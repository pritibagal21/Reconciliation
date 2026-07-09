from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine, ensure_pgvector_extension
from app import models  # noqa: F401  ensures models are registered before create_all
from app.routers import upload, datasets, comparisons, ai

app = FastAPI(
    title="Historical Data Reconciliation System",
    description=(
        "Upload datasets, track historical versions, reconcile changes between "
        "versions, and ask a local AI assistant about the results."
    ),
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # PostgreSQL stays the only database, but pgvector turns it into a vector
    # store too, so ai_summaries.embedding can be created and indexed below.
    ensure_pgvector_extension()
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


app.include_router(upload.router)
app.include_router(datasets.router)
app.include_router(comparisons.router)
app.include_router(ai.router)
