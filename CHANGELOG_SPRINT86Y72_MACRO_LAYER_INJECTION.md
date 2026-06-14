# Sprint 86Y.7.2 — Macro Layer Injection

## Objectif

Réintégrer dans le profil moderne `global-cross-exchange-e2e` les couches macro/data externes qui étaient déjà disponibles dans le dépôt mais ignorées par le profil allégé `market_cross_exchange_85e` :

- FRED / ALFRED via `--macro-series` et `--macro-source`
- DefiLlama via `--defillama-datasets`
- yfinance via `--yfinance-tickers`

## Changements

- Ajout d'un helper `_run_macro_layer_for_market_global()` :
  - route les séries vers ALFRED/FRED/AUTO,
  - matérialise les RAW macro,
  - écrit les Bronze macro par mois,
  - transmet au Silver Binance les paramètres `macro_series`, `macro_dataset`, `macro_tolerance`, `macro_publication_lag`.

- Ajout d'un helper `_run_defillama_yfinance_layers_for_market_global()` :
  - exécute DefiLlama raw→bronze→silver global,
  - exécute yfinance raw→bronze→silver global,
  - place ces couches entre le Silver Binance/Macro et Bybit/OKX.

- Le merge Bybit utilise désormais la racine réellement enrichie par Macro/DefiLlama/yfinance au lieu de toujours repartir de `data_silver`.

- Le payload final expose :
  - `macro_result`,
  - `defillama_result`,
  - `defillama_silver_results`,
  - `yfinance_result`,
  - `yfinance_silver_results`,
  - `macro_defillama_yfinance_effective_root`.

## Validation locale

- `python -m py_compile src/meta_data_factory/cli.py` : OK
- `pytest -q tests/test_sprint51_defillama_adapter.py tests/test_sprint30_macro_fred.py tests/test_sprint75_global_cross_exchange_orchestrator.py -q` : 6 passed, 3 skipped

Les tests yfinance dépendants de Parquet n'ont pas pu être exécutés dans l'environnement local faute de moteur `pyarrow/fastparquet`, comme observé lors des sprints précédents.
