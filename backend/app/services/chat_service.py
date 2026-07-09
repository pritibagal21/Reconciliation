"""Chatbot service.

Flow (as specified):

  question -> embed question -> pgvector similarity search over AI summaries
  -> extract comparison ids -> fetch EXACT reports for those comparisons from
  PostgreSQL relational tables -> send context to local LLM -> answer.

Vector search is only ever used to find which *summaries* (and therefore
which comparisons) are semantically relevant to the question. It is never
used to retrieve exact reconciliation numbers — those always come straight
from the relational tables, so counts and figures in answers are exact.
"""
import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app import models
from app.services import embeddings, llm_client, ai_pipeline

SYSTEM_PROMPT = (
    "You are a helpful assistant for a data reconciliation system. Answer "
    "the user's question using ONLY the provided context (AI summaries and "
    "exact report data). If the context doesn't contain the answer, say so "
    "plainly instead of guessing. Cite comparison IDs and version numbers "
    "when relevant. Keep answers concise."
)


def _vector_search(db: Session, query_vector: List[float], dataset_id: Optional[int], top_k: int) -> List[models.AiSummary]:
    q = db.query(models.AiSummary)
    if dataset_id is not None:
        q = q.filter(models.AiSummary.dataset_id == dataset_id)
    q = q.filter(models.AiSummary.embedding.isnot(None))
    # cosine_distance is provided by pgvector's SQLAlchemy integration and
    # compiles to a native pgvector `<=>` operator, so the similarity search
    # itself runs inside PostgreSQL.
    q = q.order_by(models.AiSummary.embedding.cosine_distance(query_vector)).limit(top_k)
    return q.all()


def _keyword_fallback_search(db: Session, question: str, dataset_id: Optional[int], top_k: int) -> List[models.AiSummary]:
    """Used only if the embedding model isn't available in this environment,
    so the chatbot still works (with cruder relevance) offline-first."""
    q = db.query(models.AiSummary)
    if dataset_id is not None:
        q = q.filter(models.AiSummary.dataset_id == dataset_id)

    terms = [t for t in question.lower().split() if len(t) > 2]
    candidates = q.order_by(models.AiSummary.created_at.desc()).limit(200).all()
    scored = []
    for row in candidates:
        text = row.content.lower()
        score = sum(text.count(t) for t in terms)
        scored.append((score, row))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [row for score, row in scored[:top_k] if score > 0] or candidates[:top_k]


def _exact_reports_for_comparisons(db: Session, comparison_ids: List[int]) -> List[Dict[str, Any]]:
    """Pull the exact, authoritative reconciliation data straight from
    PostgreSQL relational tables for each comparison referenced by the
    retrieved summaries."""
    reports = []
    comparisons = (
        db.query(models.Comparison)
        .filter(models.Comparison.id.in_(comparison_ids))
        .all()
    )
    for c in comparisons:
        reports.append(ai_pipeline._build_report_context(db, c))  # noqa: SLF001 - internal reuse, exact data assembly
    return reports


def answer_question(db: Session, question: str, dataset_id: Optional[int] = None, top_k: int = 6) -> Dict[str, Any]:
    query_vector = embeddings.embed_text(question)

    if query_vector is not None:
        summaries = _vector_search(db, query_vector, dataset_id, top_k)
        retrieval_mode = "pgvector_cosine_similarity"
    else:
        summaries = _keyword_fallback_search(db, question, dataset_id, top_k)
        retrieval_mode = "keyword_fallback"

    comparison_ids = sorted({s.comparison_id for s in summaries})
    exact_reports = _exact_reports_for_comparisons(db, comparison_ids)

    context = {
        "question": question,
        "retrieved_summaries": [
            {
                "comparison_id": s.comparison_id,
                "document_type": s.document_type,
                "version": s.version_number,
                "content": s.content,
            }
            for s in summaries
        ],
        "exact_reports": exact_reports,
    }

    prompt = (
        "Context (retrieved semantic summaries + exact PostgreSQL report data):\n\n"
        + json.dumps(context, default=str)
        + f"\n\nQuestion: {question}\n\nAnswer the question using only this context."
    )

    try:
        answer_text = llm_client.generate(prompt, system=SYSTEM_PROMPT)
        source = "ollama"
        if not answer_text:
            raise llm_client.LLMUnavailableError("empty response")
    except llm_client.LLMUnavailableError:
        answer_text = _fallback_answer(question, summaries, exact_reports)
        source = "fallback_template"

    return {
        "answer": answer_text,
        "source": source,
        "retrieval_mode": retrieval_mode,
        "comparison_ids": comparison_ids,
        "summaries_used": [
            {"comparison_id": s.comparison_id, "document_type": s.document_type}
            for s in summaries
        ],
    }


def _fallback_answer(question: str, summaries: List[models.AiSummary], exact_reports: List[Dict[str, Any]]) -> str:
    """Deterministic answer built by stitching together the most relevant
    retrieved summary text and exact figures, for when the local LLM isn't
    reachable."""
    if not summaries:
        return (
            "I couldn't find any AI summaries yet for that question. "
            "Summaries are generated automatically after each comparison completes."
        )

    lines = []
    top = summaries[0]
    lines.append(f"Based on comparison #{top.comparison_id} (version {top.version_number}): {top.content}")

    for report in exact_reports:
        rc = report.get("reconciliation")
        if rc:
            lines.append(
                f"Comparison #{report['comparison_id']}: {rc['matched_count']} matched, "
                f"{rc['updated_count']} updated, {rc['inserted_count']} inserted, "
                f"{rc['deleted_count']} deleted (source: PostgreSQL, exact)."
            )
    return "\n".join(lines)
