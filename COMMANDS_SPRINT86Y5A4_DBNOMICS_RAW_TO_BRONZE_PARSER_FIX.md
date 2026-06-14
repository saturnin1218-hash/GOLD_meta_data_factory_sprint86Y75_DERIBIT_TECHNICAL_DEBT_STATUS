# Commandes — Sprint 86Y.5A.4

## 1. Valider la whitelist Core16

```powershell
python run.py dbnomics-whitelist-validate `
  --whitelist config\dbnomics_whitelist_controlled.json
```

## 2. Relancer DBnomics Core16 Raw → Bronze → Silver

```powershell
python run.py dbnomics-e2e `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --start 2010-01-01 `
  --end 2026-01-01 `
  --raw-root data_raw_dbnomics_core16 `
  --bronze-root data_bronze_dbnomics_core16 `
  --silver-root data_silver_dbnomics_core16 `
  --publication-lag 1D `
  --overwrite
```

## 3. Vérifier les fichiers Bronze

```powershell
Get-ChildItem data_bronze_dbnomics_core16 -Recurse -Filter *.parquet | Select-Object -First 20
```

## 4. Vérifier le Silver

```powershell
Get-ChildItem data_silver_dbnomics_core16 -Recurse -Filter *.parquet
```

## 5. Inspecter le Silver

```powershell
python -c "import pandas as pd; from pathlib import Path; p=list(Path('data_silver_dbnomics_core16').rglob('*.parquet'))[0]; df=pd.read_parquet(p); print(p); print(df.shape); print(df.head()); print(df.columns.tolist()[:20])"
```
