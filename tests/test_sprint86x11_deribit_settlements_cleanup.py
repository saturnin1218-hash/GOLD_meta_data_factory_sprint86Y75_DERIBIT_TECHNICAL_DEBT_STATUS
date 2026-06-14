from pathlib import Path

from meta_data_factory.governance.roadmap_cleanup import build_roadmap_cleanup_audit


def test_deribit_settlements_archived_not_active():
    result = build_roadmap_cleanup_audit(
        active_roadmap_path=Path("config/roadmap/active_roadmap.yml"),
        backlog_archive_path=Path("config/roadmap/backlog_archive.yml"),
        archived_item="Deribit Settlements",
    )
    assert result.status == "ok"
    assert result.decision == "archived_not_active"
    assert result.active_reference_count == 0
    assert result.archive_reference_count >= 1


def test_active_roadmap_keeps_remaining_priorities():
    text = Path("config/roadmap/active_roadmap.yml").read_text(encoding="utf-8")
    assert "Predictive Feature Audit" in text
    assert "Economic Registry Backfill" in text
    assert "Governance Final Audit" in text
    assert "Historical Deribit Expansion" in text
    assert "Deribit Settlements" in text  # present only in explicitly_not_active
