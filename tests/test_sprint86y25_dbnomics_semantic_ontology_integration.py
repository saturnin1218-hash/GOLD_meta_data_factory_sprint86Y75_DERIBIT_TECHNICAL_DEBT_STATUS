import json
from pathlib import Path

from meta_data_factory.sources.dbnomics import load_dbnomics_series_from_whitelist, _matches_themes


def test_dbnomics_whitelist_loader_filters_tiers_and_limits(tmp_path):
    p = tmp_path / "whitelist.json"
    p.write_text(json.dumps({
        "series": [
            {"series_spec": "A/B/C", "tier": "gold_candidate"},
            {"series_spec": "D/E/F", "tier": "research_only"},
            {"series_spec": "G/H/I", "tier": "silver_candidate"},
        ]
    }), encoding="utf-8")
    assert load_dbnomics_series_from_whitelist(p) == ["A/B/C", "G/H/I"]
    assert load_dbnomics_series_from_whitelist(p, tiers=["gold_candidate"], limit=1) == ["A/B/C"]


def test_semantic_theme_matching_scores_macro_text():
    matched, score = _matches_themes("US central bank money supply interest rate credit stress", ["liquidity", "rates", "credit", "stress"])
    assert score > 0
    assert any(x.startswith("liquidity:") for x in matched)
