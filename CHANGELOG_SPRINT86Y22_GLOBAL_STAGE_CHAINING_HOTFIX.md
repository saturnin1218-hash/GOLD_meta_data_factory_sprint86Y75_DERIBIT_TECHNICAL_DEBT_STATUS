# Sprint 86Y.2.2 — Global Stage Chaining Hotfix

## Problème
Le stage post-OKX écrivait le Silver final sous le nom :

`silver_merged_<SYMBOL>_<INTERVAL>_<YYYY-MM>_okx.parquet`

mais le stage Deribit cherchait l'ancien nom non suffixé :

`silver_merged_<SYMBOL>_<INTERVAL>_<YYYY-MM>.parquet`

Résultat : Deribit échouait avec `Silver base introuvable`, puis DBnomics échouait à son tour car le fichier Deribit enrichi n'existait pas.

## Correctif
Le resolver du Silver de base Deribit consomme maintenant les artifacts dans cet ordre :

1. `_okx.parquet`
2. `_bybit.parquet`
3. artifacts Deribit/Dune/YFinance/DefiLlama legacy
4. Silver Binance non suffixé

## Validation
Ajout du test :

`tests/test_sprint86y22_global_stage_chaining_hotfix.py`

Ce test vérifie que le merge Deribit consomme bien un fichier `_okx.parquet` et préserve les colonnes OKX.
