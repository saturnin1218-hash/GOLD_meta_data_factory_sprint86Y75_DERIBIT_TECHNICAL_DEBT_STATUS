from __future__ import annotations

import json
from pathlib import Path

from meta_data_factory.governance.collection_coverage import run_collection_coverage_audit


def test_collection_coverage_audit_detects_binance_silver(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    bronze = tmp_path / "bronze"
    silver = tmp_path / "silver"
    gold = tmp_path / "gold"
    out = tmp_path / "audit.json"
    p = silver / "BTCUSDT" / "1h" / "2024" / "01"
    p.mkdir(parents=True)
    (p / "silver_merged_BTCUSDT_1h_2024-01.parquet").write_bytes(b"dummy")
    (p / "silver_merged_BTCUSDT_1h_2024-01.manifest.json").write_text(json.dumps({"row_count": 216, "negative_age_count": 0}), encoding="utf-8")

    result = run_collection_coverage_audit(
        symbol="BTCUSDT",
        interval="1h",
        start="2024-01-01",
        end="2024-01-10",
        raw_root=raw,
        bronze_root=bronze,
        silver_root=silver,
        gold_root=gold,
        sources=["binance"],
        output_path=out,
    )
    assert result["summary"]["partial"] == 1 or result["summary"]["ok"] == 1
    assert result["sources"][0]["silver_files"] == 1
    assert result["sources"][0]["negative_age_count_sum"] == 0
    assert out.exists()


def test_collection_coverage_audit_detects_dune_layers(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    bronze = tmp_path / "bronze"
    silver = tmp_path / "silver"
    gold = tmp_path / "gold"
    (raw / "dune" / "bridge_chain_netflow" / "4h" / "2024" / "01").mkdir(parents=True)
    (bronze / "dune" / "bridge_chain_netflow" / "4h" / "2024" / "01").mkdir(parents=True)
    (silver / "BTCUSDT" / "1h" / "2024" / "01").mkdir(parents=True)
    (raw / "dune" / "bridge_chain_netflow" / "4h" / "2024" / "01" / "x.json").write_text("{}", encoding="utf-8")
    (raw / "dune" / "bridge_chain_netflow" / "4h" / "2024" / "01" / "x.manifest.json").write_text(json.dumps({"row_count": 10}), encoding="utf-8")
    (bronze / "dune" / "bridge_chain_netflow" / "4h" / "2024" / "01" / "x.parquet").write_bytes(b"dummy")
    (bronze / "dune" / "bridge_chain_netflow" / "4h" / "2024" / "01" / "x.manifest.json").write_text(json.dumps({"row_count": 10}), encoding="utf-8")
    (silver / "BTCUSDT" / "1h" / "2024" / "01" / "silver_dune_merged_BTCUSDT_1h_2024-01.parquet").write_bytes(b"dummy")
    (silver / "BTCUSDT" / "1h" / "2024" / "01" / "silver_dune_merged_BTCUSDT_1h_2024-01.manifest.json").write_text(json.dumps({"row_count": 216, "negative_age_count": 0}), encoding="utf-8")

    result = run_collection_coverage_audit(
        symbol="BTCUSDT",
        interval="1h",
        start="2024-01-01",
        end="2024-01-10",
        raw_root=raw,
        bronze_root=bronze,
        silver_root=silver,
        gold_root=gold,
        sources=["dune"],
    )
    src = result["sources"][0]
    assert src["status"] == "OK"
    assert src["raw_manifests"] == 1
    assert src["bronze_files"] == 1
    assert src["silver_files"] == 1
    assert src["negative_age_count_sum"] == 0
