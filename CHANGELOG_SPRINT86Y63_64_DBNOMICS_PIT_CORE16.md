# Sprint 86Y.6.3 + 86Y.6.4 — DBnomics PIT Frequency-Aware + Core16 Smoke Validation

## 86Y.6.3 — PIT frequency-aware

La règle DBnomics précédente `available_at = timestamp + publication_lag` est remplacée par une politique conservatrice dépendante de la fréquence :

- Daily : observation date + lag quotidien CLI (`--publication-lag`, défaut `1D`)
- Monthly : fin de mois + 30D
- Quarterly : fin de trimestre + 45D
- Annual : fin d'année + 90D

Objectif : éviter le leakage macro provoqué par les séries mensuelles/trimestrielles parsées au premier jour de période.

## 86Y.6.4 — Core16 smoke validation

Nouvelle commande :

```powershell
python run.py dbnomics-core16-smoke `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --start 2020-01-01 `
  --end 2026-01-01 `
  --raw-root data_raw_dbnomics_core16 `
  --bronze-root data_bronze_dbnomics_core16 `
  --silver-root data_silver_dbnomics_core16 `
  --output reports\dbnomics_core16_smoke.json `
  --overwrite `
  --fail-on-empty
```

Le rapport produit par série :

- `series_id`
- `fetch_status`
- `bronze_status`
- `rows`
- `min_date`
- `max_date`
- `frequency`
- `nan_rate`
- `status`

## Fichiers modifiés

- `src/meta_data_factory/sources/dbnomics.py`
- `src/meta_data_factory/cli.py`
- `tests/test_sprint86y63_64_dbnomics_pit_core16.py`

## Test local

```powershell
$env:PYTHONPATH="src"
pytest -q tests\test_sprint86y63_64_dbnomics_pit_core16.py
```

Résultat dans l'environnement d'audit : `1 passed, 1 skipped` car `pyarrow` n'est pas installé dans le conteneur. Avec les dépendances projet installées, le test smoke parquet doit s'exécuter.
