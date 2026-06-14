# Sprint 86Y.6.5 + 86Y.6.6 — DBnomics Required Fail-Fast, Merge QA & Canonical Discovery

## 86Y.6.5 — Required fail-fast + QA merge

- `merge_dbnomics_to_silver(..., required=True)` no longer silently copies the base Silver when DBnomics factors are absent.
- In required mode, the DBnomics stage fails when:
  - no canonical DBnomics factor file exists;
  - DBnomics produces no feature columns;
  - DBnomics non-null coverage is below `min_non_null_ratio`.
- Added CLI command:

```powershell
python run.py dbnomics-merge-qa `
  --input data_silver_global_dbnomics\BTCUSDT\1h\2024\01\silver_merged_BTCUSDT_1h_2024-01_dbnomics.parquet `
  --output reports\dbnomics_merge_qa.json `
  --min-feature-columns 1 `
  --max-nan-ratio 1.0
```

QA checks:

- DBnomics feature columns present;
- `dbnomics_available_at` present;
- no `_x` / `_y` column hygiene issues;
- no future leakage: `dbnomics_available_at <= bar_open_time` or `decision_timestamp`;
- NaN rates by DBnomics feature;
- rows with at least one DBnomics feature.

## 86Y.6.6 — Canonical file discovery

- DBnomics merge now targets the canonical producer output first:

```text
silver_dbnomics_factors_{start}_{end}.parquet
```

Example:

```text
data_silver_dbnomics/silver_dbnomics_factors_2020-01-01_2026-01-01.parquet
```

- Legacy `rglob` discovery is disabled by default.
- Legacy fallback remains explicit only via:

```powershell
--allow-discovery-fallback
```

## New/updated CLI flags

For `dbnomics-silver-global-merge`:

```powershell
--factor-file
--allow-discovery-fallback
--required
--min-non-null-ratio
```

For `global-cross-exchange-e2e`:

```powershell
--dbnomics-factor-file
--dbnomics-allow-discovery-fallback
--dbnomics-min-non-null-ratio
```

## Tests

```text
tests/test_sprint86y65_66_dbnomics_required_qa.py
```

Local validation in this environment:

```text
2 passed, 3 skipped
```

Skips are due to missing parquet engine (`pyarrow`) in this execution environment; the project declares parquet support in dependencies.
