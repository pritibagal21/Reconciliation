from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.config import settings
from app.services import ai_pipeline, chat_service, llm_client, embeddings

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.get("/status")
def ai_status():
    """Lets the frontend show whether the local LLM / embedding model are
    actually reachable, vs. running in fallback mode."""
    return {
        "ollama_available": llm_client.is_available(),
        "ollama_model": settings.OLLAMA_MODEL,
        "embedding_model_available": embeddings.is_available(),
        "embedding_model": settings.EMBEDDING_MODEL_NAME,
    }


@router.post("/comparisons/{comparison_id}/generate", response_model=schemas.GenerateSummariesOut)
def generate_summaries(comparison_id: int, force: bool = False, db: Session = Depends(get_db)):
    comparison = db.query(models.Comparison).filter(models.Comparison.id == comparison_id).first()
    if comparison is None:
        raise HTTPException(status_code=404, detail="Comparison not found")
    if comparison.status != "completed":
        raise HTTPException(status_code=400, detail="Comparison must be completed before generating AI summaries")

    summaries = ai_pipeline.generate_summaries_for_comparison(db, comparison_id, force=force)
    db.commit()
    for s in summaries:
        db.refresh(s)
    return schemas.GenerateSummariesOut(comparison_id=comparison_id, summaries=summaries)


@router.get("/comparisons/{comparison_id}/summaries", response_model=List[schemas.AiSummaryOut])
def get_summaries(comparison_id: int, db: Session = Depends(get_db)):
    summaries = (
        db.query(models.AiSummary)
        .filter(models.AiSummary.comparison_id == comparison_id)
        .order_by(models.AiSummary.document_type)
        .all()
    )
    return summaries


@router.post("/chat", response_model=schemas.ChatResponse)
def chat(request: schemas.ChatRequest, db: Session = Depends(get_db)):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="question is required")

    result = chat_service.answer_question(
        db,
        question=question,
        dataset_id=request.dataset_id,
        top_k=request.top_k or settings.CHAT_TOP_K,
    )
    return schemas.ChatResponse(**result)
