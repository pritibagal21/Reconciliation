import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

ID_PATTERN = re.compile(r"(?i)^(id|.*_id|.*id)$")


def _values_equal(a: Any, b: Any) -> bool:
    a_na = pd.isna(a)
    b_na = pd.isna(b)
    if a_na and b_na:
        return True
    if a_na != b_na:
        return False
    return str(a).strip() == str(b).strip()


def detect_key_column(source_df: pd.DataFrame, target_df: pd.DataFrame) -> Tuple[Optional[str], str]:
    common_cols = [c for c in source_df.columns if c in target_df.columns]
    candidates = [c for c in common_cols if ID_PATTERN.match(c)]
    candidates.sort(key=lambda c: (c.lower() != "id", len(c)))

    for c in candidates:
        s_series = source_df[c]
        t_series = target_df[c]
        if (
            s_series.notna().all()
            and t_series.notna().all()
            and s_series.is_unique
            and t_series.is_unique
        ):
            return c, "detected_id"

    return None, "composite_hash"


def _row_to_dict(row: pd.Series) -> Dict[str, Any]:
    out = {}
    for k, v in row.items():
        if pd.isna(v):
            out[k] = None
        elif hasattr(v, "item"):
            out[k] = v.item()
        else:
            out[k] = v
    return out


def reconcile(source_df: pd.DataFrame, target_df: pd.DataFrame) -> Dict[str, Any]:
    key_col, strategy = detect_key_column(source_df, target_df)
    common_cols = [c for c in source_df.columns if c in target_df.columns]

    matched: List[Dict[str, Any]] = []
    updated: List[Dict[str, Any]] = []
    inserted: List[Dict[str, Any]] = []
    deleted: List[Dict[str, Any]] = []
    changed_columns_set = set()

    if strategy == "detected_id":
        source_idx = source_df.set_index(key_col, drop=False)
        target_idx = target_df.set_index(key_col, drop=False)
        source_keys = set(source_idx.index)
        target_keys = set(target_idx.index)

        for k in source_keys & target_keys:
            srow = source_idx.loc[k]
            trow = target_idx.loc[k]
            changed_fields = []
            for c in common_cols:
                if not _values_equal(srow[c], trow[c]):
                    changed_fields.append(c)
            if changed_fields:
                updated.append({
                    "key_value": str(k),
                    "old_data": _row_to_dict(srow),
                    "new_data": _row_to_dict(trow),
                    "changed_fields": changed_fields,
                })
                changed_columns_set.update(changed_fields)
            else:
                matched.append({"key_value": str(k), "data": _row_to_dict(trow)})

        for k in target_keys - source_keys:
            inserted.append({"key_value": str(k), "data": _row_to_dict(target_idx.loc[k])})

        for k in source_keys - target_keys:
            deleted.append({"key_value": str(k), "data": _row_to_dict(source_idx.loc[k])})

    else:
        # Fallback: composite hash of all common columns. Cannot detect
        # column-level updates in this mode since there is no stable key;
        # a changed row shows up as one delete + one insert.
        def _hash_row(row):
            return "||".join(str(row[c]) for c in common_cols)

        source_hashes = source_df[common_cols].apply(_hash_row, axis=1)
        target_hashes = target_df[common_cols].apply(_hash_row, axis=1)

        source_counts = source_hashes.value_counts().to_dict()
        target_counts = target_hashes.value_counts().to_dict()

        all_hashes = set(source_counts) | set(target_counts)
        source_rows_by_hash = {h: source_df[source_hashes == h] for h in source_counts}
        target_rows_by_hash = {h: target_df[target_hashes == h] for h in target_counts}

        for h in all_hashes:
            s_count = source_counts.get(h, 0)
            t_count = target_counts.get(h, 0)
            common = min(s_count, t_count)
            for i in range(common):
                row = target_rows_by_hash[h].iloc[i]
                matched.append({"key_value": h[:64], "data": _row_to_dict(row)})
            if t_count > s_count:
                for i in range(common, t_count):
                    row = target_rows_by_hash[h].iloc[i]
                    inserted.append({"key_value": h[:64], "data": _row_to_dict(row)})
            if s_count > t_count:
                for i in range(common, s_count):
                    row = source_rows_by_hash[h].iloc[i]
                    deleted.append({"key_value": h[:64], "data": _row_to_dict(row)})

    return {
        "key_column": key_col,
        "key_strategy": strategy,
        "matched_count": len(matched),
        "updated_count": len(updated),
        "inserted_count": len(inserted),
        "deleted_count": len(deleted),
        "changed_columns": sorted(changed_columns_set),
        "matched": matched,
        "updated": updated,
        "inserted": inserted,
        "deleted": deleted,
    }
