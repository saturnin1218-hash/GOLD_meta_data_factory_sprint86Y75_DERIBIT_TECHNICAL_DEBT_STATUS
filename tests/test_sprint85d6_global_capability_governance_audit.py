from pathlib import Path
import json

from meta_data_factory.governance.global_capability_audit import (
    build_global_capability_audit,
    write_global_capability_audit_json,
    write_global_capability_audit_markdown,
)


def test_global_capability_audit_summarizes_all_sources():
    result = build_global_capability_audit(config_path="config/source_capabilities.yml")
    data = result.to_dict()
    assert data["source_count"] >= 5
    assert data["dataset_count"] >= 10
    assert data["summary"]["ml_safe"] > 0
    assert "okx" in data["sources"]
    assert data["sources"]["okx"]["warning_count"] >= 1
    assert 0 <= data["governance_score"] <= 100


def test_global_capability_audit_can_limit_sources():
    result = build_global_capability_audit(config_path="config/source_capabilities.yml", sources=["okx"])
    data = result.to_dict()
    assert data["source_count"] == 1
    assert list(data["sources"].keys()) == ["okx"]
    assert "open_interest_history" in data["sources"]["okx"]["excluded_from_ml"]


def test_global_capability_audit_writes_json_and_markdown(tmp_path: Path):
    result = build_global_capability_audit(config_path="config/source_capabilities.yml", sources=["okx", "bybit"])
    json_path = write_global_capability_audit_json(result, tmp_path / "audit.json")
    md_path = write_global_capability_audit_markdown(result, tmp_path / "audit.md")
    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    assert loaded["source_count"] == 2
    text = md_path.read_text(encoding="utf-8")
    assert "Global Capability Governance Audit" in text
    assert "okx" in text


def test_global_capability_audit_json_consistency_aliases():
    result = build_global_capability_audit(config_path="config/source_capabilities.yml")
    data = result.to_dict()
    assert data["excluded_from_gold"] == data["non_ml_safe"]
    assert data["excluded_from_ml"] == data["non_ml_safe"]
    assert data["realtime_only_datasets"] == data["realtime_only"]
    assert data["snapshot_only_datasets"] == data["snapshot_only"]
    assert data["non_pit_safe_datasets"] == data["non_pit_safe"]
    assert data["historical_limited_or_unknown_datasets"] == data["historical_limited"]
    assert "bybit.liquidations" in data["excluded_from_gold"]
    assert "okx.open_interest_history" in data["realtime_only_datasets"]
