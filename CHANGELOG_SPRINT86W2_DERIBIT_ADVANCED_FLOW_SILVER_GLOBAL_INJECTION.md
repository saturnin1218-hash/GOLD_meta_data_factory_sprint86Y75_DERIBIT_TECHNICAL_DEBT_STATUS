# Sprint 86W.2 — Deribit Advanced Flow Silver Global Injection

## Objectif
Injecter les features `deribit_opt_hist_*` avancées validées en Sprint 86W.1 dans un Silver Global/base existant, sans modifier le Gold ni les modèles ML.

## Commande ajoutée

```powershell
python run.py deribit-options-advanced-flow-silver-global-merge `
  --symbol BTCUSDT `
  --currency BTC `
  --interval 1h `
  --date-token 2024-01 `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --base-silver-root <racine_silver_global_ou_base> `
  --options-silver-root data_silver_deribit_options_history `
  --output-root data_silver_global_deribit_options `
  --overwrite
```

## Comportement
- Localise automatiquement le Silver Deribit options history si `--options-silver-path` n'est pas fourni.
- Réutilise le merge PIT-safe existant `merge_deribit_options_history_simple_silver`.
- Merge `pd.merge_asof` backward, avec tolérance configurable.
- Empêche l'apparition de colonnes alpha interdites et de future leakage via les garde-fous existants.
- Écrit un manifest avec lineage, coverage, matched rows et negative age count.

## Gouvernance
- `pit_safe = true`
- `feature_group = deribit_options_advanced_flow`
- Gold et registry ML non modifiés dans ce sprint.

## Validation attendue
Le Silver de sortie doit contenir les colonnes validées en 86W.1, notamment :
- `deribit_opt_hist_iv_p90`
- `deribit_opt_hist_iv_max`
- `deribit_opt_hist_block_trade_ratio`
- `deribit_opt_hist_combo_trade_ratio`
- `deribit_opt_hist_liquidation_ratio`
- `deribit_opt_hist_premium_vs_mark_mean`
- `deribit_opt_hist_buy_sell_imbalance`
- `deribit_opt_hist_tick_direction_imbalance`
