# Sprint 86Y.2.4 — DBnomics First-Class Source

Objectif : DBnomics n'est plus un simple injecteur d'artefacts externes. Le pipeline sait faire :

```text
DBnomics fetch -> raw -> bronze -> silver -> merge global
```

## 1) Test unitaire

```powershell
python -m pytest tests\test_sprint86y22_global_stage_chaining_hotfix.py tests\test_sprint86y24_dbnomics_cli_contract.py -q
```

Résultat attendu dans le zip livré :

```text
2 passed, 2 skipped
```

## 2) Commande DBnomics seule

Les séries doivent être fournies au format :

```text
PROVIDER/DATASET/SERIES
```

Exemple générique :

```powershell
python run.py dbnomics-e2e `
  --series FRED/DGS10/DGS10 FRED/DGS2/DGS2 `
  --start 2023-01-01 `
  --end 2023-02-01 `
  --raw-root data_raw_dbnomics `
  --bronze-root data_bronze_dbnomics `
  --silver-root data_silver_dbnomics `
  --publication-lag 1D `
  --overwrite
```

Si un couple provider/dataset/series n'existe pas chez DBnomics, l'étape fetch renverra une erreur explicite pour cette série.

## 3) Full pipeline global avec DBnomics natif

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
  --dbnomics-series FRED/DGS10/DGS10 FRED/DGS2/DGS2 `
  --dbnomics-raw-root data_raw_dbnomics `
  --dbnomics-bronze-root data_bronze_dbnomics `
  --dbnomics-silver-root data_silver_dbnomics `
  --dbnomics-output-root data_silver_global_dbnomics `
  --dbnomics-publication-lag 1D `
  --overwrite
```

## 4) Vérification colonnes

```powershell
python -c "
import pandas as pd
from pathlib import Path
files=list(Path(r'data_silver_global_dbnomics').rglob('*_dbnomics.parquet'))
print(files)
f=files[0]
df=pd.read_parquet(f)
print(df.shape)
print([c for c in df.columns if c.startswith('dbnomics_')][:50])
print([c for c in df.columns if c.endswith('_x') or c.endswith('_y')])
"
```

Attendu :

```text
dbnomics_* présentes
_XY = []
```
