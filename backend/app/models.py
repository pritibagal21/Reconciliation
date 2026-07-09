from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Float, Text, JSON, Index
)
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.config import settings
from app.database import Base


class Dataset(Base):
    """A logical dataset. Every uploaded file for the same dataset name
    becomes a new version under this dataset."""
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    versions = relationship(
        "DatasetVersion", back_populates="dataset",
        cascade="all, delete-orphan", order_by="DatasetVersion.version_number"
    )


class DatasetVersion(Base):
    __tablename__ = "versions"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    original_filename = Column(String, nullable=False)
    stored_filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # csv | xlsx
    upload_timestamp = Column(DateTime, default=datetime.utcnow)
    row_count = Column(Integer, default=0)
    column_count = Column(Integer, default=0)

    dataset = relationship("Dataset", back_populates="versions")
    eda_report = relationship(
        "EdaReport", back_populates="version", uselist=False,
        cascade="all, delete-orphan"
    )
    cleaning_log = relationship(
        "CleaningLog", back_populates="version", uselist=False,
        cascade="all, delete-orphan"
    )


class EdaReport(Base):
    __tablename__ = "eda_reports"

    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("versions.id"), nullable=False)
    rows = Column(Integer)
    columns = Column(Integer)
    dtypes = Column(JSON)              # {col: dtype}
    missing_values = Column(JSON)      # {col: count}
    missing_total = Column(Integer)
    duplicate_rows = Column(Integer)
    memory_usage_bytes = Column(Integer)
    quality_score = Column(Float)
    column_stats = Column(JSON)        # {col: {min,max,unique,...}}
    created_at = Column(DateTime, default=datetime.utcnow)

    version = relationship("DatasetVersion", back_populates="eda_report")


class CleaningLog(Base):
    __tablename__ = "cleaning_logs"

    id = Column(Integer, primary_key=True, index=True)
    version_id = Column(Integer, ForeignKey("versions.id"), nullable=False)
    actions = Column(JSON)             # list of {action, detail}
    rows_before = Column(Integer)
    rows_after = Column(Integer)
    columns_cleaned = Column(JSON)     # list of column names touched
    created_at = Column(DateTime, default=datetime.utcnow)

    version = relationship("DatasetVersion", back_populates="cleaning_log")


class Comparison(Base):
    __tablename__ = "comparisons"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    source_version_id = Column(Integer, ForeignKey("versions.id"), nullable=False)
    target_version_id = Column(Integer, ForeignKey("versions.id"), nullable=False)
    status = Column(String, default="completed")  # pending|completed|failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("Dataset")
    source_version = relationship("DatasetVersion", foreign_keys=[source_version_id])
    target_version = relationship("DatasetVersion", foreign_keys=[target_version_id])

    comparative_report = relationship(
        "ComparativeReport", back_populates="comparison", uselist=False,
        cascade="all, delete-orphan"
    )
    reconciliation = relationship(
        "Reconciliation", back_populates="comparison", uselist=False,
        cascade="all, delete-orphan"
    )


class ComparativeReport(Base):
    __tablename__ = "comparative_reports"

    id = Column(Integer, primary_key=True, index=True)
    comparison_id = Column(Integer, ForeignKey("comparisons.id"), nullable=False)
    row_diff = Column(Integer)
    column_diff = Column(Integer)
    missing_value_diff = Column(JSON)   # {col: delta}
    duplicate_diff = Column(Integer)
    schema_diff = Column(JSON)          # {added:[], removed:[], type_changed:[]}
    quality_diff = Column(Float)
    source_quality = Column(Float)
    target_quality = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    comparison = relationship("Comparison", back_populates="comparative_report")


class Reconciliation(Base):
    __tablename__ = "reconciliation"

    id = Column(Integer, primary_key=True, index=True)
    comparison_id = Column(Integer, ForeignKey("comparisons.id"), nullable=False)
    key_column = Column(String)
    key_strategy = Column(String)   # detected_id | composite_hash
    matched_count = Column(Integer)
    updated_count = Column(Integer)
    inserted_count = Column(Integer)
    deleted_count = Column(Integer)
    changed_columns = Column(JSON)  # list of columns that had any change
    created_at = Column(DateTime, default=datetime.utcnow)

    comparison = relationship("Comparison", back_populates="reconciliation")
    matched_records = relationship("MatchedRecord", back_populates="reconciliation", cascade="all, delete-orphan")
    updated_records = relationship("UpdatedRecord", back_populates="reconciliation", cascade="all, delete-orphan")
    inserted_records = relationship("InsertedRecord", back_populates="reconciliation", cascade="all, delete-orphan")
    deleted_records = relationship("DeletedRecord", back_populates="reconciliation", cascade="all, delete-orphan")


class MatchedRecord(Base):
    __tablename__ = "matched_records"

    id = Column(Integer, primary_key=True, index=True)
    reconciliation_id = Column(Integer, ForeignKey("reconciliation.id"), nullable=False)
    key_value = Column(String, index=True)
    data = Column(JSON)

    reconciliation = relationship("Reconciliation", back_populates="matched_records")


class UpdatedRecord(Base):
    __tablename__ = "updated_records"

    id = Column(Integer, primary_key=True, index=True)
    reconciliation_id = Column(Integer, ForeignKey("reconciliation.id"), nullable=False)
    key_value = Column(String, index=True)
    old_data = Column(JSON)
    new_data = Column(JSON)
    changed_fields = Column(JSON)

    reconciliation = relationship("Reconciliation", back_populates="updated_records")


class InsertedRecord(Base):
    __tablename__ = "inserted_records"

    id = Column(Integer, primary_key=True, index=True)
    reconciliation_id = Column(Integer, ForeignKey("reconciliation.id"), nullable=False)
    key_value = Column(String, index=True)
    data = Column(JSON)

    reconciliation = relationship("Reconciliation", back_populates="inserted_records")


class DeletedRecord(Base):
    __tablename__ = "deleted_records"

    id = Column(Integer, primary_key=True, index=True)
    reconciliation_id = Column(Integer, ForeignKey("reconciliation.id"), nullable=False)
    key_value = Column(String, index=True)
    data = Column(JSON)

    reconciliation = relationship("Reconciliation", back_populates="deleted_records")


# ---------------------------------------------------------------------------
# Semantic AI layer
#
# This is purely additive: it never touches the reconciliation tables above.
# Each row is one AI-generated summary document (executive / business /
# technical / data_quality / recommendations / trend_analysis) for one
# completed comparison, plus its embedding for pgvector similarity search.
# ---------------------------------------------------------------------------

DOCUMENT_TYPES = (
    "executive_summary",
    "business_summary",
    "technical_summary",
    "data_quality_summary",
    "recommendations",
    "trend_analysis",
)


class AiSummary(Base):
    __tablename__ = "ai_summaries"

    id = Column(Integer, primary_key=True, index=True)

    # Metadata (as required: comparison, dataset, version, document type, timestamp)
    comparison_id = Column(Integer, ForeignKey("comparisons.id"), nullable=False, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    version_id = Column(Integer, ForeignKey("versions.id"), nullable=False)
    version_number = Column(Integer, nullable=False)
    document_type = Column(String, nullable=False, index=True)  # one of DOCUMENT_TYPES

    content = Column(Text, nullable=False)
    generation_meta = Column(JSON, default=dict)  # {model, source: "ollama"|"fallback_template", ...}

    embedding = Column(Vector(settings.EMBEDDING_DIM), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    comparison = relationship("Comparison")
    dataset = relationship("Dataset")
    version = relationship("DatasetVersion")

    __table_args__ = (
        Index("ix_ai_summaries_comparison_doctype", "comparison_id", "document_type"),
    )
