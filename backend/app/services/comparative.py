from typing import Any, Dict


def generate_comparative_report(source_eda: Dict[str, Any], target_eda: Dict[str, Any]) -> Dict[str, Any]:
    source_cols = set(source_eda["dtypes"].keys())
    target_cols = set(target_eda["dtypes"].keys())

    added_columns = sorted(target_cols - source_cols)
    removed_columns = sorted(source_cols - target_cols)
    common_columns = sorted(source_cols & target_cols)

    type_changed = []
    for col in common_columns:
        if source_eda["dtypes"][col] != target_eda["dtypes"][col]:
            type_changed.append({
                "column": col,
                "source_type": source_eda["dtypes"][col],
                "target_type": target_eda["dtypes"][col],
            })

    missing_value_diff = {}
    for col in common_columns:
        src_missing = source_eda["missing_values"].get(col, 0)
        tgt_missing = target_eda["missing_values"].get(col, 0)
        missing_value_diff[col] = tgt_missing - src_missing
    for col in added_columns:
        missing_value_diff[col] = target_eda["missing_values"].get(col, 0)
    for col in removed_columns:
        missing_value_diff[col] = -source_eda["missing_values"].get(col, 0)

    row_diff = target_eda["rows"] - source_eda["rows"]
    column_diff = target_eda["columns"] - source_eda["columns"]
    duplicate_diff = target_eda["duplicate_rows"] - source_eda["duplicate_rows"]
    quality_diff = round(target_eda["quality_score"] - source_eda["quality_score"], 2)

    return {
        "row_diff": row_diff,
        "column_diff": column_diff,
        "missing_value_diff": missing_value_diff,
        "duplicate_diff": duplicate_diff,
        "schema_diff": {
            "added_columns": added_columns,
            "removed_columns": removed_columns,
            "type_changed": type_changed,
            "common_columns": common_columns,
        },
        "quality_diff": quality_diff,
        "source_quality": source_eda["quality_score"],
        "target_quality": target_eda["quality_score"],
    }
