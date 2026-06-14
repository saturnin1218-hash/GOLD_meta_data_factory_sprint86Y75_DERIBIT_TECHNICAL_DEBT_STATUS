from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.normalization.dbnomics_silver import merge_dbnomics_to_silver


def _require_parquet_engine():
    pytest.importorskip("pyarrow")


def _write_base(root: Path) -> None:
    p = root / "BTCUSDT" / "1h" / "2024" / "01"
    p.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({
        "bar_open_time": pd.date_range("2024-01-01", periods=3, freq="h", tz="UTC"),
        "close": [1.0, 2.0, 3.0],
    }).to_parquet(p / "silver_merged_BTCUSDT_1h_2024-01_okx.parquet", index=False)


def test_explicit_dbnomics_factor_file_overrides_legacy_root(tmp_path: Path):
    _require_parquet_engine()
    base_root = tmp_path / "base"
    _write_base(base_root)

    produced = tmp_path / "data_silver_dbnomics" / "silver_dbnomics_factors_2024-01-01_2024-02-01.parquet"
    produced.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({
        "dbnomics_available_at": pd.to_datetime(["2023-12-31T00:00:00Z"], utc=True),
        "dbnomics_macro_score": [42.0],
    }).to_parquet(produced, index=False)

    res = merge_dbnomics_to_silver(
        symbol="BTCUSDT",
        interval="1h",
        date_token="2024-01",
        base_silver_root=base_root,
        dbnomics_root=tmp_path / "legacy_wrong_root",
        output_root=tmp_path / "out",
        start="2024-01-01",
        end="2024-02-01",
        factor_file=produced,
        required=True,
        overwrite=True,
    )
    assert res.status == "ok"
    assert res.input_path == str(produced)
    out = pd.read_parquet(res.output_path)
    assert "dbnomics_macro_score" in out.columns
    assert out["dbnomics_macro_score"].notna().all()


def test_existing_factor_file_with_no_pit_rows_gets_precise_message(tmp_path: Path):
    _require_parquet_engine()
    base_root = tmp_path / "base"
    _write_base(base_root)

    produced = tmp_path / "data_silver_dbnomics" / "silver_dbnomics_factors_2024-01-01_2024-02-01.parquet"
    produced.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({
        "dbnomics_available_at": pd.to_datetime(["2024-03-15T00:00:00Z"], utc=True),
        "dbnomics_macro_score": [42.0],
    }).to_parquet(produced, index=False)

    res = merge_dbnomics_to_silver(
        symbol="BTCUSDT",
        interval="1h",
        date_token="2024-01",
        base_silver_root=base_root,
        dbnomics_root=produced.parent,
        output_root=tmp_path / "out",
        start="2024-01-01",
        end="2024-02-01",
        factor_file=produced,
        required=True,
        overwrite=True,
    )
    assert res.status == "error"
    assert "dbnomics_factor_file_loaded_but_no_pit_rows" in (res.message or "")
