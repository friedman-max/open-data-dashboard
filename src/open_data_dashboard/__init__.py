"""open-data-dashboard package."""

from .analytics import (
    MONTH_COLS,
    compute_district_summary,
    compute_monthly_profile,
    filter_dataset,
    generate_insights,
    load_dataset,
)
from .fetcher import fetch_and_cache

__all__ = [
    "MONTH_COLS",
    "compute_district_summary",
    "compute_monthly_profile",
    "fetch_and_cache",
    "filter_dataset",
    "generate_insights",
    "load_dataset",
]
