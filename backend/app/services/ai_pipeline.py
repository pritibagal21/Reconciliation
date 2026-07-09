"""Semantic AI pipeline.

For a completed comparison, this module:

1. Retrieves the EDA, cleaning, comparative, and reconciliation reports
   (exact data, straight from PostgreSQL — never from vector search).
2. Asks a local LLM (Ollama) to turn that technical data into six
   business-friendly documents: executive summary, business summary,
   technical summary, data quality summary, recommendations, and trend
   analysis.
3. Stores each document in `ai_summaries` and embeds it with Sentence
   Transformers, storing the vector in the same row (pgvector column) along
   with its metadata (comparison id, dataset id, version, document type,
   timestamp).

If the local LLM or the embedding model isn't available in this environment,
each step degrades gracefully to a deterministic, data-driven fallback rather
than failing the whole pipeline (and therefore never blocks an upload).
"""
import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app import models
from app.models import DOCUMENT_TYPES
from app.services import embeddings, llm_client

SYSTEM_PROMPT = (
    "You are a data reconciliation analyst assistant. You are given exact, "
    "already-computed technical report data for one dataset version "
    "comparison. Rewrite it into clear, business-friendly language for the "
    "requested audiences. Never invent numbers that aren't in the provided "
    "data — only explain, interpret, and contextualize them. Respond ONLY "
    "with a single JSON object, no markdown fences, no commentary."
)


# ---------------------------------------------------------------------------
# Context assembly (exact data from PostgreSQL)
# ---------------------------------------------------------------------------

def _build_report_context(db: Session, comparison: models.Comparison) -> Dict[str, Any]:
    source_v = comparison.source_version
    target_v = comparison.target_version
    cr = comparison.comparative_report
    rc = comparison.reconciliation

    history = (
        db.query(models.Comparison)
        .filter(
            models.Comparison.dataset_id == comparison.dataset_id,
            models.Comparison.status == "completed",
            models.Comparison.created_at < comparison.created_at,
        )
        .order_by(models.Comparison.created_at.desc())
        .limit(5)
        .all()
    )
    history_summary = []
    for h in history:
        if h.reconciliation and h.comparative_report:
            history_summary.append({
                "comparison_id": h.id,
                "source_version": h.source_version.version_number if h.source_version else None,
                "target_version": h.target_version.version_number if h.target_version else None,
                "quality_diff": h.comparative_report.quality_diff,
                "row_diff": h.comparative_report.row_diff,
                "matched": h.reconciliation.matched_count,
                "updated": h.reconciliation.updated_count,
                "inserted": h.reconciliation.inserted_count,
                "deleted": h.reconciliation.deleted_count,
                "changed_columns": h.reconciliation.changed_columns,
            })

    return {
        "dataset_name": comparison.dataset.name if comparison.dataset else None,
        "comparison_id": comparison.id,
        "source_version": source_v.version_number if source_v else None,
        "target_version": target_v.version_number if target_v else None,
        "source_filename": source_v.original_filename if source_v else None,
        "target_filename": target_v.original_filename if target_v else None,
        "eda": {
            "source": _eda_snapshot(source_v),
            "target": _eda_snapshot(target_v),
        },
        "cleaning": _cleaning_snapshot(target_v),
        "comparative": {
            "row_diff": cr.row_diff, "column_diff": cr.column_diff,
            "missing_value_diff": cr.missing_value_diff, "duplicate_diff": cr.duplicate_diff,
            "schema_diff": cr.schema_diff, "quality_diff": cr.quality_diff,
            "source_quality": cr.source_quality, "target_quality": cr.target_quality,
        } if cr else None,
        "reconciliation": {
            "key_column": rc.key_column, "key_strategy": rc.key_strategy,
            "matched_count": rc.matched_count, "updated_count": rc.updated_count,
            "inserted_count": rc.inserted_count, "deleted_count": rc.deleted_count,
            "changed_columns": rc.changed_columns,
        } if rc else None,
        "recent_history": history_summary,
    }


def _eda_snapshot(version: Optional[models.DatasetVersion]) -> Optional[Dict[str, Any]]:
    if version is None or version.eda_report is None:
        return None
    e = version.eda_report
    return {
        "version_number": version.version_number,
        "rows": e.rows, "columns": e.columns,
        "missing_total": e.missing_total, "duplicate_rows": e.duplicate_rows,
        "quality_score": e.quality_score, "dtypes": e.dtypes,
    }


def _cleaning_snapshot(version: Optional[models.DatasetVersion]) -> Optional[Dict[str, Any]]:
    if version is None or version.cleaning_log is None:
        return None
    c = version.cleaning_log
    return {
        "rows_before": c.rows_before, "rows_after": c.rows_after,
        "columns_cleaned": c.columns_cleaned, "actions": c.actions,
    }


# ---------------------------------------------------------------------------
# LLM generation (with deterministic fallback)
# ---------------------------------------------------------------------------

def _prompt_for_context(context: Dict[str, Any]) -> str:
    return (
        "Here is the technical report data for a dataset version comparison, "
        "as JSON:\n\n" + json.dumps(context, default=str) + "\n\n"
        "Produce a JSON object with exactly these keys, each a string:\n"
        "- executive_summary: 2-4 sentences for leadership, focused on what "
        "changed and whether it's good/bad news.\n"
        "- business_summary: what changed in plain language for a "
        "non-technical business stakeholder (new/removed fields, row volume "
        "changes, notable record changes), a short paragraph.\n"
        "- technical_summary: precise technical detail (schema diffs, dtype "
        "changes, key strategy, counts) for an engineer, a short paragraph.\n"
        "- data_quality_summary: assessment of data quality trend (quality "
        "scores, missing values, duplicates), a short paragraph.\n"
        "- recommendations: 2-4 concrete, actionable bullet points (as a "
        "single string with newlines) for what the team should do next.\n"
        "- trend_analysis: how this comparison fits with recent history for "
        "this dataset (use recent_history if present; if empty, say there's "
        "not yet enough history), a short paragraph.\n"
    )


def _fallback_summaries(context: Dict[str, Any]) -> Dict[str, str]:
    """Deterministic, template-based summaries built directly from the exact
    report data. Used when the local LLM is unavailable."""
    cr = context.get("comparative") or {}
    rc = context.get("reconciliation") or {}
    eda_t = (context.get("eda") or {}).get("target") or {}
    cleaning = context.get("cleaning") or {}
    sv, tv = context.get("source_version"), context.get("target_version")
    name = context.get("dataset_name") or "the dataset"

    added = (cr.get("schema_diff") or {}).get("added_columns", [])
    removed = (cr.get("schema_diff") or {}).get("removed_columns", [])
    q_diff = cr.get("quality_diff")
    q_dir = "improved" if (q_diff or 0) > 0 else "declined" if (q_diff or 0) < 0 else "held steady"

    executive_summary = (
        f"Version {sv} to Version {tv} of '{name}': {rc.get('matched_count', 0)} records "
        f"unchanged, {rc.get('updated_count', 0)} updated, {rc.get('inserted_count', 0)} added, "
        f"and {rc.get('deleted_count', 0)} removed. Data quality {q_dir} "
        f"({cr.get('source_quality')}% \u2192 {cr.get('target_quality')}%)."
    )
    business_summary = (
        f"Between the two uploads, row count changed by {cr.get('row_diff', 0)}. "
        + (f"New columns introduced: {', '.join(added)}. " if added else "")
        + (f"Columns removed: {', '.join(removed)}. " if removed else "")
        + f"Record-level changes: {rc.get('updated_count', 0)} updated, "
        f"{rc.get('inserted_count', 0)} inserted, {rc.get('deleted_count', 0)} deleted, "
        f"matched against {rc.get('matched_count', 0)} unchanged records."
    )
    technical_summary = (
        f"Key strategy: {rc.get('key_strategy')} (key column: {rc.get('key_column')}). "
        f"Schema diff -> added: {added or 'none'}, removed: {removed or 'none'}, "
        f"type changes: {(cr.get('schema_diff') or {}).get('type_changed') or 'none'}. "
        f"Column diff: {cr.get('column_diff')}, duplicate diff: {cr.get('duplicate_diff')}. "
        f"Changed columns across updated records: {rc.get('changed_columns') or 'none'}."
    )
    data_quality_summary = (
        f"Target version quality score: {eda_t.get('quality_score')} "
        f"(missing values: {eda_t.get('missing_total')}, duplicate rows: {eda_t.get('duplicate_rows')}). "
        f"Cleaning step touched {len(cleaning.get('columns_cleaned') or [])} column(s), "
        f"reducing rows from {cleaning.get('rows_before')} to {cleaning.get('rows_after')} "
        f"(duplicate removal / normalization)."
    )
    recs = []
    if q_diff is not None and q_diff < 0:
        recs.append("Investigate the drop in data quality score before the next reconciliation cycle.")
    if added:
        recs.append(f"Confirm the newly introduced column(s) ({', '.join(added)}) are intentional and downstream consumers are updated.")
    if removed:
        recs.append(f"Verify removal of column(s) ({', '.join(removed)}) doesn't break downstream reports.")
    if (rc.get("deleted_count") or 0) > (rc.get("inserted_count") or 0):
        recs.append("Review deleted records to confirm they were intentional removals, not data loss.")
    if not recs:
        recs.append("No immediate action needed; changes are within normal reconciliation patterns.")
    recommendations = "\n".join(f"- {r}" for r in recs)

    history = context.get("recent_history") or []
    if history:
        trend_analysis = (
            f"Over the last {len(history)} comparison(s) for '{name}', quality change averaged "
            f"{sum(h.get('quality_diff') or 0 for h in history) / len(history):.1f} points per step. "
            f"Most recent comparisons: " + "; ".join(
                f"#{h['comparison_id']} (V{h['source_version']}\u2192V{h['target_version']}: "
                f"{h['updated']} updated, {h['inserted']} inserted, {h['deleted']} deleted)"
                for h in history
            ) + "."
        )
    else:
        trend_analysis = f"This is the first recorded comparison for '{name}' with trend history; no prior data to compare against yet."

    return {
        "executive_summary": executive_summary,
        "business_summary": business_summary,
        "technical_summary": technical_summary,
        "data_quality_summary": data_quality_summary,
        "recommendations": recommendations,
        "trend_analysis": trend_analysis,
    }


def _generate_via_llm(context: Dict[str, Any]) -> Optional[Dict[str, str]]:
    try:
        raw = llm_client.generate(_prompt_for_context(context), system=SYSTEM_PROMPT)
    except llm_client.LLMUnavailableError:
        return None

    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.split("\n", 1)[-1] if cleaned.lower().startswith("json") else cleaned
    try:
        parsed = json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        return None

    if not all(k in parsed and isinstance(parsed[k], str) and parsed[k].strip() for k in DOCUMENT_TYPES):
        return None
    return {k: parsed[k].strip() for k in DOCUMENT_TYPES}


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_summaries_for_comparison(db: Session, comparison_id: int, force: bool = False) -> List[models.AiSummary]:
    """Generate (or regenerate) all six AI summaries for a completed
    comparison, embed them, and persist them. Returns the created rows.
    Safe to call from a background task with its own DB session."""
    comparison = (
        db.query(models.Comparison)
        .filter(models.Comparison.id == comparison_id)
        .first()
    )
    if comparison is None or comparison.status != "completed":
        return []

    existing = db.query(models.AiSummary).filter(models.AiSummary.comparison_id == comparison_id).all()
    if existing and not force:
        return existing
    for row in existing:
        db.delete(row)
    db.flush()

    context = _build_report_context(db, comparison)

    summaries = _generate_via_llm(context)
    source = "ollama"
    if summaries is None:
        summaries = _fallback_summaries(context)
        source = "fallback_template"

    texts = [summaries[doc_type] for doc_type in DOCUMENT_TYPES]
    vectors = embeddings.embed_texts(texts)
    if vectors is None:
        vectors = [None] * len(texts)

    created = []
    for doc_type, text, vector in zip(DOCUMENT_TYPES, texts, vectors):
        row = models.AiSummary(
            comparison_id=comparison.id,
            dataset_id=comparison.dataset_id,
            version_id=comparison.target_version_id,
            version_number=comparison.target_version.version_number if comparison.target_version else 0,
            document_type=doc_type,
            content=text,
            generation_meta={
                "source": source,
                "llm_model": _current_model_name() if source == "ollama" else None,
                "embedding_available": vector is not None,
            },
            embedding=vector,
        )
        db.add(row)
        created.append(row)

    db.flush()
    return created


def _current_model_name() -> str:
    from app.config import settings
    return settings.OLLAMA_MODEL
