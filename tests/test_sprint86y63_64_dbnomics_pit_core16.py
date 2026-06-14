import json
from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.sources.dbnomics import (
    _period_to_timestamp,
    compute_dbnomics_available_at,
    dbnomics_core16_smoke_validation,
)


def test_dbnomics_frequency_aware_available_at_quarterly_monthly_daily():
    q = compute_dbnomics_available_at(_period_to_timestamp("2024-Q1"), "Q")
    m = compute_dbnomics_available_at(_period_to_timestamp("2024-01"), "M")
    d = compute_dbnomics_available_at(_period_to_timestamp("2024-01-03"), "D")

    assert str(q) == "2024-05-15 00:00:00+00:00"
    assert str(m) == "2024-03-01 00:00:00+00:00"
    assert str(d) == "2024-01-04 00:00:00+00:00"


def test_dbnomics_core16_smoke_report_from_reused_local_raw(tmp_path):
    pytest.importorskip("pyarrow")
    whitelist = tmp_path / "whitelist.json"
    whitelist.write_text(json.dumps({
        "schema_version": "dbnomics_controlled_whitelist_v1",
        "series": [{"series_spec": "TEST/DS/SERIES", "tier": "production", "enabled": True}],
    }), encoding="utf-8")

    raw_dir = tmp_path / "raw" / "TEST" / "DS" / "SERIES"
    raw_dir.mkdir(parents=True)
    raw_payload = {
        "series": {"docs": [{
            "series_code": "SERIES",
            "series_name": "Synthetic quarterly test series",
            "@frequency": "Q",
            "period": ["2024-Q1", "2024-Q2"],
            "value": [1.0, 2.0],
        }]},
        "_meta_data_factory": {"series_spec": "TEST/DS/SERIES", "provider": "TEST", "dataset": "DS", "series_code": "SERIES"},
    }
    (raw_dir / "dbnomics_TEST__DS__SERIES_2024-01-01_2024-12-31.json").write_text(json.dumps(raw_payload), encoding="utf-8")

    out = tmp_path / "reports" / "core16.json"
    manifest = dbnomics_core16_smoke_validation(
        whitelist=whitelist,
        start="2024-01-01",
        end="2024-12-31",
        raw_root=tmp_path / "raw",
        bronze_root=tmp_path / "bronze",
        silver_root=tmp_path / "silver",
        output=out,
        overwrite=False,
        fail_on_empty=True,
    )

    assert manifest["status"] == "ok"
    assert manifest["requested_series_count"] == 1
    assert manifest["series"][0]["status"] == "ok"
    assert manifest["series"][0]["rows"] == 2
    silver_path = Path(manifest["silver"]["output_path"])
    df = pd.read_parquet(silver_path)
    assert str(pd.to_datetime(df["dbnomics_available_at"].min(), utc=True)) == "2024-05-15 00:00:00+00:00"
    assert out.exists()
