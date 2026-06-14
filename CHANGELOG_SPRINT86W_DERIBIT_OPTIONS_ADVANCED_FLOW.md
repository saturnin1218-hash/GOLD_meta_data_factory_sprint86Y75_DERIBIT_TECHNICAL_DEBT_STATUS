# Sprint 86W — Deribit Options Advanced Flow Features

## Objectif
Ajouter dans la table `deribit-options-history-features` des métriques avancées issues des champs réellement observés dans `history.deribit.com` :
`iv`, `mark_price`, `tick_direction`, `block_trade_id`, `combo_id`, `combo_trade_id`, `liquidation`, `direction`.

## Ajouts
Nouvelles colonnes `deribit_opt_*` PIT-safe, agrégées uniquement sur la barre clôturée :

- `deribit_opt_iv_p90_observed`
- `deribit_opt_iv_max_observed`
- `deribit_opt_iv_mean_shock_1h`
- `deribit_opt_iv_p90_shock_1h`
- `deribit_opt_block_trade_notional_usd`
- `deribit_opt_block_trade_ratio`
- `deribit_opt_block_trade_notional_ratio`
- `deribit_opt_combo_trade_count`
- `deribit_opt_combo_leg_trade_count`
- `deribit_opt_combo_trade_ratio`
- `deribit_opt_combo_leg_trade_ratio`
- `deribit_opt_liquidation_count`
- `deribit_opt_liquidation_notional_usd`
- `deribit_opt_liquidation_ratio`
- `deribit_opt_tick_up_count`
- `deribit_opt_tick_down_count`
- `deribit_opt_tick_direction_imbalance`
- `deribit_opt_premium_vs_mark_mean`
- `deribit_opt_premium_vs_mark_weighted`
- `deribit_opt_premium_vs_mark_pct_mean`
- `deribit_opt_abs_premium_vs_mark_notional`
- `deribit_opt_premium_vs_mark_shock_1h`
- `deribit_opt_buy_sell_notional_imbalance`

## Gouvernance
- Pas de lookahead : chaque feature est calculée sur `[bar_open_time, timestamp)` puis disponible à `timestamp`.
- Les chocs 1h utilisent seulement la différence avec la barre précédente.
- Pas d'open interest historique options par strike : ce sprint ne prétend pas le reconstruire.
- Les colonnes restent dans la famille `deribit_historical_option_trades` déjà couverte par le préfixe `deribit_opt_`.
