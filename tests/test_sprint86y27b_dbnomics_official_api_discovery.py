from src.meta_data_factory.sources import dbnomics


def test_official_dataset_parser_accepts_v22_shapes():
    payload = {"datasets": {"docs": [{"code": "TEST", "name": "Credit dataset"}]}}
    rows = dbnomics._official_extract_dataset_rows(payload)
    assert rows == [{"code": "TEST", "name": "Credit dataset"}]


def test_tier_excludes_fred_like_sources():
    assert dbnomics._infer_dbnomics_tier(0.99, "FRED") == "reject_duplicate_source"


def test_discovery_with_fake_api_writes_candidate_files(tmp_path, monkeypatch):
    def fake_api(path, *, base_url=None, timeout=30.0, params=None):
        if path == "datasets/BIS":
            return {"datasets": {"docs": [{"code": "CREDIT", "name": "Private credit and liquidity"}]}}
        if path == "datasets/BIS/CREDIT":
            return {"datasets": {"docs": [{"dimensions_codes_order": ["FREQ"], "dimensions_labels": {"FREQ": "Frequency"}}]}}
        if path == "series/BIS/CREDIT":
            return {"series": {"docs": [{"series_code": "M2_USD", "series_name": "Broad money M2 USD liquidity"}]}}
        raise RuntimeError(path)

    monkeypatch.setattr(dbnomics, "_dbnomics_api_json", fake_api)
    result = dbnomics.discover_dbnomics_series(
        providers=["BIS"],
        themes=["liquidity", "credit"],
        max_datasets_per_provider=3,
        max_series_per_dataset=3,
        output_root=tmp_path,
        sleep_sec=0,
    )
    assert result["status"] == "ok"
    assert result["candidate_count"] == 1
    assert (tmp_path / "reports" / "dbnomics_official_api_series_candidates.csv").exists()
