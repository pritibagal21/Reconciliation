from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from app.services.eda import _detect_column_dtype


def clean_dataframe(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    actions: List[Dict[str, str]] = []
    columns_cleaned: List[str] = []
    rows_before = len(df)

    cleaned = df.copy()

    # 1. Trim whitespace on all object/string columns
    for col in cleaned.columns:
        if cleaned[col].dtype == object:
            before_sample = cleaned[col].copy()
            cleaned[col] = cleaned[col].apply(
                lambda x: x.strip() if isinstance(x, str) else x
            )
            if not before_sample.equals(cleaned[col]):
                columns_cleaned.append(col)
    actions.append({"action": "trim_whitespace", "detail": "Stripped leading/trailing whitespace from all text columns"})

    # Replace empty strings with NaN so missing-value handling is consistent
    cleaned = cleaned.replace(r"^\s*$", np.nan, regex=True)

    # Detect per-column dtype for targeted cleaning
    detected_types = {col: _detect_column_dtype(cleaned[col]) for col in cleaned.columns}

    # 2. Standardize dates -> ISO 8601 (YYYY-MM-DD)
    date_cols = [c for c, t in detected_types.items() if t == "date"]
    for col in date_cols:
        try:
            parsed = pd.to_datetime(cleaned[col], errors="coerce")
            cleaned[col] = parsed.dt.strftime("%Y-%m-%d")
            columns_cleaned.append(col)
        except Exception:
            pass
    if date_cols:
        actions.append({"action": "standardize_dates", "detail": f"Converted columns to YYYY-MM-DD: {', '.join(date_cols)}"})

    # 3. Normalize strings -> collapse internal whitespace
    string_cols = [c for c, t in detected_types.items() if t == "string"]
    for col in string_cols:
        cleaned[col] = cleaned[col].apply(
            lambda x: " ".join(x.split()) if isinstance(x, str) else x
        )
        columns_cleaned.append(col)
    if string_cols:
        actions.append({"action": "normalize_strings", "detail": f"Collapsed repeated whitespace in: {', '.join(string_cols)}"})

    # 4. Convert numeric columns to proper numeric type
    numeric_cols = [c for c, t in detected_types.items() if t in ("integer", "float")]
    for col in numeric_cols:
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")
        if detected_types[col] == "integer":
            # Keep as nullable float representation on disk but round to whole numbers
            cleaned[col] = cleaned[col].round(0)
        columns_cleaned.append(col)
    if numeric_cols:
        actions.append({"action": "convert_numeric", "detail": f"Converted to numeric dtype: {', '.join(numeric_cols)}"})

    # 5. Handle missing values
    fill_summary = []
    for col in cleaned.columns:
        missing_before = int(cleaned[col].isna().sum())
        if missing_before == 0:
            continue
        col_type = detected_types.get(col, "string")
        if col_type in ("integer", "float"):
            median_val = cleaned[col].median()
            cleaned[col] = cleaned[col].fillna(median_val)
            fill_summary.append(f"{col} (median={median_val})")
        elif col_type == "date":
            cleaned[col] = cleaned[col].fillna("Unknown")
            fill_summary.append(f"{col} (Unknown)")
        elif col_type == "boolean":
            mode_val = cleaned[col].mode(dropna=True)
            fill_val = mode_val.iloc[0] if len(mode_val) else "Unknown"
            cleaned[col] = cleaned[col].fillna(fill_val)
            fill_summary.append(f"{col} (mode={fill_val})")
        else:
            cleaned[col] = cleaned[col].fillna("Unknown")
            fill_summary.append(f"{col} (Unknown)")
        columns_cleaned.append(col)
    if fill_summary:
        actions.append({"action": "handle_missing_values", "detail": "; ".join(fill_summary)})

    # 6. Remove duplicate rows
    duplicate_count = int(cleaned.duplicated().sum())
    if duplicate_count > 0:
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)
    actions.append({"action": "remove_duplicates", "detail": f"Removed {duplicate_count} duplicate row(s)"})

    rows_after = len(cleaned)

    log = {
        "actions": actions,
        "rows_before": rows_before,
        "rows_after": rows_after,
        "columns_cleaned": sorted(set(columns_cleaned)),
    }
    return cleaned, log
