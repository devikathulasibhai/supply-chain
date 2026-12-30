import os
from pathlib import Path

from dotenv import load_dotenv

# apps/api/app/core/config.py -> repo root is four levels up.
REPO_ROOT = Path(__file__).resolve().parents[4]

# Read the repo-root .env (gitignored) into the environment. Variables already set
# in the real environment win, so a shell export or a deployment setting overrides it.
load_dotenv(REPO_ROOT / ".env", override=False)

DEFAULT_OPENAI_MODEL = "gpt-6-luna"


def database_path() -> Path:
    """SQLite file the API reads from. Override with DATABASE_PATH."""
    return Path(os.environ.get("DATABASE_PATH", REPO_ROOT / "data" / "olist.db"))


def openai_api_key() -> str | None:
    """Key for the OpenAI API, from OPENAI_API_KEY. None when unset or empty."""
    return os.environ.get("OPENAI_API_KEY") or None


def openai_model() -> str:
    """OpenAI model the backend uses. Set with OPENAI_MODEL."""
    return os.environ.get("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL


def olist_raw_dir() -> Path:
    """Folder holding the unzipped Kaggle Olist CSVs. Override with OLIST_RAW_DIR."""
    return Path(os.environ.get("OLIST_RAW_DIR", REPO_ROOT / "data" / "raw"))


# DR-06 (spec tasks/work/OV-04/DR-06/spec.md §6.3, §13 OQ-01, OQ-02).
DEFAULT_OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"


def openai_embedding_model() -> str:
    """Embedding model for the review index and its queries. Set with OPENAI_EMBEDDING_MODEL."""
    return os.environ.get("OPENAI_EMBEDDING_MODEL") or DEFAULT_OPENAI_EMBEDDING_MODEL


def review_index_path() -> Path:
    """The review index file, kept apart from the imported database. Override with REVIEW_INDEX_PATH."""
    return Path(os.environ.get("REVIEW_INDEX_PATH", REPO_ROOT / "data" / "review-index.db"))


# DR-07 (spec tasks/work/OV-04/DR-07/spec.md §6.3).
def decisions_db_path() -> Path:
    """The decision store, kept apart from the imported database. Override with DECISIONS_DB_PATH."""
    return Path(os.environ.get("DECISIONS_DB_PATH", REPO_ROOT / "data" / "decisions.db"))
