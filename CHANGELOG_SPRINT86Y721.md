# Sprint 86Y.7.2.1 — Silver Layer Canonical Resolver Repair

## Objectif
Réparer la chaîne post macro/yfinance/DefiLlama pour que les stages Bybit et OKX consomment le vrai Silver enrichi partitionné au lieu d'un chemin legacy plat.

## Correctifs
- `bybit_silver._base_silver_path` résout désormais les artifacts enrichis partitionnés :
  - `silver_yfinance_merged_*`
  - `silver_defillama_merged_*`
  - `silver_dune_merged_*`
  - `silver_merged_*`
- `okx_silver._base_silver_path` résout désormais les artifacts partitionnés en priorité :
  - `silver_merged_*_bybit`
  - `silver_yfinance_merged_*`
  - `silver_defillama_merged_*`
  - `silver_dune_merged_*`
  - `silver_merged_*`
- Ajout d'un fallback générique dans le dossier `<root>/<SYMBOL>/<interval>/<YYYY>/<MM>/`.

## Tests
- Ajout `tests/test_sprint86y721_silver_layer_canonical_resolver.py`.
- Validation locale : `9 passed, 3 skipped` sur les tests Bybit/OKX/résolveur.

## Impact
Le `global-cross-exchange-e2e` peut maintenant chaîner :

Binance/Macro/DefiLlama/yfinance → Bybit → OKX → Deribit → DBnomics

sans échouer sur les chemins legacy `silver_BTCUSDT_1h_YYYY-MM.parquet`.
