import json
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("pyarrow")

from meta_data_factory.sources.dbnomics import dbnomics_raw_to_bronze, build_dbnomics_silver


def test_dbnomics_raw_bronze_silver_roundtrip(tmp_path):
    raw = tmp_path / "raw" / "TEST" / "DS" / "SER"
    raw.mkdir(parents=True)
    payload = {
        "_meta_data_factory": {
            "series_spec": "TEST/DS/SER",
            "provider": "TEST",
            "dataset": "DS",
            "series_code": "SER",
            "start": "2023-01-01",
            "end": "2023-04-01",
        },
        "docs": [{"period": ["2023-01-01", "2023-02-01", "2023-03-01"], "value": [1.0, 2.0, 3.0]}],
    }
    (raw / "sample.json").write_text(json.dumps(payload), encoding="utf-8")
    bronze = dbnomics_raw_to_bronze(raw_root=tmp_path / "raw", bronze_root=tmp_path / "bronze", start="2023-01-01", end="2023-04-01", overwrite=True)
    assert bronze[0].status == "ok"
    silver = build_dbnomics_silver(bronze_root=tmp_path / "bronze", silver_root=tmp_path / "silver", start="2023-01-01", end="2023-04-01", overwrite=True)
    assert silver.status == "ok"
    df = pd.read_parquet(silver.output_path)
    assert "dbnomics_test__ds__ser" in df.columns
    assert "dbnomics_available_at" in df.columns
    assert len(df) == 3
