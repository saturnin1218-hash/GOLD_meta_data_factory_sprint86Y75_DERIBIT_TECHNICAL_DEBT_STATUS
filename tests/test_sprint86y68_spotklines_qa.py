from __future__ import annotations

import zipfile
from pathlib import Path

from meta_data_factory.sources.binance.adapter import adapt_binance_dataframe
from meta_data_factory.sources.binance.parser import parse_binance_vision_zip
from meta_data_factory.sources.binance.raw_qa import run_binance_raw_qa


def _write_zip(path: Path, members: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name, payload in members.items():
            zf.writestr(name, payload)


def test_spotklines_epoch_ms_strings_are_postprocessed_adapted_and_qa_pass(tmp_path: Path) -> None:
    zip_path = tmp_path / "BTCUSDT-1h-2024-01-01.zip"
    payload = (
        b"1704067200000,42314.00,42603.20,42289.60,42503.50,9150.123,"
        b"1704070799999,388145012.12345,88278,4687.976,199033806.82405,0\n"
        b"1704070800000,42503.50,42600.00,42400.00,42550.00,8123.456,"
        b"1704074399999,345001234.12345,77777,4000.123,170000000.00000,0\n"
    )
    _write_zip(zip_path, {"BTCUSDT-1h-2024-01-01.csv": payload})

    parsed = parse_binance_vision_zip(zip_path, dataset="spotKlines", symbol="BTCUSDT", interval="1h")
    assert str(parsed.dataframe["open_time"].dtype).startswith("datetime64[ns, UTC]")
    assert str(parsed.dataframe["close_time"].dtype).startswith("datetime64[ns, UTC]")

    adapted = adapt_binance_dataframe(parsed.dataframe, dataset="spotKlines", symbol="BTCUSDT", interval="1h").dataframe
    assert str(adapted["timestamp"].dtype).startswith("datetime64[ns, UTC]")
    assert str(adapted["close_time"].dtype).startswith("datetime64[ns, UTC]")

    report = run_binance_raw_qa(adapted, dataset="spotKlines")
    assert report.passed, report.to_dict()
