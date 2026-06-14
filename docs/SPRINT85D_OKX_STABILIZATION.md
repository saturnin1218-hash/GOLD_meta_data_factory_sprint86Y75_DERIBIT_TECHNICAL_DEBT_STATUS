# Sprint 85D — OKX Stabilization

## Objectif
Stabiliser OKX sur le même modèle que Bybit 85C.1 :

- RAW → Bronze
- Silver merge optionnel via `--silver-root`
- `--output-root` explicite
- `--skip-silver`
- normalisation UX des périodes (`1h -> 1H`, `4h -> 4H`, `1d -> 1D`)
- correction pandas `8H` → `8h`

## Commande RAW → Bronze uniquement

```powershell
python run.py okx-e2e `
  --symbol BTCUSDT `
  --period 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --datasets funding_rate_history open_interest_history_daily mark_price_history index_price_history `
  --raw-root data_raw_okx85d `
  --bronze-root data_bronze_okx85d `
  --skip-silver `
  --overwrite
```

## Commande avec Silver

Créer d'abord le Silver Binance de base puis :

```powershell
python run.py okx-e2e `
  --symbol BTCUSDT `
  --period 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --datasets funding_rate_history open_interest_history_daily mark_price_history index_price_history `
  --raw-root data_raw_okx85d `
  --bronze-root data_bronze_okx85d `
  --silver-root data_silver_binance `
  --output-root data_silver_okx85d `
  --overwrite
```

## Silver features attendues

- `okx_funding_rate`
- `okx_realized_funding_rate`
- `okx_oi_daily_usd` ou `okx_open_interest` selon dataset OI choisi
- `okx_mark_price_close`
- `okx_index_price_close`
- `okx_mark_index_basis`
- `okx_mark_index_basis_pct`
- `okx_open_interest_delta` si `open_interest_history` est utilisé

## Note gouvernance

`open_interest_history_daily` est le choix recommandé pour backfill historique.
`open_interest_history` peut être utilisé mais OKX/Rubik est souvent une fenêtre rolling/latest : à considérer comme live/near-live plutôt qu'historique profond.
