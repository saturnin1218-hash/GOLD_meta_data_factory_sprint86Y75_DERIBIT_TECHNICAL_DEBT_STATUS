# Sprint 86Y.5A.5 — DBnomics Silver Duplicate Columns Fix

## Problem

After Sprint 86Y.5A.4, DBnomics RAW -> Bronze parsing was fixed and observations were present. The E2E then failed at Silver write time with:

```text
ValueError: Duplicate column names found: [timestamp, dbnomics_available_at, dbnomics_available_at, ...]
```

Root cause: `dbnomics_available_at` starts with the default feature prefix `dbnomics_`, so it was included both as a timestamp/control column and again as a feature column.

## Fix

- In `src/meta_data_factory/sources/dbnomics.py`, `build_dbnomics_silver()` now excludes `dbnomics_available_at` from feature columns.
- In `src/meta_data_factory/normalization/dbnomics_silver.py`, `_load_dbnomics_features()` applies the same guard for downstream global merge.
- Added a deterministic de-duplication guard before selecting output columns.

## Expected result

`dbnomics-e2e` should now produce:

```text
RAW ok
BRONZE ok
SILVER ok
```

with one control timestamp column `dbnomics_available_at` and one feature column per active DBnomics Core16 series.
