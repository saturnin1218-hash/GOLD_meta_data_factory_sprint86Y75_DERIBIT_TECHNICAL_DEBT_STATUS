# Sprint 86Y.7.1 — DBnomics Canonical Path Wiring Fix

## Objectif
Corriger le cas où `global-cross-exchange-e2e` exécute bien le stage DBnomics source E2E et produit `data_silver_dbnomics/silver_dbnomics_factors_START_END.parquet`, mais où le stage de merge final ne reçoit pas explicitement ce fichier et peut résoudre un mauvais root legacy ou signaler à tort `no_dbnomics_factor_file_found`.

## Correctifs
- Le stage global conserve maintenant `dbnomics_factor_file_for_merge`.
- Si `dbnomics-e2e` produit un Silver DBnomics OK, son `output_path` est transmis explicitement au merge DBnomics final.
- Le message d'erreur différencie désormais :
  - fichier canonique manquant ;
  - fichier chargé mais vide ;
  - fichier chargé mais sans ligne PIT utilisable sur la fenêtre demandée.

## Tests
- Ajout `tests/test_sprint86y71_dbnomics_canonical_path_wiring.py`.
- Test de priorité du `factor_file` explicite sur un root legacy erroné.
- Test de message précis quand le fichier existe mais ne contient aucune ligne PIT compatible.

## Note PIT
Sur une fenêtre très courte comme 2024-01-01 → 2024-02-01, certaines séries mensuelles/trimestrielles peuvent être correctement produites mais non injectées si leur `available_at` PIT est postérieur à la fenêtre cible. Ce n'est pas une erreur de chemin ; c'est une contrainte causale.
