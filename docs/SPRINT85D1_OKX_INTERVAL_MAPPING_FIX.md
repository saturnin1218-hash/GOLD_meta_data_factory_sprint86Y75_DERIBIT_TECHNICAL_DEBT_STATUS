# Sprint 85D.1 — OKX Interval Mapping Fix

Correctif ciblé du bug `NameError: _binance_interval_from_okx_period is not defined` pendant `okx-e2e` avec merge Silver.

## Correction

Ajout dans `src/meta_data_factory/cli.py` de `_binance_interval_from_okx_period(period)` pour convertir les périodes OKX vers l'intervalle Silver/Binance :

- `1h` / `1H` -> `1h`
- `4h` / `4H` -> `4h`
- `1d` / `1D` -> `1d`

## Commande test

```powershell
python run.py okx-e2e `
  --symbol BTCUSDT `
  --period 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --datasets `
    funding_rate_history `
    open_interest_history `
    mark_price_history `
    index_price_history `
  --raw-root data_raw_okx85d `
  --bronze-root data_bronze_okx85d `
  --silver-root data_silver_binance85d `
  --output-root data_silver_okx85d `
  --overwrite
```

## Validation locale

```bash
PYTHONPATH=src pytest -q tests/test_sprint85d_okx_stabilization.py
```

Résultat attendu dans cet environnement : `3 passed, 1 skipped`.
