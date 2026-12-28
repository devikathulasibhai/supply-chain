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
