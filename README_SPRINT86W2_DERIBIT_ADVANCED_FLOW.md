# Sprint 86W.2 — Deribit Advanced Flow → Silver Global

Ce package ajoute une commande dédiée :

```text
deribit-options-advanced-flow-silver-global-merge
```

Elle injecte les features Deribit Options Advanced Flow produites par le Silver 86W.1 dans une base Silver Global existante.

## Pré-requis
1. Avoir produit le Silver Deribit options history avancé :

```powershell
python run.py deribit-options-history-e2e `
  --currency BTC `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --interval 1h `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --overwrite
```

2. Avoir une base Silver mensuelle BTCUSDT 1h à enrichir, par exemple sous :

```text
data_silver_global_cross_exchange\BTCUSDT\1h\2024\01\...
```

ou toute autre racine passée via `--base-silver-root`.

## Commande type

```powershell
python run.py deribit-options-advanced-flow-silver-global-merge `
  --symbol BTCUSDT `
  --currency BTC `
  --interval 1h `
  --date-token 2024-01 `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --base-silver-root data_silver_global_cross_exchange `
  --options-silver-root data_silver_deribit_options_history `
  --output-root data_silver_global_deribit_options `
  --overwrite
```

## Vérification

```powershell
python -c "import pandas as pd,glob; f=glob.glob('data_silver_global_deribit_options\\**\\*.parquet',recursive=True)[-1]; df=pd.read_parquet(f); print(df.shape); print([c for c in df.columns if 'deribit_opt_hist_' in c])"
```

## Limite volontaire
Ce sprint n'injecte pas encore les features dans le Gold final ni dans le registry ML officiel. C'est l'étape suivante.
