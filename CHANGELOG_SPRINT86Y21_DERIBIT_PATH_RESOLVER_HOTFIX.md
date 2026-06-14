# Sprint 86Y.2.1 — Deribit Path Resolver Hotfix

Corrige la résolution du fichier Silver Deribit Historical Options utilisé par le stage post-OKX.

## Problème
Le global pipeline lançait bien le stage `deribit_advanced_flow_results`, mais échouait si le dossier `data_silver_deribit_options_history` avait été généré dans un autre sprint/workdir.

## Correctif
- recherche stricte du fichier attendu `YYYY-MM-DD_YYYY-MM-DD_exclusive` ;
- support des chemins absolus et relatifs ;
- recherche dans les dossiers frères du workspace quand les données Deribit ont été produites par un sprint précédent ;
- message d'erreur enrichi avec chemins testés.

## Validation attendue
Le pipeline doit produire un fichier final enrichi Deribit du type :

`data_silver_global_deribit_advanced_flow/.../silver_merged_BTCUSDT_1h_2023-01_deribit_advanced.parquet`

avec des colonnes `deribit_opt_hist_*` et aucune colonne `_x/_y`.
