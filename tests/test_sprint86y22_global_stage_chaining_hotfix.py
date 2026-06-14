from pathlib import Path

import pytest


def test_source_contains_post_okx_chaining_priority():
    src = Path("src/meta_data_factory/sources/deribit/options_history.py").read_text(encoding="utf-8")
    okx = 'silver_merged_{sym}_{interval}_{date_token}_okx.parquet'
    bybit = 'silver_merged_{sym}_{interval}_{date_token}_bybit.parquet'
    assert src.count(okx) >= 2
    assert src.count(bybit) >= 2


def test_deribit_merge_consumes_post_okx_artifact(tmp_path):
    pytest.importorskip("pyarrow", reason="Parquet integration test requires pyarrow")
    import pandas as pd
    from meta_data_factory.sources.deribit.options_history import merge_deribit_options_history_simple_silver

    base_root = tmp_path / "data_silver_global"
    base_dir = base_root / "BTCUSDT" / "1h" / "2023" / "01"
    base_dir.mkdir(parents=True)
    base = pd.DataFrame({
        "timestamp": pd.to_datetime(["2023-01-01T01:00:00Z", "2023-01-01T02:00:00Z"], utc=True),
        "close": [100.0, 101.0],
        "okx_mark_price_close": [100.1, 101.1],
    })
    base.to_parquet(base_dir / "silver_merged_BTCUSDT_1h_2023-01_okx.parquet", index=False)

    opt_path = tmp_path / "silver_deribit_options_history_simple_BTC_1h_2023-01-01_2023-02-01_exclusive.parquet"
    opt = pd.DataFrame({
        "timestamp": pd.to_datetime(["2023-01-01T01:00:00Z", "2023-01-01T02:00:00Z"], utc=True),
        "bar_open_time": pd.to_datetime(["2023-01-01T00:00:00Z", "2023-01-01T01:00:00Z"], utc=True),
        "deribit_opt_hist_available_at": pd.to_datetime(["2023-01-01T01:00:00Z", "2023-01-01T02:00:00Z"], utc=True),
        "deribit_opt_hist_trade_count": [10, 20],
    })
    opt.to_parquet(opt_path, index=False)

    result = merge_deribit_options_history_simple_silver(
        symbol="BTCUSDT",
        interval="1h",
        date_token="2023-01",
        base_silver_root=base_root,
        options_silver_path=opt_path,
        output_root=tmp_path / "data_silver_global_deribit_advanced_flow",
        tolerance="0s",
        overwrite=True,
    )
    df = pd.read_parquet(result.output_path)
    assert "okx_mark_price_close" in df.columns
    assert "deribit_opt_hist_trade_count" in df.columns
    assert result.matched_rows == 2
    assert not [c for c in df.columns if c.endswith("_x") or c.endswith("_y")]


def test_deribit_merge_falls_back_to_unsuffixed_artifact(tmp_path):
    pytest.importorskip("pyarrow", reason="Parquet integration test requires pyarrow")
    import pandas as pd
    from meta_data_factory.sources.deribit.options_history import merge_deribit_options_history_simple_silver

    base_root = tmp_path / "data_silver_global"
    base_dir = base_root / "BTCUSDT" / "1h" / "2023" / "01"
    base_dir.mkdir(parents=True)
    pd.DataFrame({
        "timestamp": pd.to_datetime(["2023-01-01T01:00:00Z"], utc=True),
        "close": [100.0],
    }).to_parquet(base_dir / "silver_merged_BTCUSDT_1h_2023-01.parquet", index=False)

    opt_path = tmp_path / "opt.parquet"
    pd.DataFrame({
        "timestamp": pd.to_datetime(["2023-01-01T01:00:00Z"], utc=True),
        "deribit_opt_hist_available_at": pd.to_datetime(["2023-01-01T01:00:00Z"], utc=True),
        "deribit_opt_hist_oi": [123.0],
    }).to_parquet(opt_path, index=False)

    result = merge_deribit_options_history_simple_silver(
        symbol="BTCUSDT",
        interval="1h",
        date_token="2023-01",
        base_silver_root=base_root,
        options_silver_path=opt_path,
        output_root=tmp_path / "out",
        overwrite=True,
    )
    df = pd.read_parquet(result.output_path)
    assert "deribit_opt_hist_oi" in df.columns
