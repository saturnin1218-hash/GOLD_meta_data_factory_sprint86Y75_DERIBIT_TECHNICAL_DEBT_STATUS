# Commandes — Sprint 86Y.7.3 Deribit USDC Linear Options Asset Resolver

## Test SOL 2 mois après patch

Important : utiliser `--overwrite` au moins une fois pour remplacer les anciens fichiers SOL no-data.

```powershell
python run.py deribit-options-historical-expansion `
  --currency SOL `
  --symbol SOLUSDT `
  --interval 1h `
  --start 2025-01-01 `
  --end 2025-03-01 `
  --window monthly `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --manifest-root manifests\deribit_options_historical_expansion `
  --overwrite
```

## Test XRP 2 mois

```powershell
python run.py deribit-options-historical-expansion `
  --currency XRP `
  --symbol XRPUSDT `
  --interval 1h `
  --start 2025-01-01 `
  --end 2025-03-01 `
  --window monthly `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --manifest-root manifests\deribit_options_historical_expansion `
  --overwrite
```

## Test BNB 2 mois

```powershell
python run.py deribit-options-historical-expansion `
  --currency BNB `
  --symbol BNBUSDT `
  --interval 1h `
  --start 2025-01-01 `
  --end 2025-03-01 `
  --window monthly `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --manifest-root manifests\deribit_options_historical_expansion `
  --overwrite
```

## Champs à vérifier dans le manifest

```text
asset_routing.api_currency = USDC
asset_routing.instrument_prefix = SOL_USDC- / XRP_USDC- / BNB_USDC-
raw.row_count > 0
bronze.instrument_count > 0
silver.trade_count > 0
silver.coverage_fraction > 0
```
