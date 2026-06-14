from meta_data_factory.governance.source_capabilities import build_capability_manifest_block


def test_capability_manifest_block_okx_flags_snapshot_only():
    block = build_capability_manifest_block("okx", ["open_interest_history", "mark_price_history"])
    assert block["source"] == "okx"
    assert block["by_dataset"]["open_interest_history"]["snapshot_only"] is True
    assert block["by_dataset"]["mark_price_history"]["recommended_for_ml"] is True
    assert block["warning_count"] >= 1


def test_capability_manifest_block_unknown_dataset_nonfatal():
    block = build_capability_manifest_block("okx", ["does_not_exist"])
    assert block["by_dataset"]["does_not_exist"]["historical_depth"] == "unknown"
    assert block["warnings"][0]["type"] == "UNKNOWN_DATASET_CAPABILITY"
