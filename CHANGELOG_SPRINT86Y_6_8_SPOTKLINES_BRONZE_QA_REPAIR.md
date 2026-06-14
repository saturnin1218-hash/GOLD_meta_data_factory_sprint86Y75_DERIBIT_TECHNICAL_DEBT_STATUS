# Sprint 86Y.6.8 — SpotKlines Bronze QA Repair

## Objectif
Réparer l'échec Bronze QA `spotKlines` observé dans `global-cross-exchange-e2e` (`31/31 qa_failed`) afin de débloquer la génération du Silver Global puis l'injection DBnomics.

## Changements
- Ajout de `spotKlines` au post-processing kline-like du parser Binance.
- Parsing robuste des timestamps Binance Vision epoch ms / epoch s / ISO dans `raw_qa.py`.
- Conversion robuste du timestamp adapté pour les datasets kline-like dans `adapter.py`.
- Test de non-régression dédié : `tests/test_sprint86y68_spotklines_qa.py`.

## Validation locale
```text
pytest -q tests/test_sprint86y68_spotklines_qa.py tests/test_parser_contracts.py::test_parser_reads_valid_klines_headerless_csv tests/test_sprint16_bookticker_spot_defaults.py
5 passed

pytest -q tests/test_sprint10_quote_volume_and_logging.py tests/test_sprint15_e2e_default_datasets.py tests/test_sprint16_bookticker_spot_defaults.py tests/test_sprint86y68_spotklines_qa.py
7 passed
```
