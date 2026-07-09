from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.get("", response_model=List[schemas.DatasetSummaryOut])
def list_datasets(db: Session = Depends(get_db)):
    datasets = db.query(models.Dataset).options(joinedload(models.Dataset.versions)).all()
    out = []
    for ds in datasets:
        versions = sorted(ds.versions, key=lambda v: v.version_number)
        latest = versions[-1] if versions else None
        latest_quality = None
        if latest and latest.eda_report:
            latest_quality = latest.eda_report.quality_score
        out.append(schemas.DatasetSummaryOut(
            id=ds.id, name=ds.name, created_at=ds.created_at,
            version_count=len(versions),
            latest_version=latest.version_number if latest else None,
            latest_quality_score=latest_quality,
        ))
    return out


@router.get("/{dataset_id}", response_model=schemas.DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).options(
        joinedload(models.Dataset.versions).joinedload(models.DatasetVersion.eda_report),
        joinedload(models.Dataset.versions).joinedload(models.DatasetVersion.cleaning_log),
    ).filter(models.Dataset.id == dataset_id).first()
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


@router.get("/{dataset_id}/versions/{version_id}", response_model=schemas.VersionOut)
def get_version(dataset_id: int, version_id: int, db: Session = Depends(get_db)):
    version = db.query(models.DatasetVersion).filter(
        models.DatasetVersion.id == version_id,
        models.DatasetVersion.dataset_id == dataset_id,
    ).first()
    if version is None:
        raise HTTPException(status_code=404, detail="Version not found")
    return version
