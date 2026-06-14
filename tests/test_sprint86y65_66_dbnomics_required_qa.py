from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.normalization.dbnomics_silver import (
    canonical_dbnomics_factor_path,
    merge_dbnomics_to_silver,
    qa_dbnomics_merged_silver,
)


def _require_parquet_engine():
    pytest.importorskip("pyarrow")


def _base_path(root: Path, symbol: str = "BTCUSDT", interval: str = "1h", date_token: str = "2024-01", suffix: str = "okx") -> Path:
    out = root / symbol / interval / "2024" / "01" / f"silver_merged_{symbol}_{interval}_{date_token}_{suffix}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def test_canonical_dbnomics_factor_path():
    assert canonical_dbnomics_factor_path("data_silver_dbnomics", start="2020-01-01", end="2026-01-01").as_posix().endswith(
        "data_silver_dbnomics/silver_dbnomics_factors_2020-01-01_2026-01-01.parquet"
    )


def test_required_merge_fails_when_canonical_file_missing(tmp_path: Path):
    _require_parquet_engine()
    base_root = tmp_path / "base"
    src = _base_path(base_root)
    pd.DataFrame({
        "bar_open_time": pd.date_range("2024-01-01", periods=3, freq="h", tz="UTC"),
        "close": [1.0, 2.0, 3.0],
    }).to_parquet(src, index=False)

    res = merge_dbnomics_to_silver(
        symbol="BTCUSDT",
        interval="1h",
        date_token="2024-01",
        base_silver_root=base_root,
        dbnomics_root=tmp_path / "missing_dbnomics",
        output_root=tmp_path / "out",
        start="2024-01-01",
        end="2024-02-01",
        required=True,
    )
    assert res.status == "error"
    assert "canonical_dbnomics_factor_file_missing" in (res.message or "")


def test_merge_qa_detects_future_leakage(tmp_path: Path):
    _require_parquet_engine()
    p = tmp_path / "merged.parquet"
    pd.DataFrame({
        "bar_open_time": pd.to_datetime(["2024-01-01T00:00:00Z", "2024-01-01T01:00:00Z"]),
        "dbnomics_available_at": pd.to_datetime(["2023-12-31T00:00:00Z", "2024-01-02T00:00:00Z"]),
        "dbnomics_test": [1.0, 2.0],
    }).to_parquet(p, index=False)
    report = qa_dbnomics_merged_silver(input_path=p)
    assert report["status"] == "error"
    assert report["future_leakage_count"] == 1
