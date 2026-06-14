# Commandes Sprint 86Y.2.2

## Tests unitaires

```powershell
python -m pytest tests\test_sprint86y22_global_stage_chaining_hotfix.py -q
```

## Pipeline janvier 2023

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

## Vérification des colonnes finales

```powershell
python -c "
import pandas as pd
from pathlib import Path

candidates = list(Path(r'data_silver_global_deribit_advanced_flow').rglob('*deribit_advanced.parquet'))
print('candidates=', candidates)
f = candidates[0]
df = pd.read_parquet(f)
print('shape=', df.shape)
print('deribit=', [c for c in df.columns if 'deribit' in c][:30])
print('okx=', [c for c in df.columns if 'okx' in c][:10])
print('xy=', [c for c in df.columns if c.endswith('_x') or c.endswith('_y')])
"
```
