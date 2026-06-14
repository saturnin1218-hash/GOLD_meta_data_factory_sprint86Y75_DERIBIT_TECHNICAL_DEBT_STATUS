# Commandes Sprint 86Y.2.1

## Option A — Utiliser le resolver automatique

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
  --dbnomics-root dbnomics_86O_signal_decomposition_macro_feature_attribution_out `
  --overwrite
```

## Option B — Chemin absolu recommandé si les données sont dans l'ancien workdir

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
  --deribit-history-simple-root "C:\Users\satur\Desktop\meta_data-V1\GOLD-meta_data_factory_sprint86Y11_DERIBIT_HISTORICAL_EXPANSION_CLI_HOTFIX\86w2_work\data_silver_deribit_options_history" `
  --include-dbnomics `
  --dbnomics-mode optional `
  --dbnomics-root dbnomics_86O_signal_decomposition_macro_feature_attribution_out `
  --overwrite
```

## Vérification

```powershell
python -c "
import pandas as pd
from pathlib import Path
files=list(Path(r'data_silver_global_deribit_advanced_flow').rglob('*deribit_advanced.parquet'))
print('files=', files)
f=files[0]
df=pd.read_parquet(f)
print(df.shape)
print([c for c in df.columns if 'deribit_opt_hist' in c][:30])
print([c for c in df.columns if c.endswith('_x') or c.endswith('_y')])
"
```
