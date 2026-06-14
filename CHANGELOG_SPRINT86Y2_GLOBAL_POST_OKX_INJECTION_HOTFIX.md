# Sprint 86Y.2 — Global Post-OKX Injection Hotfix

## Objectif
Corriger le câblage post-OKX de `global-cross-exchange-e2e` afin que les flags :

- `--include-deribit-advanced-flow`
- `--include-dbnomics`

produisent réellement un Silver final enrichi, et pas seulement un fichier OKX inchangé.

## Corrections

- Injection Deribit post-OKX via le Silver historique existant `data_silver_deribit_options_history`.
- Fenêtre mensuelle calculée depuis `date_token` pour éviter de réutiliser la période globale complète à chaque mois.
- Alias stable écrit sous :
  `silver_merged_<SYMBOL>_<INTERVAL>_<YYYY-MM>_deribit_advanced.parquet`.
- Le stage DBnomics peut désormais prendre ce fichier alias comme base effective.
- Le payload global expose maintenant :
  - `final_output_root`
  - `okx_output_root`
  - `deribit_advanced_flow_results`
  - `dbnomics_results`
- Correction de la sémantique `optional` : `--include-*` n'est plus traité comme `required`.
- Garde-fou maintenu : aucune colonne `_x` / `_y` ne doit survivre au merge Deribit.

## Test

```powershell
python -m pytest tests\test_sprint86y2_global_post_okx_injection_hotfix.py -q
```

Sur un environnement sans moteur Parquet, le test est skipped proprement.
