from __future__ import annotations

import pandas as pd

from meta_data_factory.governance.economic_feature_registry import build_economic_feature_registry, infer_doc


def test_infer_deribit_block_trade_ratio():
    doc = infer_doc("deribit_block_trade_ratio")
    assert doc.source == "Deribit"
    assert doc.category == "Options Flow"
    assert "block_trade_volume" in doc.formula


def test_build_economic_registry_outputs(tmp_path):
    dataset = tmp_path / "sample.csv"
    pd.DataFrame({
        "bar_open_time": pd.date_range("2024-01-01", periods=2, freq="h"),
        "deribit_block_trade_ratio": [0.1, 0.2],
        "defillama_stablecoin_supply": [1.0, 2.0],
    }).to_csv(dataset, index=False)
    out = tmp_path / "catalog"
    result = build_economic_feature_registry(dataset_path=dataset, output_dir=out)
    assert result.status == "ok"
    assert result.feature_count == 2
    assert (out / "economic_feature_catalog.csv").exists()
    assert (out / "economic_feature_catalog.md").exists()
    assert (out / "economic_feature_registry.generated.yml").exists()
