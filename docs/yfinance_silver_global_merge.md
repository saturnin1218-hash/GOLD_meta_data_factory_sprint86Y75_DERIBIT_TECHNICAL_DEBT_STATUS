# Sprint 86Q — YFinance Silver Global Merge

Objectif: enrichir une Silver BTC/crypto existante avec le pack yfinance Market Context officiel, de manière PIT-safe.

Commande principale:

```powershell
python run.py yfinance-silver-global-merge `
  --symbol BTCUSDT `
  --interval 1h `
  --date-token 2024-01 `
  --silver-root data_silver `
  --yfinance-root data_bronze_yf_test `
  --output-root data_silver_yfinance `
  --overwrite
```

`--tickers` est optionnel. Par défaut, la commande utilise le pack officiel yfinance à 22 symboles.

Colonnes ajoutées par ticker:

- `yf_<ticker>_open/high/low/close/adj_close/volume`
- `yf_<ticker>_return_1d`
- `yf_<ticker>_return_5d`
- `yf_<ticker>_zscore_20d`
- `yf_<ticker>_effective_available_at`
- `yf_<ticker>_age_seconds`
- `yf_<ticker>_observation_timestamp`

Garanties:

- merge `backward merge_asof` uniquement ;
- `negative_age_count = 0` obligatoire ;
- manifest Silver Global avec diagnostics par ticker ;
- sortie séparée `data_silver_yfinance` pour ne pas écraser la Silver de base.
