from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, ConfigDict


class EdaReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rows: int
    columns: int
    dtypes: Dict[str, Any]
    missing_values: Dict[str, Any]
    missing_total: int
    duplicate_rows: int
    memory_usage_bytes: int
    quality_score: float
    column_stats: Dict[str, Any]
    created_at: datetime


class CleaningLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actions: List[Any]
    rows_before: int
    rows_after: int
    columns_cleaned: List[str]
    created_at: datetime


class VersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    version_number: int
    original_filename: str
    file_type: str
    upload_timestamp: datetime
    row_count: int
    column_count: int
    eda_report: Optional[EdaReportOut] = None
    cleaning_log: Optional[CleaningLogOut] = None


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    versions: List[VersionOut] = []


class DatasetSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    version_count: int
    latest_version: Optional[int] = None
    latest_quality_score: Optional[float] = None


class UploadResultOut(BaseModel):
    dataset_id: int
    version_id: int
    version_number: int
    filename: str
    comparison_id: Optional[int] = None


class ComparativeReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    row_diff: int
    column_diff: int
    missing_value_diff: Dict[str, Any]
    duplicate_diff: int
    schema_diff: Dict[str, Any]
    quality_diff: float
    source_quality: float
    target_quality: float
    created_at: datetime


class ReconciliationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key_column: Optional[str]
    key_strategy: Optional[str]
    matched_count: int
    updated_count: int
    inserted_count: int
    deleted_count: int
    changed_columns: List[str]
    created_at: datetime


class ComparisonListOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    dataset_name: Optional[str] = None
    source_version_id: int
    target_version_id: int
    source_version_number: Optional[int] = None
    target_version_number: Optional[int] = None
    status: str
    created_at: datetime


class ComparisonDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    dataset_id: int
    source_version: VersionOut
    target_version: VersionOut
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    comparative_report: Optional[ComparativeReportOut] = None
    reconciliation: Optional[ReconciliationOut] = None


class RecordPage(BaseModel):
    total: int
    page: int
    page_size: int
    records: List[Dict[str, Any]]


# --- Semantic AI layer ---

class AiSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    comparison_id: int
    dataset_id: int
    version_number: int
    document_type: str
    content: str
    generation_meta: Dict[str, Any]
    created_at: datetime


class GenerateSummariesOut(BaseModel):
    comparison_id: int
    summaries: List[AiSummaryOut]


class ChatRequest(BaseModel):
    question: str
    dataset_id: Optional[int] = None
    top_k: Optional[int] = None


class ChatSourceOut(BaseModel):
    comparison_id: int
    document_type: str


class ChatResponse(BaseModel):
    answer: str
    source: str
    retrieval_mode: str
    comparison_ids: List[int]
    summaries_used: List[ChatSourceOut]
