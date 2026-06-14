# Sprint 86Y.25 — DBnomics Semantic Ontology Source

## 1) Découverte sémantique DBnomics

```powershell
python run.py dbnomics-discover `
  --providers BIS ECB IMF OECD WB FRED `
  --themes liquidity credit rates stress inflation growth fx `
  --max-datasets-per-provider 12 `
  --max-series-per-dataset 20 `
  --output-root dbnomics_86Y25_discovery
```

Sorties attendues :

```text
dbnomics_86Y25_discovery\reports\dbnomics_semantic_series_candidates.csv
dbnomics_86Y25_discovery\config\dbnomics_semantic_whitelist.json
dbnomics_86Y25_discovery\manifest.json
```

## 2) Ingestion DBnomics depuis la whitelist

```powershell
python run.py dbnomics-e2e `
  --whitelist dbnomics_86Y25_discovery\config\dbnomics_semantic_whitelist.json `
  --whitelist-tiers gold_candidate silver_candidate `
  --whitelist-limit 10 `
  --start 2020-01-01 `
  --end 2024-01-01 `
  --raw-root data_raw_dbnomics `
  --bronze-root data_bronze_dbnomics `
  --silver-root data_silver_dbnomics `
  --overwrite
```

## 3) Ingestion globale avec Deribit + DBnomics

```powershell
python run.py global-cross-exchange-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2023-01-01 `
  --end 2023-02-01 `
  --datasets klines aggTrades fundingRate metrics markPriceKlines indexPriceKlines premiumIndexKlines `
  --silver-root data_silver `
  --output-root data_silver_global `
  --include-deribit-advanced-flow `
  --deribit-advanced-flow-mode required `
  --deribit-history-simple-root data_silver_deribit_options_history `
  --include-dbnomics `
  --dbnomics-mode optional `
  --dbnomics-whitelist dbnomics_86Y25_discovery\config\dbnomics_semantic_whitelist.json `
  --dbnomics-whitelist-limit 10 `
  --dbnomics-raw-root data_raw_dbnomics `
  --dbnomics-bronze-root data_bronze_dbnomics `
  --dbnomics-silver-root data_silver_dbnomics `
  --overwrite
```

## 4) Vérification finale

```powershell
python -c "
import pandas as pd
from pathlib import Path
files=list(Path(r'data_silver_global_dbnomics').rglob('*.parquet'))
print(files)
if files:
    df=pd.read_parquet(files[0])
    print(df.shape)
    print([c for c in df.columns if 'dbnomics' in c][:30])
    print([c for c in df.columns if 'deribit' in c][:20])
    print([c for c in df.columns if c.endswith('_x') or c.endswith('_y')])
"
```
