import json

from meta_data_factory.sources.dbnomics import load_dbnomics_series_from_whitelist, validate_dbnomics_whitelist


def test_controlled_whitelist_ignores_disabled_and_validates_format(tmp_path):
    p = tmp_path / "wl.json"
    p.write_text(json.dumps({
        "schema_version": "dbnomics_controlled_whitelist_v1",
        "series": [
            {"series_spec": "FRED/DGS10/DGS10", "tier": "production", "enabled": True},
            {"series_spec": "FRED/FEDFUNDS/FEDFUNDS", "tier": "production", "enabled": False},
            {"series_spec": "BAD", "tier": "production", "enabled": False}
        ]
    }), encoding="utf-8")
    assert load_dbnomics_series_from_whitelist(p, tiers=["production"]) == ["FRED/DGS10/DGS10"]
    report = validate_dbnomics_whitelist(p)
    assert report["status"] == "ok"
    assert report["active_series_count"] == 1
    assert report["disabled_series_count"] == 2


def test_controlled_whitelist_reports_bad_active_format(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"series": [{"series_spec": "BTC_CLEAN_REGIME_SCORE", "enabled": True, "tier": "production"}]}), encoding="utf-8")
    report = validate_dbnomics_whitelist(p)
    assert report["status"] == "error"
    assert report["errors"]
