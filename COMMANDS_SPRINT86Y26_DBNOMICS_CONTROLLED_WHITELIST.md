# Commandes Sprint 86Y.2.6 — DBnomics Controlled Whitelist

## 1. Valider la whitelist contrôlée

```powershell
python run.py dbnomics-whitelist-validate `
  --whitelist config\dbnomics_whitelist_controlled.json
```

## 2. Ajouter manuellement des séries validées

Éditer :

```text
config\dbnomics_whitelist_controlled.json
```

Chaque entrée active doit avoir :

```json
{
  "series_spec": "PROVIDER/DATASET/SERIES",
  "enabled": true,
  "tier": "production",
  "theme": "rates",
  "economic_hypothesis": "..."
}
```

## 3. Lancer DBnomics E2E depuis la whitelist

```powershell
python run.py dbnomics-e2e `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --whitelist-tiers production gold_candidate silver_candidate `
  --start 2020-01-01 `
  --end 2024-01-01 `
  --raw-root data_raw_dbnomics `
  --bronze-root data_bronze_dbnomics `
  --silver-root data_silver_dbnomics `
  --overwrite
```

## 4. Lancer le global avec whitelist DBnomics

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
  --dbnomics-whitelist config\dbnomics_whitelist_controlled.json `
  --dbnomics-whitelist-tiers production gold_candidate silver_candidate `
  --dbnomics-raw-root data_raw_dbnomics `
  --dbnomics-bronze-root data_bronze_dbnomics `
  --dbnomics-silver-root data_silver_dbnomics `
  --overwrite
```

## Note
`dbnomics-discover` reste disponible pour explorer, mais ne doit pas être utilisé comme étape de production.
