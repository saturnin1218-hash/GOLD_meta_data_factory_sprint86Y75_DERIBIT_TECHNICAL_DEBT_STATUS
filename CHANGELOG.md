# Changelog

## 0.1.1 - Sprint 13 Windows Stable

### Ajouts et durcissements
- lock par artefact dans `fetcher.py`
- stale lock recovery dans `utils/locking.py`
- suppression de l'imputation silencieuse dans `adapter.py`
- QA raw explicite sur colonnes manquantes / imputées dans `raw_qa.py`
- exceptions métier plus propres dans `pipeline_full.py`
- assertions et logs renforcés dans `silver_merge.py`
- écriture bronze plus stricte avec validation post-write et hash SHA-256
- parser Binance Vision multi-layout plus robuste

### Compatibilité Windows
- suite de tests validée sous Windows avec `35 passed, 1 skipped`
- `test_cross_process_lock` ignoré sous Windows pour éviter un blocage du harness pytest


## Sprint 54.1 — Test-suite hotfix

- Tests historiques alignés sur la sémantique half-open `[start, end)`.
- Parser DefiLlama stablecoins: normalisation de la colonne brute `date` quand l'API mélange Unix days numériques et chaînes numériques.
- Objectif: `pytest -q` local ne doit plus échouer sur les tests Sprint 22/26/53.2.

## Sprint 86Y.15 — Generic CEX Netflow Production Candidate

- Added `config/dune/sql/generic_cex_netflow.sql`.
- Added `generic_cex_netflow` to `config/dune/dune_metrics.yml`.
- Added `generic_cex_netflow` to Dune core metric registry.
- Scope: BTC native CEX netflow + EVM stablecoin CEX netflow by chain and asset.
- Marked economic normalization as deferred technical debt `DT-DUNE-001`.
- Kept legacy `btc_cex_netflow` and `eth_cex_netflow` for benchmark/migration safety.


## Sprint 86Y.15.1 — Generic CEX Netflow Split Queries

- Replaced the monolithic `generic_cex_netflow` production path with split metrics:
  - `generic_cex_netflow_btc`
  - `generic_cex_netflow_<chain>_stablecoins` for ethereum/arbitrum/base/optimism/polygon/avalanche_c/bnb.
- All split SQL files emit the same logical `metric_name = generic_cex_netflow` and dimensions `chain + asset`.
- The monolithic `generic_cex_netflow` SQL is retained as `research_only_timeout_risk` and is not Gold/ML eligible.
- DT-DUNE-001 remains open for economic normalization (`value_usd` for native assets, market-cap ratios, z-scores).


## Sprint 86Y.15.2 — Ethereum Stablecoin Split

- Split `generic_cex_netflow_ethereum_stablecoins` into one SQL per stablecoin: USDT, USDC, DAI, FDUSD, TUSD.
- Marked the monolithic Ethereum stablecoin query as `deprecated_timeout_split_in_86Y15_2`.
- All split queries keep `metric_name = generic_cex_netflow` and dimensions `chain + asset`.
- Technical debt DT-DUNE-001 remains: economic normalization beyond USD/native is deferred.

## Sprint 75B.5 — OKX OI Daily Pagination Repair

- Implémente la pagination `begin/end + end=<oldest_ts-1>` pour `open_interest_history_daily`.
- Réutilise la logique validée du Sprint 75B.4 sur `/api/v5/rubik/stat/contracts/open-interest-history`.
- Inscrit la rétention observée de l'OI 1H OKX dans le `pit_note` et la gouvernance : BTCUSDT 1H disponible depuis `2026-04-15 08:00 UTC` lors du test du 14/06/2026.
- Objectif de validation : obtenir environ 731 lignes Daily sur `2024-01-01 → 2026-01-01`, ou documenter la première date réellement disponible si OKX applique une rétention plus courte.
