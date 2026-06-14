# Sprint 86Y.6.2 — DBnomics Auto-Wiring Into Global Pipeline

## Objectif
DBnomics ne doit plus nécessiter un Silver préexistant ou un merge manuel. Le pipeline global peut désormais résoudre automatiquement la whitelist contrôlée `config/dbnomics_whitelist_controlled.json`, exécuter DBnomics `fetch -> raw -> bronze -> silver`, puis injecter le Silver DBnomics dans le Silver Global.

## Modifications
- `global-cross-exchange-e2e --include-dbnomics` utilise automatiquement `config/dbnomics_whitelist_controlled.json` si `--dbnomics-whitelist` n'est pas fourni.
- Les tiers acceptés par défaut incluent désormais `gold_candidate`, `silver_candidate`, `gold`, `production`.
- Le stage DBnomics explicite un skip propre si aucune série n'est résolue.
- Le mécanisme existant `dbnomics_e2e` reste utilisé : aucune étape externe n'est requise.

## Commande cible
```powershell
python run.py global-cross-exchange-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --include-dbnomics `
  --dbnomics-mode required `
  --dbnomics-whitelist config\dbnomics_whitelist_controlled.json `
  --dbnomics-raw-root data_raw_dbnomics_core16 `
  --dbnomics-bronze-root data_bronze_dbnomics_core16 `
  --dbnomics-silver-root data_silver_dbnomics_core16 `
  --dbnomics-output-root data_silver_global_dbnomics_core16 `
  --dbnomics-publication-lag 1D `
  --overwrite
```

## Note
La commande dédiée `dbnomics-silver-global-merge` reste un outil de diagnostic/manual merge. La production doit privilégier `global-cross-exchange-e2e --include-dbnomics`.
