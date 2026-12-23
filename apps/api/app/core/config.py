import os
from pathlib import Path

# apps/api/app/core/config.py -> repo root is four levels up.
REPO_ROOT = Path(__file__).resolve().parents[4]


def database_path() -> Path:
    """SQLite file the API reads from. Override with DATABASE_PATH."""
    return Path(os.environ.get("DATABASE_PATH", REPO_ROOT / "data" / "olist.db"))


def olist_raw_dir() -> Path:
    """Folder holding the unzipped Kaggle Olist CSVs. Override with OLIST_RAW_DIR."""
    return Path(os.environ.get("OLIST_RAW_DIR", REPO_ROOT / "data" / "raw"))
