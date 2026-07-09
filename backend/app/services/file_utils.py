import os
import uuid

import pandas as pd

from app.config import settings


def save_upload_file(file_bytes: bytes, original_filename: str) -> tuple[str, str]:
    """Persist uploaded bytes to disk. Returns (stored_filename, file_type)."""
    ext = original_filename.rsplit(".", 1)[-1].lower()
    if ext not in ("csv", "xlsx"):
        raise ValueError("Only .csv and .xlsx files are supported")

    stored_filename = f"{uuid.uuid4().hex}_{original_filename}"
    path = os.path.join(settings.STORAGE_DIR, stored_filename)
    with open(path, "wb") as f:
        f.write(file_bytes)
    return stored_filename, ext


def load_dataframe(stored_filename: str, file_type: str) -> pd.DataFrame:
    path = os.path.join(settings.STORAGE_DIR, stored_filename)
    if file_type == "csv":
        df = pd.read_csv(path, dtype=str, keep_default_na=True)
    else:
        df = pd.read_excel(path, dtype=str)
    # Normalize column names (strip whitespace) but keep original case
    df.columns = [str(c).strip() for c in df.columns]
    return df


def save_dataframe(df: pd.DataFrame, stored_filename: str, file_type: str) -> None:
    """Overwrite the stored file with a cleaned version (used after cleaning)."""
    path = os.path.join(settings.STORAGE_DIR, stored_filename)
    if file_type == "csv":
        df.to_csv(path, index=False)
    else:
        df.to_excel(path, index=False)
