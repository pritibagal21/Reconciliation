import io
from typing import List, Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/comparisons", tags=["comparisons"])

RECORD_MODELS = {
    "matched": models.MatchedRecord,
    "updated": models.UpdatedRecord,
    "inserted": models.InsertedRecord,
    "deleted": models.DeletedRecord,
}


@router.get("", response_model=List[schemas.ComparisonListOut])
def list_comparisons(dataset_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(models.Comparison).options(
        joinedload(models.Comparison.dataset),
        joinedload(models.Comparison.source_version),
        joinedload(models.Comparison.target_version),
    ).order_by(models.Comparison.created_at.desc())
    if dataset_id is not None:
        query = query.filter(models.Comparison.dataset_id == dataset_id)
    comparisons = query.all()

    out = []
    for c in comparisons:
        out.append(schemas.ComparisonListOut(
            id=c.id,
            dataset_id=c.dataset_id,
            dataset_name=c.dataset.name if c.dataset else None,
            source_version_id=c.source_version_id,
            target_version_id=c.target_version_id,
            source_version_number=c.source_version.version_number if c.source_version else None,
            target_version_number=c.target_version.version_number if c.target_version else None,
            status=c.status,
            created_at=c.created_at,
        ))
    return out


@router.get("/{comparison_id}", response_model=schemas.ComparisonDetailOut)
def get_comparison(comparison_id: int, db: Session = Depends(get_db)):
    comparison = db.query(models.Comparison).options(
        joinedload(models.Comparison.source_version).joinedload(models.DatasetVersion.eda_report),
        joinedload(models.Comparison.source_version).joinedload(models.DatasetVersion.cleaning_log),
        joinedload(models.Comparison.target_version).joinedload(models.DatasetVersion.eda_report),
        joinedload(models.Comparison.target_version).joinedload(models.DatasetVersion.cleaning_log),
        joinedload(models.Comparison.comparative_report),
        joinedload(models.Comparison.reconciliation),
    ).filter(models.Comparison.id == comparison_id).first()
    if comparison is None:
        raise HTTPException(status_code=404, detail="Comparison not found")
    return comparison


@router.get("/{comparison_id}/records/{record_type}", response_model=schemas.RecordPage)
def get_records(
    comparison_id: int,
    record_type: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=500),
    db: Session = Depends(get_db),
):
    if record_type not in RECORD_MODELS:
        raise HTTPException(status_code=400, detail=f"record_type must be one of {list(RECORD_MODELS)}")

    reconciliation = db.query(models.Reconciliation).filter(
        models.Reconciliation.comparison_id == comparison_id
    ).first()
    if reconciliation is None:
        raise HTTPException(status_code=404, detail="Reconciliation not found for this comparison")

    model = RECORD_MODELS[record_type]
    base_query = db.query(model).filter(model.reconciliation_id == reconciliation.id)
    total = base_query.count()
    rows = base_query.offset((page - 1) * page_size).limit(page_size).all()

    records = []
    for r in rows:
        if record_type == "updated":
            records.append({
                "key_value": r.key_value,
                "old_data": r.old_data,
                "new_data": r.new_data,
                "changed_fields": r.changed_fields,
            })
        else:
            records.append({"key_value": r.key_value, "data": r.data})

    return schemas.RecordPage(total=total, page=page, page_size=page_size, records=records)


def _records_to_dataframe(record_type: str, rows) -> pd.DataFrame:
    if record_type == "updated":
        flat = []
        for r in rows:
            row = {"key_value": r.key_value, "changed_fields": ", ".join(r.changed_fields or [])}
            for k, v in (r.old_data or {}).items():
                row[f"old__{k}"] = v
            for k, v in (r.new_data or {}).items():
                row[f"new__{k}"] = v
            flat.append(row)
        return pd.DataFrame(flat)
    else:
        flat = []
        for r in rows:
            row = {"key_value": r.key_value}
            row.update(r.data or {})
            flat.append(row)
        return pd.DataFrame(flat)


@router.get("/{comparison_id}/download/{record_type}")
def download_records(comparison_id: int, record_type: str, db: Session = Depends(get_db)):
    if record_type not in RECORD_MODELS:
        raise HTTPException(status_code=400, detail=f"record_type must be one of {list(RECORD_MODELS)}")

    reconciliation = db.query(models.Reconciliation).filter(
        models.Reconciliation.comparison_id == comparison_id
    ).first()
    if reconciliation is None:
        raise HTTPException(status_code=404, detail="Reconciliation not found for this comparison")

    model = RECORD_MODELS[record_type]
    rows = db.query(model).filter(model.reconciliation_id == reconciliation.id).all()

    df = _records_to_dataframe(record_type, rows)
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)

    filename = f"comparison_{comparison_id}_{record_type}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
