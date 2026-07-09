from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db, SessionLocal
from app import models, schemas
from app.services import file_utils, eda as eda_service, cleaning as cleaning_service
from app.services import comparative as comparative_service, reconciliation as recon_service
from app.services import ai_pipeline

router = APIRouter(prefix="/api/upload", tags=["upload"])


def _generate_ai_summaries_background(comparison_id: int) -> None:
    """Runs after the HTTP response has been sent, in its own DB session.
    Never raises into the request lifecycle — failures here (e.g. Ollama not
    running yet) are swallowed by ai_pipeline's own fallbacks, and anything
    unexpected is caught here as a last resort so it can never affect uploads."""
    db = SessionLocal()
    try:
        ai_pipeline.generate_summaries_for_comparison(db, comparison_id)
        db.commit()
    except Exception:  # noqa: BLE001 - best-effort background enrichment
        db.rollback()
    finally:
        db.close()


def _get_or_create_dataset(db: Session, name: str) -> models.Dataset:
    dataset = db.query(models.Dataset).filter(models.Dataset.name == name).first()
    if dataset is None:
        dataset = models.Dataset(name=name)
        db.add(dataset)
        db.flush()
    return dataset


def _process_single_file(db: Session, dataset: models.Dataset, file: UploadFile, file_bytes: bytes) -> models.DatasetVersion:
    stored_filename, file_type = file_utils.save_upload_file(file_bytes, file.filename)
    raw_df = file_utils.load_dataframe(stored_filename, file_type)

    cleaned_df, cleaning_log_data = cleaning_service.clean_dataframe(raw_df)
    file_utils.save_dataframe(cleaned_df, stored_filename, file_type)

    eda_data = eda_service.generate_eda_report(cleaned_df)

    next_version_number = (
        db.query(models.DatasetVersion)
        .filter(models.DatasetVersion.dataset_id == dataset.id)
        .count()
    ) + 1

    version = models.DatasetVersion(
        dataset_id=dataset.id,
        version_number=next_version_number,
        original_filename=file.filename,
        stored_filename=stored_filename,
        file_type=file_type,
        row_count=eda_data["rows"],
        column_count=eda_data["columns"],
    )
    db.add(version)
    db.flush()

    eda_report = models.EdaReport(version_id=version.id, **eda_data)
    db.add(eda_report)

    cleaning_log = models.CleaningLog(version_id=version.id, **cleaning_log_data)
    db.add(cleaning_log)
    db.flush()

    return version


def _run_comparison(db: Session, dataset: models.Dataset, source_version: models.DatasetVersion, target_version: models.DatasetVersion) -> models.Comparison:
    comparison = models.Comparison(
        dataset_id=dataset.id,
        source_version_id=source_version.id,
        target_version_id=target_version.id,
        status="pending",
    )
    db.add(comparison)
    db.flush()

    try:
        source_df = file_utils.load_dataframe(source_version.stored_filename, source_version.file_type)
        target_df = file_utils.load_dataframe(target_version.stored_filename, target_version.file_type)

        # Re-derive typed values for accurate comparison (numeric/date columns
        # were already standardized during cleaning and saved to disk).
        source_eda = source_version.eda_report
        target_eda = target_version.eda_report

        comp_data = comparative_service.generate_comparative_report(
            {
                "rows": source_eda.rows, "columns": source_eda.columns,
                "dtypes": source_eda.dtypes, "missing_values": source_eda.missing_values,
                "duplicate_rows": source_eda.duplicate_rows, "quality_score": source_eda.quality_score,
            },
            {
                "rows": target_eda.rows, "columns": target_eda.columns,
                "dtypes": target_eda.dtypes, "missing_values": target_eda.missing_values,
                "duplicate_rows": target_eda.duplicate_rows, "quality_score": target_eda.quality_score,
            },
        )
        comparative_report = models.ComparativeReport(comparison_id=comparison.id, **comp_data)
        db.add(comparative_report)

        recon_result = recon_service.reconcile(source_df, target_df)

        reconciliation = models.Reconciliation(
            comparison_id=comparison.id,
            key_column=recon_result["key_column"],
            key_strategy=recon_result["key_strategy"],
            matched_count=recon_result["matched_count"],
            updated_count=recon_result["updated_count"],
            inserted_count=recon_result["inserted_count"],
            deleted_count=recon_result["deleted_count"],
            changed_columns=recon_result["changed_columns"],
        )
        db.add(reconciliation)
        db.flush()

        for rec in recon_result["matched"]:
            db.add(models.MatchedRecord(reconciliation_id=reconciliation.id, key_value=rec["key_value"], data=rec["data"]))
        for rec in recon_result["updated"]:
            db.add(models.UpdatedRecord(
                reconciliation_id=reconciliation.id, key_value=rec["key_value"],
                old_data=rec["old_data"], new_data=rec["new_data"], changed_fields=rec["changed_fields"],
            ))
        for rec in recon_result["inserted"]:
            db.add(models.InsertedRecord(reconciliation_id=reconciliation.id, key_value=rec["key_value"], data=rec["data"]))
        for rec in recon_result["deleted"]:
            db.add(models.DeletedRecord(reconciliation_id=reconciliation.id, key_value=rec["key_value"], data=rec["data"]))

        comparison.status = "completed"
    except Exception as exc:  # noqa: BLE001
        comparison.status = "failed"
        comparison.error_message = str(exc)

    db.flush()
    return comparison


@router.post("", response_model=List[schemas.UploadResultOut])
async def upload_files(
    background_tasks: BackgroundTasks,
    dataset_name: str = Form(..., description="Logical dataset name. Files are appended as new versions of this dataset."),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    dataset_name = dataset_name.strip()
    if not dataset_name:
        raise HTTPException(status_code=400, detail="dataset_name is required")

    dataset = _get_or_create_dataset(db, dataset_name)

    results = []
    previous_version = (
        db.query(models.DatasetVersion)
        .filter(models.DatasetVersion.dataset_id == dataset.id)
        .order_by(models.DatasetVersion.version_number.desc())
        .first()
    )

    for file in files:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail=f"{file.filename} is empty")
        try:
            version = _process_single_file(db, dataset, file, contents)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

        comparison_id: Optional[int] = None
        if previous_version is not None:
            comparison = _run_comparison(db, dataset, previous_version, version)
            comparison_id = comparison.id
            if settings.AI_PIPELINE_ENABLED and comparison.status == "completed":
                background_tasks.add_task(_generate_ai_summaries_background, comparison_id)

        results.append(schemas.UploadResultOut(
            dataset_id=dataset.id,
            version_id=version.id,
            version_number=version.version_number,
            filename=version.original_filename,
            comparison_id=comparison_id,
        ))
        previous_version = version

    db.commit()
    return results
