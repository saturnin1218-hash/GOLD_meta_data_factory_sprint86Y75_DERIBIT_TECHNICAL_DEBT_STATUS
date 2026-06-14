from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from meta_data_factory.cli import (
    _ensure_deribit_options_history_simple_silver_for_window,
    _find_deribit_options_history_simple_silver_path,
)


def test_sprint86y70_resolver_rejects_other_period_fallback(tmp_path: Path) -> None:
    root = tmp_path / "data_silver_deribit_options_history"
    wrong = (
        root
        / "BTC"
        / "1h"
        / "2023-01-01_2023-02-01_exclusive"
        / "silver_deribit_options_history_simple_BTC_1h_2023-01-01_2023-02-01_exclusive.parquet"
    )
    wrong.parent.mkdir(parents=True)
    wrong.write_bytes(b"placeholder")

    with pytest.raises(FileNotFoundError) as exc:
        _find_deribit_options_history_simple_silver_path(
            options_silver_root=root,
            currency="BTC",
            interval="1h",
            start="2024-01-01",
            end="2024-02-01",
        )
    assert "fenêtre=2024-01-01->2024-02-01" in str(exc.value)
    assert "fallbacks_autres_périodes_ignorés" in str(exc.value)


def test_sprint86y70_helper_builds_exact_window_when_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    built = tmp_path / "data_silver_deribit_options_history" / "BTC" / "1h" / "2024-01-01_2024-02-01_exclusive" / "silver_deribit_options_history_simple_BTC_1h_2024-01-01_2024-02-01_exclusive.parquet"

    class Obj:
        def __init__(self, output_path: Path):
            self.output_path = str(output_path)
        def to_dict(self):
            return {"output_path": self.output_path}

    def fake_fetch(**kwargs):
        assert kwargs["start"] == "2024-01-01"
        assert kwargs["end"] == "2024-02-01"
        return Obj(tmp_path / "raw.json")

    def fake_bronze(paths, **kwargs):
        assert kwargs["start"] == "2024-01-01"
        assert kwargs["end"] == "2024-02-01"
        return Obj(tmp_path / "bronze.parquet")

    def fake_silver(paths, **kwargs):
        assert kwargs["start"] == "2024-01-01"
        assert kwargs["end"] == "2024-02-01"
        built.parent.mkdir(parents=True)
        built.write_bytes(b"placeholder")
        return Obj(built)

    import meta_data_factory.cli as cli

    monkeypatch.setattr(cli, "fetch_deribit_options_history_trades", fake_fetch)
    monkeypatch.setattr(cli, "write_deribit_options_history_bronze", fake_bronze)
    monkeypatch.setattr(cli, "build_deribit_options_history_simple_silver", fake_silver)

    args = argparse.Namespace(
        overwrite=True,
        deribit_advanced_raw_root=str(tmp_path / "raw"),
        deribit_advanced_bronze_root=str(tmp_path / "bronze"),
        deribit_advanced_silver_root=str(tmp_path / "data_silver_deribit_options_history"),
        deribit_advanced_count=100,
        deribit_advanced_timeout=5,
        deribit_advanced_sleep_sec=0.0,
        deribit_advanced_reuse_raw=False,
        deribit_advanced_reuse_bronze=False,
        deribit_advanced_reuse_silver=False,
    )

    path, report = _ensure_deribit_options_history_simple_silver_for_window(
        args,
        options_silver_root=str(tmp_path / "data_silver_deribit_options_history"),
        currency="BTC",
        interval="1h",
        start="2024-01-01",
        end="2024-02-01",
    )

    assert path == built
    assert report["status"] == "built_exact"
    assert "2024-01-01_2024-02-01" in report["options_silver_path"]
