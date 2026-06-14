# Sprint 86Y.8A.13 — DefiLlama Gold Wiring intégré au GOLD

Ce zip intègre DefiLlama directement dans le projet GOLD.

## Ce qui a été ajouté

- Commande CLI : `python run.py defillama-gold-wiring`
- Module : `src/meta_data_factory/gold/defillama_gold_wiring.py`
- Wrapper : `scripts/defillama_gold_wiring_86Y8A13.py`
- Registry : ajout du préfixe `defillama_` dans `config/feature_governance/feature_registry.yml`
- Config : `config/defillama_gold_wiring_86Y8A13.yml`

## Ce qui n'a pas été modifié

Les modules Binance, Bybit, OKX, Deribit, Dune, yfinance, FRED/ALFRED et DBnomics restent inchangés.

## Commande smoke BTC

```powershell
python run.py defillama-gold-wiring `
  --symbols BTCUSDT `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --interval 1h `
  --date-token 2024-01 `
  --project-root . `
  --output-root data_gold_defillama `
  --publication-lag 12h `
  --overwrite `
  --continue-on-error
```

## Commande multi-assets avec fallback synthétique

```powershell
python run.py defillama-gold-wiring `
  --symbols BTCUSDT ETHUSDT SOLUSDT BNBUSDT AVAXUSDT SUIUSDT APTUSDT `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --interval 1h `
  --date-token 2024-01 `
  --project-root . `
  --output-root data_gold_defillama `
  --publication-lag 12h `
  --allow-synthetic-market `
  --overwrite `
  --continue-on-error
```

`--allow-synthetic-market` sert uniquement au smoke test si le Silver marché réel n'existe pas encore.
Pour production stricte, ne pas l'utiliser.

## Sortie

```text
data_gold_defillama/<SYMBOL>/<interval>/<date-token>/gold_defillama_wired_<SYMBOL>_<interval>_<date-token>.parquet
```

Chaque sortie contient le Silver marché original enrichi avec les colonnes `defillama_*`, PIT-safe avec `publication_lag=12h` et merge backward asof.
