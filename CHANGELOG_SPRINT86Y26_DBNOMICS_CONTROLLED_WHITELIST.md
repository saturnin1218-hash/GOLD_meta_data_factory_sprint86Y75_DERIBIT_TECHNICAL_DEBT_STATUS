# Sprint 86Y.2.6 — DBnomics Controlled Whitelist Production

## Décision
DBnomics est maintenu comme source native `fetch → raw → bronze → silver → merge`, mais la production globale ne doit pas dépendre d'une découverte sémantique automatique.

## Ajouts
- `config/dbnomics_whitelist_controlled.json`
- `dbnomics-whitelist-validate`
- loader whitelist avec support `enabled=false`
- `dbnomics-discover` marqué comme outil exploratoire uniquement

## Politique
- Production: whitelist contrôlée uniquement.
- Exploration: `dbnomics-discover`, hors pipeline Gold/ML.
