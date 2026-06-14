from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.cli import _run_deribit_advanced_flow_global_stage


def test_sprint86y2_deribit_post_okx_stage_writes_effective_alias(tmp_path: Path) -> None:
    pytest.importorskip("pyarrow")
    symbol = "BTCUSDT"
    interval = "1h"
    date_token = "2023-01"
    base_root = tmp_path / "data_silver_global"
    deribit_root = tmp_path / "data_silver_deribit_options_history"
    out_root = tmp_path / "data_silver_global_deribit_advanced_flow"

    base_dir = base_root / symbol / interval / "2023" / "01"
    base_dir.mkdir(parents=True)
    base = pd.DataFrame(
        {
            "bar_open_time": pd.to_datetime(["2023-01-01T00:00:00Z", "2023-01-01T01:00:00Z"]),
            "timestamp": pd.to_datetime(["2023-01-01T00:59:59.999Z", "2023-01-01T01:59:59.999Z"]),
            "close": [16500.0, 16600.0],
        }
    )
    base.to_parquet(base_dir / f"silver_merged_{symbol}_{interval}_{date_token}_okx.parquet", index=False)

    opt_dir = deribit_root / "BTC" / interval / "2023-01-01_2023-02-01_exclusive"
    opt_dir.mkdir(parents=True)
    opt = pd.DataFrame(
        {
            "bar_open_time": pd.to_datetime(["2023-01-01T00:00:00Z", "2023-01-01T01:00:00Z"]),
            "timestamp": pd.to_datetime(["2023-01-01T01:00:00Z", "2023-01-01T02:00:00Z"]),
            "deribit_opt_hist_available_at": pd.to_datetime(["2023-01-01T01:00:00Z", "2023-01-01T02:00:00Z"]),
            "deribit_opt_hist_source_timestamp": pd.to_datetime(["2023-01-01T00:30:00Z", "2023-01-01T01:30:00Z"]),
            "deribit_opt_hist_trade_count": [10, 12],
            "deribit_opt_hist_iv_p90": [0.55, 0.57],
        }
    )
    opt.to_parquet(
        opt_dir / "silver_deribit_options_history_simple_BTC_1h_2023-01-01_2023-02-01_exclusive.parquet",
        index=False,
    )

    args = argparse.Namespace(
        symbol=symbol,
        currency="BTC",
        interval=interval,
        include_deribit_advanced_flow=True,
        deribit_advanced_flow_mode="optional",
        deribit_history_simple_root=str(deribit_root),
        deribit_advanced_output_root=str(out_root),
        deribit_advanced_tolerance="0s",
        overwrite=True,
    )

    effective_root, results = _run_deribit_advanced_flow_global_stage(
        args, base_silver_root=str(base_root), date_tokens=[date_token]
    )

    assert effective_root == str(out_root)
    assert results[0]["status"] == "ok"
    alias = Path(results[0]["alias_output_path"])
    assert alias.exists()
    merged = pd.read_parquet(alias)
    assert "deribit_opt_hist_trade_count" in merged.columns
    assert int(merged["deribit_opt_hist_trade_count"].sum()) == 22
    assert not [c for c in merged.columns if c.endswith("_x") or c.endswith("_y")]
