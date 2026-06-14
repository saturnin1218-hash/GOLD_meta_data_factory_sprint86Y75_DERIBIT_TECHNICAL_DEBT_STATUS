# Global Capability Governance Audit

Status: **warning**
Governance score: **71.17/100**
Sources: **8**
Datasets: **29**
Warnings: **6**

## Score breakdown

| Metric | Value |
|---|---:|
| quality_score | 72.41 |
| ml_core_score | 79.31 |
| pit_score | 96.55 |
| historical_score | 72.41 |
| infra_complexity_score | 93.1 |
| microstructure_score | 6.9 |
| realtime_score | 68.97 |
| warning_penalty | 9.0 |
| formula | 0.30*quality + 0.25*ml_core + 0.25*pit + 0.20*historical - warning_penalty |

## Global summary

| Metric | Value |
|---|---:|
| source_count | 8 |
| dataset_count | 29 |
| warning_count | 6 |
| ml_safe | 23 |
| regime_safe | 23 |
| realtime_safe | 20 |
| snapshot_only | 2 |
| non_pit_safe | 1 |
| historical_limited_or_unknown | 8 |
| research_only | 5 |
| high_operational_cost | 2 |
| specialized | 2 |
| microstructure | 2 |
| realtime_only | 3 |
| quality_good_or_excellent | 21 |
| ml_core_or_optional | 23 |
| ml_safe_ratio | 0.7931 |
| snapshot_only_ratio | 0.069 |
| non_pit_safe_ratio | 0.0345 |

## Datasets excluded from ML/Gold core

- `bybit.liquidations`
- `okx.funding_rate_history`
- `okx.open_interest_history`
- `okx.long_short_account_ratio`
- `okx.open_interest_volume`
- `okx.spot_taker_volume`

## Snapshot-only datasets

- `bybit.liquidations`
- `okx.open_interest_history`

## Non PIT-safe datasets

- `okx.open_interest_history`

## Historical limited/unknown datasets

- `bybit.liquidations`
- `okx.funding_rate_history`
- `okx.open_interest_history`
- `okx.long_short_account_ratio`
- `okx.open_interest_volume`
- `okx.spot_taker_volume`
- `deribit.futures_snapshot`
- `deribit.options_snapshot`

## High operational cost datasets

- `binance.aggTrades`
- `binance.bookTicker`

## Specialized datasets

- `binance.aggTrades`
- `binance.bookTicker`

## Microstructure datasets

- `binance.aggTrades`
- `binance.bookTicker`

## Realtime-only datasets

- `bybit.liquidations`
- `okx.funding_rate_history`
- `okx.open_interest_history`

## Sources

### binance

| Metric | Value |
|---|---:|
| dataset_count | 5 |
| ml_safe_count | 5 |
| warning_count | 0 |
| snapshot_only_count | 0 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 0 |
| research_only_count | 2 |
| high_operational_cost_count | 2 |
| specialized_count | 2 |
| microstructure_count | 2 |
| realtime_only_count | 0 |

Specialized datasets:
- `aggTrades`
- `bookTicker`

### bybit

| Metric | Value |
|---|---:|
| dataset_count | 6 |
| ml_safe_count | 5 |
| warning_count | 1 |
| snapshot_only_count | 1 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 1 |
| research_only_count | 0 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 1 |

Excluded from ML/Gold core:
- `liquidations`

### okx

| Metric | Value |
|---|---:|
| dataset_count | 7 |
| ml_safe_count | 2 |
| warning_count | 5 |
| snapshot_only_count | 1 |
| non_pit_safe_count | 1 |
| historical_limited_or_unknown_count | 5 |
| research_only_count | 3 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 2 |

Excluded from ML/Gold core:
- `funding_rate_history`
- `open_interest_history`
- `long_short_account_ratio`
- `open_interest_volume`
- `spot_taker_volume`

### dune

| Metric | Value |
|---|---:|
| dataset_count | 3 |
| ml_safe_count | 3 |
| warning_count | 0 |
| snapshot_only_count | 0 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 0 |
| research_only_count | 0 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 0 |

### deribit

| Metric | Value |
|---|---:|
| dataset_count | 3 |
| ml_safe_count | 3 |
| warning_count | 0 |
| snapshot_only_count | 0 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 2 |
| research_only_count | 0 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 0 |

### defillama

| Metric | Value |
|---|---:|
| dataset_count | 2 |
| ml_safe_count | 2 |
| warning_count | 0 |
| snapshot_only_count | 0 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 0 |
| research_only_count | 0 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 0 |

### macro

| Metric | Value |
|---|---:|
| dataset_count | 2 |
| ml_safe_count | 2 |
| warning_count | 0 |
| snapshot_only_count | 0 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 0 |
| research_only_count | 0 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 0 |

### yfinance

| Metric | Value |
|---|---:|
| dataset_count | 1 |
| ml_safe_count | 1 |
| warning_count | 0 |
| snapshot_only_count | 0 |
| non_pit_safe_count | 0 |
| historical_limited_or_unknown_count | 0 |
| research_only_count | 0 |
| high_operational_cost_count | 0 |
| specialized_count | 0 |
| microstructure_count | 0 |
| realtime_only_count | 0 |

## Capability warnings

- `bybit.liquidations`: data_quality=partial, historical_integrity=snapshot_only, pit_integrity=partial, ml_scope=realtime_only, gold_policy=excluded
- `okx.funding_rate_history`: data_quality=partial, historical_integrity=limited, pit_integrity=partial, ml_scope=realtime_only, gold_policy=excluded
- `okx.open_interest_history`: data_quality=partial, historical_integrity=snapshot_only, pit_integrity=False, ml_scope=realtime_only, gold_policy=excluded
- `okx.long_short_account_ratio`: data_quality=unknown, historical_integrity=unknown, pit_integrity=partial, ml_scope=research, gold_policy=research
- `okx.open_interest_volume`: data_quality=unknown, historical_integrity=unknown, pit_integrity=partial, ml_scope=research, gold_policy=research
- `okx.spot_taker_volume`: data_quality=unknown, historical_integrity=unknown, pit_integrity=partial, ml_scope=research, gold_policy=research
