# Sprint 86Y.5A.4 — DBnomics Raw-to-Bronze Parser Fix

## Problème corrigé

Le fetch DBnomics téléchargeait correctement les JSON v22, mais le passage Raw → Bronze retournait `no_rows_in_window`.

Cause : le parser cherchait les observations au mauvais niveau. Les réponses DBnomics v22 single-series stockent les observations dans :

```json
{
  "series": {
    "docs": [
      {
        "period": [...],
        "value": [...]
      }
    ]
  }
}
```

L'ancien parser enveloppait `payload["series"]` comme un document unique et ne descendait donc jamais dans `series.docs[0]`.

## Correction

Fichier modifié :

```text
src/meta_data_factory/sources/dbnomics.py
```

Ajouts :

- `_dbnomics_docs(payload)` : extraction robuste de `series.docs`.
- `_period_to_timestamp(period)` : parsing explicite des périodes DBnomics, notamment `1999-Q1`.
- `_extract_observations(...)` : lecture robuste de `period/value`, `periods/values` et `observations`.
- Bronze manifest passé en `dbnomics_bronze_v2` avec `parser_fix=series.docs[0].period/value`.

## Impact attendu

La commande :

```powershell
python run.py dbnomics-e2e `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --start 2010-01-01 `
  --end 2026-01-01 `
  --raw-root data_raw_dbnomics_core16 `
  --bronze-root data_bronze_dbnomics_core16 `
  --silver-root data_silver_dbnomics_core16 `
  --publication-lag 1D `
  --overwrite
```

doit maintenant produire des fichiers Bronze non vides, puis un Silver DBnomics non vide.
