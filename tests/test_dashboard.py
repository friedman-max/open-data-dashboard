"""Tests for open-data-dashboard."""

from pathlib import Path
from unittest.mock import MagicMock
import pytest

from open_data_dashboard.analytics import (
    compute_district_summary,
    compute_monthly_profile,
    filter_dataset,
    generate_insights,
    load_dataset,
)
from open_data_dashboard.fetcher import fetch_and_cache


SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "karnataka_rainfall_sample.csv"


def test_load_and_filter_dataset():
    df = load_dataset(SAMPLE_CSV)
    assert len(df) == 40  # 8 districts * 5 years
    filtered = filter_dataset(df, districts=["Belagavi", "Ballari"], year_range=(2022, 2024))
    assert len(filtered) == 6
    assert set(filtered["District"]) == {"Belagavi", "Ballari"}


def test_summaries_and_plain_language_insights():
    df = load_dataset(SAMPLE_CSV)
    dist_summary = compute_district_summary(df)
    assert dist_summary.iloc[0]["District"] == "Dakshina Kannada"
    assert dist_summary.iloc[-1]["District"] == "Ballari"

    monthly = compute_monthly_profile(df)
    assert len(monthly) == 12
    assert monthly.loc[monthly["Mean_mm"].idxmax(), "Month"] == "Jul"

    insights = generate_insights(df)
    assert len(insights) == 4
    assert "Dakshina Kannada" in insights[0]
    assert "Ballari" in insights[1]


def test_invalid_dataset_raises_clear_error(tmp_path: Path):
    bad = tmp_path / "bad.csv"
    bad.write_text("foo,bar\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        load_dataset(bad)


def test_fetch_and_cache_ttl_live_mock_and_sample_fallback(tmp_path: Path):
    cache = tmp_path / "cache.csv"

    # First call without API key copies sample
    p1, src1 = fetch_and_cache(cache, SAMPLE_CSV)
    assert src1 == "sample"
    assert p1.is_file()

    # Immediate second call hits TTL cache
    _, src2 = fetch_and_cache(cache, SAMPLE_CSV, ttl_hours=24)
    assert src2 == "cache"

    # Force with mocked live data.gov.in response
    sess = MagicMock()
    resp = MagicMock(text=SAMPLE_CSV.read_text(encoding="utf-8"))
    resp.raise_for_status.return_value = None
    sess.get.return_value = resp
    _, src3 = fetch_and_cache(cache, SAMPLE_CSV, api_key="k", resource_id="rid", force=True, session=sess)
    assert src3 == "live"
    assert sess.get.call_count == 1
