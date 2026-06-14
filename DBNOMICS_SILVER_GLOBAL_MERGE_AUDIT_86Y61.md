# Sprint 86Y.6.1 — DBnomics → Silver Global Merge Wiring Audit

## Diagnostic

Le dépôt contenait déjà une fonction de merge DBnomics vers Silver Global :

- `src/meta_data_factory/normalization/dbnomics_silver.py`
- fonction : `merge_dbnomics_to_silver(...)`

Le câblage existait également dans `global-cross-exchange-e2e` via :

- `--include-dbnomics`
- `--dbnomics-mode {required,optional,off}`
- `--dbnomics-root`
- `--dbnomics-output-root`
- `--dbnomics-tolerance`

Mais il manquait une commande directe et simple pour tester uniquement :

```text
Silver Global existant
  + Silver DBnomics Core16
  → Silver Global enrichi DBnomics
```

## Correction ajoutée

Ajout d'une commande CLI dédiée :

```text
dbnomics-silver-global-merge
```

Elle appelle directement `merge_dbnomics_to_silver(...)` sans relancer tout l'orchestrateur global.

## Commande test recommandée

```powershell
python run.py dbnomics-silver-global-merge `
  --symbol BTCUSDT `
  --interval 1h `
  --date-token 2024-01 `
  --base-silver-root data_silver `
  --base-suffix okx `
  --dbnomics-root data_silver_dbnomics_core16 `
  --output-root data_silver_global_dbnomics_core16 `
  --start 2010-01-01 `
  --end 2026-01-01 `
  --tolerance 370D `
  --overwrite
```

Si le Silver Global de base est issu du flux Deribit Advanced, utiliser :

```powershell
--base-suffix deribit_advanced
```

## Résultat attendu

Un fichier :

```text
data_silver_global_dbnomics_core16\BTCUSDT\1h\2024\01\silver_merged_BTCUSDT_1h_2024-01_dbnomics.parquet
```

contenant les colonnes DBnomics Core16 avec merge backward-asof PIT-safe.
