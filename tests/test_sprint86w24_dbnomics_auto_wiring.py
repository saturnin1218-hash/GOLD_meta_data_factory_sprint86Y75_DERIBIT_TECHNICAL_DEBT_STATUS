from pathlib import Path
import pandas as pd
import pytest

from meta_data_factory.normalization.dbnomics_silver import merge_dbnomics_to_silver


def _require_parquet_engine():
    pytest.importorskip("pyarrow")


def test_dbnomics_merge_adds_prefixed_columns_without_xy(tmp_path: Path):
    _require_parquet_engine()
    base_root = tmp_path / "base"
    sym = "BTCUSDT"
    p = base_root / sym / "1h" / "2024" / "01"
    p.mkdir(parents=True)
    base = pd.DataFrame({
        "bar_open_time": pd.date_range("2024-01-01", periods=3, freq="h", tz="UTC"),
        "close": [1.0, 2.0, 3.0],
    })
    base.to_parquet(p / "silver_merged_BTCUSDT_1h_2024-01_okx.parquet", index=False)

    db_root = tmp_path / "dbnomics"
    db_root.mkdir()
    pd.DataFrame({
        "date": pd.to_datetime(["2023-12-31", "2024-01-01"], utc=True),
        "btc_clean_regime_score": [0.1, 0.2],
    }).to_parquet(db_root / "dbnomics_macro_factor.parquet", index=False)

    out_root = tmp_path / "out"
    r = merge_dbnomics_to_silver(
        symbol=sym,
        interval="1h",
        date_token="2024-01",
        base_silver_root=base_root,
        dbnomics_root=db_root,
        output_root=out_root,
        start="2024-01-01",
        end="2024-02-01",
        overwrite=True,
        allow_discovery_fallback=True,
    )
    assert r.status == "ok"
    out = pd.read_parquet(r.output_path)
    assert "dbnomics_btc_clean_regime_score" in out.columns
    assert not [c for c in out.columns if c.endswith("_x") or c.endswith("_y")]
