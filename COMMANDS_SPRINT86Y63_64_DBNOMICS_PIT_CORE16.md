# Commandes — Sprint 86Y.6.3 + 86Y.6.4

## 1) Valider la whitelist

```powershell
python run.py dbnomics-whitelist-validate `
  --whitelist config\dbnomics_whitelist_controlled.json
```

## 2) Smoke Core16 complet 2020-2026

```powershell
python run.py dbnomics-core16-smoke `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --start 2020-01-01 `
  --end 2026-01-01 `
  --raw-root data_raw_dbnomics_core16 `
  --bronze-root data_bronze_dbnomics_core16 `
  --silver-root data_silver_dbnomics_core16 `
  --output reports\dbnomics_core16_smoke.json `
  --overwrite `
  --fail-on-empty
```

## 3) Contrôle rapide du rapport

```powershell
python -c "import json; p='reports/dbnomics_core16_smoke.json'; d=json.load(open(p,encoding='utf-8')); print(d['status'], d['ok_series_count'], '/', d['requested_series_count']); print([x for x in d['series'] if x['status']!='ok'][:5])"
```

## 4) Contrôle du Silver DBnomics

```powershell
python -c "import pandas as pd, pathlib; files=list(pathlib.Path('data_silver_dbnomics_core16').rglob('silver_dbnomics_factors_*.parquet')); print(files); df=pd.read_parquet(files[0]); print(df.shape); print(df[['timestamp','dbnomics_available_at']].head()); print(df.isna().mean().sort_values(ascending=False).head(20))"
```

## 5) Test unitaire ciblé

```powershell
$env:PYTHONPATH="src"
pytest -q tests\test_sprint86y63_64_dbnomics_pit_core16.py
```
