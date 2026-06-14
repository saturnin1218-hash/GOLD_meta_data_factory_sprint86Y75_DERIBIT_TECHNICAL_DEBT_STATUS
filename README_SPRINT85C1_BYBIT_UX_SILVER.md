# Sprint 85C.1 — Bybit UX + Silver Integration

## Correctifs

- `bybit-e2e` accepte maintenant `--silver-root`, `--output-root`, `--skip-silver`, `--tolerance`, `--reuse-silver`.
- `bybit-e2e` peut enchaîner RAW → Bronze → Silver en une seule commande si `--silver-root` est fourni.
- Normalisation automatique des intervalles Bybit :
  - `1h` → `60` pour les endpoints kline Bybit
  - `4h` → `240`
  - `1d` → `D`
  - OI conserve un `intervalTime` compatible (`60` ou `1h` → `1h`).
- Ajout du champ `bybit_interval` dans le RAW pour audit.

## Commande RAW → Bronze seulement

```powershell
python run.py bybit-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --datasets funding_history open_interest_history mark_price_kline index_price_kline `
  --raw-root data_raw_bybit85c1 `
  --bronze-root data_bronze_bybit85c1 `
  --overwrite
```

## Commande RAW → Bronze → Silver

Pré-requis : un Silver Binance de base existe dans `data_silver_binance`.

```powershell
python run.py bybit-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --datasets funding_history open_interest_history mark_price_kline index_price_kline `
  --raw-root data_raw_bybit85c1 `
  --bronze-root data_bronze_bybit85c1 `
  --silver-root data_silver_binance `
  --output-root data_silver_bybit85c1 `
  --overwrite
```
