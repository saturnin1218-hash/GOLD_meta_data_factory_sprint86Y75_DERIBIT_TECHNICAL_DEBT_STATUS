# Commandes Sprint 86Y.2 — Global Post-OKX Injection Hotfix

## 1. Test unitaire

```powershell
python -m pytest tests\test_sprint86y2_global_post_okx_injection_hotfix.py -q
```

## 2. Relancer le pipeline 1 mois sans spotKlines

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
  --deribit-advanced-flow-mode optional `
  --deribit-history-simple-root data_silver_deribit_options_history `
  --include-dbnomics `
  --dbnomics-mode optional `
  --dbnomics-root dbnomics_86O_signal_decomposition_macro_feature_attribution_out `
  --overwrite
```

## 3. Vérifier le fichier Deribit final

```powershell
python -c "
import pandas as pd
f=r'data_silver_global_deribit_advanced_flow\BTCUSDT\1h\2023\01\silver_merged_BTCUSDT_1h_2023-01_deribit_advanced.parquet'
df=pd.read_parquet(f)
print(df.shape)
print([c for c in df.columns if 'deribit_opt_hist' in c][:30])
print([c for c in df.columns if c.endswith('_x') or c.endswith('_y')])
"
```

Attendu :

```text
DERIBIT: deribit_opt_hist_*
_XY: []
```

## 4. Vérifier DBnomics si les facteurs sont présents

```powershell
python -c "
import pandas as pd
from pathlib import Path
files=list(Path(r'data_silver_global_dbnomics').rglob('*_dbnomics.parquet'))
print(files[:5])
if files:
    df=pd.read_parquet(files[0])
    print(df.shape)
    print([c for c in df.columns if 'dbnomics' in c][:30])
"
```
