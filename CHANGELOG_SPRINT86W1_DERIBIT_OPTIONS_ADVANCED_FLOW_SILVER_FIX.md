# Sprint 86W.1 — Deribit Options Advanced Flow Silver Aggregator Fix

## Objectif
Brancher dans le Silver `deribit-options-history-e2e` les champs avancés déjà présents en RAW/Bronze Deribit Options History.

## Diagnostic corrigé
Les champs suivants étaient présents en RAW et Bronze mais absents du Silver :

- `iv`
- `mark_price`
- `price`
- `direction`
- `tick_direction`
- `block_trade_id`
- `block_trade_leg_count`
- `combo_id`
- `combo_trade_id`
- `liquidation`

## Correctif
Le builder `build_deribit_options_history_simple_silver` agrège désormais ces champs par barre horaire PIT-safe.

## Nouvelles colonnes attendues

- `deribit_opt_hist_iv_mean`
- `deribit_opt_hist_iv_p90`
- `deribit_opt_hist_iv_max`
- `deribit_opt_hist_premium_vs_mark_mean`
- `deribit_opt_hist_premium_vs_mark_abs_mean`
- `deribit_opt_hist_premium_vs_mark_p90`
- `deribit_opt_hist_block_trade_count`
- `deribit_opt_hist_block_trade_contracts`
- `deribit_opt_hist_block_trade_notional_usd`
- `deribit_opt_hist_block_trade_ratio`
- `deribit_opt_hist_block_trade_notional_ratio`
- `deribit_opt_hist_combo_trade_count`
- `deribit_opt_hist_combo_trade_contracts`
- `deribit_opt_hist_combo_trade_notional_usd`
- `deribit_opt_hist_combo_trade_ratio`
- `deribit_opt_hist_combo_trade_notional_ratio`
- `deribit_opt_hist_liquidation_count`
- `deribit_opt_hist_liquidation_contracts`
- `deribit_opt_hist_liquidation_notional_usd`
- `deribit_opt_hist_liquidation_ratio`
- `deribit_opt_hist_buy_contracts`
- `deribit_opt_hist_sell_contracts`
- `deribit_opt_hist_buy_notional_usd`
- `deribit_opt_hist_sell_notional_usd`
- `deribit_opt_hist_buy_sell_imbalance`
- `deribit_opt_hist_buy_sell_notional_imbalance`
- `deribit_opt_hist_tick_direction_up_count`
- `deribit_opt_hist_tick_direction_down_count`
- `deribit_opt_hist_tick_direction_imbalance`

## Validation locale effectuée

- `python -m py_compile src/meta_data_factory/sources/deribit/options_history.py` : OK.
- Test parquet complet non exécuté dans l'environnement de génération car `pyarrow/fastparquet` absent.

## Commande de validation utilisateur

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

Puis :

```powershell
python -c "import pandas as pd, glob; f=glob.glob('data_silver_deribit_options_history\\**\\*.parquet', recursive=True)[-1]; df=pd.read_parquet(f); print([c for c in df.columns if 'block' in c or 'combo' in c or 'iv_p90' in c or 'premium' in c or 'imbalance' in c or 'liquidation' in c])"
```
