import re
from typing import Any, Dict

import pandas as pd
import numpy as np

DATE_PATTERNS = [
    r"^\d{4}-\d{2}-\d{2}$",
    r"^\d{2}/\d{2}/\d{4}$",
    r"^\d{2}-\d{2}-\d{4}$",
    r"^\d{4}/\d{2}/\d{2}$",
    r"^\d{2}/\d{2}/\d{2}$",
]


def _detect_column_dtype(series: pd.Series) -> str:
    non_null = series.dropna()
    non_null = non_null[non_null.astype(str).str.strip() != ""]
    if len(non_null) == 0:
        return "empty"

    sample = non_null.astype(str).str.strip()

    # Boolean
    lowered = sample.str.lower()
    if lowered.isin(["true", "false", "yes", "no", "0", "1"]).all():
        unique_vals = set(lowered.unique())
        if unique_vals.issubset({"true", "false"}) or unique_vals.issubset({"yes", "no"}):
            return "boolean"

    # Numeric
    numeric_converted = pd.to_numeric(sample, errors="coerce")
    if numeric_converted.notna().mean() > 0.95:
        if (numeric_converted.dropna() % 1 == 0).all():
            return "integer"
        return "float"

    # Date
    date_like = sample.apply(lambda x: any(re.match(p, x) for p in DATE_PATTERNS))
    if date_like.mean() > 0.8:
        return "date"
    try:
        parsed = pd.to_datetime(sample, errors="coerce")
        if parsed.notna().mean() > 0.9:
            return "date"
    except Exception:
        pass

    return "string"


def compute_quality_score(rows: int, columns: int, missing_total: int, duplicate_rows: int) -> float:
    if rows == 0 or columns == 0:
        return 0.0
    total_cells = rows * columns
    completeness = 1 - (missing_total / total_cells) if total_cells else 1
    uniqueness = 1 - (duplicate_rows / rows) if rows else 1
    completeness = max(0.0, min(1.0, completeness))
    uniqueness = max(0.0, min(1.0, uniqueness))
    score = (completeness * 0.65 + uniqueness * 0.35) * 100
    return round(score, 2)


def generate_eda_report(df: pd.DataFrame) -> Dict[str, Any]:
    rows, columns = df.shape

    dtypes: Dict[str, str] = {}
    column_stats: Dict[str, Any] = {}
    missing_values: Dict[str, int] = {}

    for col in df.columns:
        series = df[col]
        cleaned_series = series.replace(r"^\s*$", np.nan, regex=True) if series.dtype == object else series
        missing_count = int(cleaned_series.isna().sum())
        missing_values[col] = missing_count

        detected = _detect_column_dtype(series)
        dtypes[col] = detected

        non_null = cleaned_series.dropna()
        column_stats[col] = {
            "dtype": detected,
            "non_null_count": int(len(non_null)),
            "unique_count": int(non_null.astype(str).nunique()),
            "missing_count": missing_count,
            "missing_pct": round((missing_count / rows) * 100, 2) if rows else 0.0,
        }

        if detected in ("integer", "float") and len(non_null) > 0:
            numeric_vals = pd.to_numeric(non_null, errors="coerce").dropna()
            if len(numeric_vals) > 0:
                column_stats[col]["min"] = float(numeric_vals.min())
                column_stats[col]["max"] = float(numeric_vals.max())
                column_stats[col]["mean"] = round(float(numeric_vals.mean()), 4)

    missing_total = int(sum(missing_values.values()))
    duplicate_rows = int(df.duplicated().sum())
    memory_usage_bytes = int(df.memory_usage(deep=True).sum())
    quality_score = compute_quality_score(rows, columns, missing_total, duplicate_rows)

    return {
        "rows": rows,
        "columns": columns,
        "dtypes": dtypes,
        "missing_values": missing_values,
        "missing_total": missing_total,
        "duplicate_rows": duplicate_rows,
        "memory_usage_bytes": memory_usage_bytes,
        "quality_score": quality_score,
        "column_stats": column_stats,
    }
