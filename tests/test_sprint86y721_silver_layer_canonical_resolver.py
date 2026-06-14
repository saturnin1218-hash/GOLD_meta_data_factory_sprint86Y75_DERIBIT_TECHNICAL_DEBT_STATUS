from pathlib import Path

from meta_data_factory.normalization.bybit_silver import _base_silver_path as bybit_base_silver_path
from meta_data_factory.normalization.okx_silver import _base_silver_path as okx_base_silver_path


def test_bybit_resolves_yfinance_enriched_partition(tmp_path: Path):
    root = tmp_path / "data_silver_all"
    p = root / "BTCUSDT" / "1h" / "2024" / "01" / "silver_yfinance_merged_BTCUSDT_1h_2024-01.parquet"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"stub")

    resolved = bybit_base_silver_path(root, "BTCUSDT", "1h", "2024-01")

    assert resolved == p


def test_bybit_prefers_yfinance_over_raw_binance_partition(tmp_path: Path):
    root = tmp_path / "data_silver_all"
    month_dir = root / "BTCUSDT" / "1h" / "2024" / "01"
    month_dir.mkdir(parents=True)
    raw = month_dir / "silver_merged_BTCUSDT_1h_2024-01.parquet"
    yf = month_dir / "silver_yfinance_merged_BTCUSDT_1h_2024-01.parquet"
    raw.write_bytes(b"raw")
    yf.write_bytes(b"yf")

    resolved = bybit_base_silver_path(root, "BTCUSDT", "1h", "2024-01")

    assert resolved == yf


def test_okx_resolves_bybit_partitioned_artifact(tmp_path: Path):
    root = tmp_path / "data_silver_global_bybit"
    p = root / "BTCUSDT" / "1h" / "2024" / "01" / "silver_merged_BTCUSDT_1h_2024-01_bybit.parquet"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"stub")

    resolved = okx_base_silver_path(root, "BTCUSDT", "1h", "2024-01")

    assert resolved == p
