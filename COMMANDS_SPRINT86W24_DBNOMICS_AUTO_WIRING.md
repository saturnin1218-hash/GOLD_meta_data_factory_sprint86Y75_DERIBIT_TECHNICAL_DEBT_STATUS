# Commandes test — Sprint 86W.2.4 DBnomics Auto-Wiring

## Mode optionnel recommandé

```powershell
python run.py global-cross-exchange-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --legacy-institutional `
  --include-deribit-advanced-flow `
  --deribit-advanced-flow-mode optional `
  --include-dbnomics `
  --dbnomics-mode optional `
  --dbnomics-root C:\Users\satur\Desktop\meta_data-V1 `
  --overwrite
```

## Mode strict

```powershell
python run.py global-cross-exchange-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --legacy-institutional `
  --include-dbnomics `
  --dbnomics-mode required `
  --dbnomics-root C:\Users\satur\Desktop\meta_data-V1 `
  --overwrite
```

## Vérification colonnes

```powershell
python -c "import pandas as pd; f=r'data_silver_global_dbnomics\BTCUSDT\1h\2024\01\silver_merged_BTCUSDT_1h_2024-01_dbnomics.parquet'; df=pd.read_parquet(f); print(df.shape); print([c for c in df.columns if c.startswith('dbnomics_')][:30]); print([c for c in df.columns if c.endswith('_x') or c.endswith('_y')])"
```
