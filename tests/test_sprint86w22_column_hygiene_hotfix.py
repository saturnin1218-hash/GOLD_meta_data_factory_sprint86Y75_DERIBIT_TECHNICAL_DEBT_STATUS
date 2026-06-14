from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.sources.deribit.options_history import (
    DeribitOptionsHistoryError,
    _clean_deribit_options_merged_schema,
    merge_deribit_options_history_simple_silver,
)


def _write_base(root: Path) -> Path:
    out = root / "BTCUSDT" / "1h" / "2024" / "01" / "silver_merged_BTCUSDT_1h_2024-01.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(
        {
            "symbol": ["BTCUSDT", "BTCUSDT"],
            "timestamp": pd.to_datetime(["2024-01-01 00:59:59.999Z", "2024-01-01 01:59:59.999Z"]),
            "bar_open_time": pd.to_datetime(["2024-01-01 00:00:00Z", "2024-01-01 01:00:00Z"]),
            "close": [43000.0, 43100.0],
        }
    )
    df.to_parquet(out, index=False)
    return out


def test_86w22_simple_deribit_merge_prefixes_temporal_columns(tmp_path: Path) -> None:
    pytest.importorskip("pyarrow")
    base_root = tmp_path / "data_silver"
    _write_base(base_root)
    opt_path = tmp_path / "silver_options.parquet"
    opt = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(["2024-01-01 01:00:00Z", "2024-01-01 02:00:00Z"]),
            "bar_open_time": pd.to_datetime(["2024-01-01 00:00:00Z", "2024-01-01 01:00:00Z"]),
            "deribit_opt_hist_available_at": pd.to_datetime(["2024-01-01 01:00:00Z", "2024-01-01 02:00:00Z"]),
            "deribit_opt_hist_trade_count": [3, 4],
            "deribit_opt_hist_block_trade_ratio": [0.25, 0.50],
        }
    )
    opt.to_parquet(opt_path, index=False)

    result = merge_deribit_options_history_simple_silver(
        symbol="BTCUSDT",
        interval="1h",
        date_token="2024-01",
        base_silver_root=base_root,
        options_silver_path=opt_path,
        output_root=tmp_path / "out",
        tolerance="0s",
        overwrite=True,
    )

    merged = pd.read_parquet(result.output_path)
    assert not [c for c in merged.columns if c.endswith("_x") or c.endswith("_y")]
    assert "bar_open_time" in merged.columns
    assert "deribit_opt_hist_bar_open_time" in merged.columns
    assert "bar_open_time_x" not in merged.columns
    assert "bar_open_time_y" not in merged.columns

    meta = json.loads(Path(result.manifest_path).read_text(encoding="utf-8"))
    assert meta["column_hygiene"]["policy_version"] == "sprint86W_2_2_column_hygiene_hotfix"
    assert meta["column_hygiene"]["forbidden_suffix_column_count"] == 0


def test_86w22_column_hygiene_fails_on_unknown_suffix() -> None:
    df = pd.DataFrame({"timestamp": [1], "mystery_x": [2]})
    with pytest.raises(DeribitOptionsHistoryError, match="suffixées _x/_y"):
        _clean_deribit_options_merged_schema(df)
