import os
import re
from dataclasses import dataclass, fields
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
    """The review documents folder (RAG), kept apart from the imported database. Override with REVIEW_INDEX_PATH."""
    return Path(os.environ.get("REVIEW_INDEX_PATH", REPO_ROOT / "data" / "review-documents"))


# DR-07 (spec tasks/work/OV-04/DR-07/spec.md §6.3).
def decisions_db_path() -> Path:
    """The decision store, kept apart from the imported database. Override with DECISIONS_DB_PATH."""
    return Path(os.environ.get("DECISIONS_DB_PATH", REPO_ROOT / "data" / "decisions.db"))


# DR-07 v0.10 (spec tasks/work/OV-04/DR-07/spec.md §4, §6.3, §9): the Weaviate Cloud collection
# searched by the complaint lookup. Missing or unusable settings mean "not configured": the
# lookup then answers "Not available" (BR96).
DEFAULT_WEAVIATE_COLLECTION = "DeliveryComplaintReviews"
_COLLECTION_NAME = re.compile(r"[A-Z][A-Za-z0-9]*")


def weaviate_url() -> str | None:
    """The cluster's REST URL, from WEAVIATE_URL, without a trailing slash.

    None when unset, empty or not an https:// URL: the API key is only ever sent over HTTPS.
    """
    url = (os.environ.get("WEAVIATE_URL") or "").strip()
    if not url.lower().startswith("https://") or len(url) <= len("https://"):
        return None
    return url.rstrip("/")


def weaviate_api_key() -> str | None:
    """The cluster's API key, from WEAVIATE_API_KEY. None when unset or empty."""
    return (os.environ.get("WEAVIATE_API_KEY") or "").strip() or None


def weaviate_collection() -> str | None:
    """The collection name, from WEAVIATE_COLLECTION (default DeliveryComplaintReviews).

    None when the name is not letters and digits starting with a capital, so a name that
    could change the GraphQL query is never used.
    """
    name = (os.environ.get("WEAVIATE_COLLECTION") or "").strip() or DEFAULT_WEAVIATE_COLLECTION
    return name if _COLLECTION_NAME.fullmatch(name) else None


# Inventory (feature 3.3): every limit the stock statuses and suggestions use, in one place.
# Each can be overridden with INVENTORY_<NAME> in the environment, e.g. INVENTORY_OVERSTOCK_DAYS=120.
# docs/inventory-assumptions.md explains each one.
@dataclass(frozen=True)
class InventoryLimits:
    cover_days: int = 30  # the quantity covers the lead time plus this many days of demand
    lookahead_days: int = 30  # Future risk: stock falls below the reorder point within this many days
    overstock_days: int = 90  # Overstocked: more than this many days of stock left
    safety_factor: float = 1.65  # safety stock = factor x spread x sqrt(lead time): about 95%
    spread_days: int = 28  # the days of sales the spread (standard deviation) is taken over
    min_history_days: int = 28  # fewer recorded days before the data date: no demand history
    min_lead_days: int = 2  # the lead time is kept between these two
    max_lead_days: int = 14
    order_soon_days: int = 7  # "this week": Order soon with an order-by date within this many days
    page_size: int = 25  # positions per page of the inventory list


def inventory_limits() -> InventoryLimits:
    """The inventory limits, with any valid INVENTORY_<NAME> override from the environment."""
    values = {}
    for item in fields(InventoryLimits):
        raw = (os.environ.get(f"INVENTORY_{item.name.upper()}") or "").strip()
        if not raw:
            continue
        try:
            value = float(raw) if item.type in (float, "float") else int(raw)
        except ValueError:
            continue
        if value > 0:
            values[item.name] = value
    limits = InventoryLimits(**values)
    if limits.min_lead_days > limits.max_lead_days:
        return InventoryLimits()
    return limits
