# Sprint 86W.2.1 — Deribit Advanced Flow Auto-Wiring

## Objectif
Automatiser la séquence Deribit Options History Advanced Flow :

1. Raw Deribit options history
2. Bronze Deribit options history
3. Silver Deribit Options Advanced Flow
4. Injection PIT-safe dans Silver Global/base

## Nouvelle commande

```powershell
python run.py deribit-options-advanced-flow-auto-e2e `
  --symbol BTCUSDT `
  --currency BTC `
  --interval 1h `
  --date-token 2024-01 `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --base-silver-root data_silver `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --output-root data_silver_global_deribit_options `
  --overwrite
```

## Gouvernance
- Merge `backward` PIT-safe.
- Le Gold n'est pas modifié.
- Le Silver base reste un prérequis explicite.
- La commande échoue si le Silver base est absent.

## Validation attendue
- `status = ok`
- `negative_age_count = 0`
- `matched_rows > 0`
- output sous `data_silver_global_deribit_options/...`
