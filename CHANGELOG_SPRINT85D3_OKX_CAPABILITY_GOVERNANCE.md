# Sprint 85D.3 — OKX Capability Governance

## Ajouts

- `config/source_capabilities.yml` : matrice de capacités par source/dataset.
- `config/feature_governance/gold_capability_policy.yml` : hooks d'exclusion Gold/ML.
- Nouveau CLI `source-capability-audit`.
- Module `meta_data_factory.governance.source_capabilities`.

## Objectif

Empêcher les datasets non historiques, snapshot-only ou non PIT-safe d'entrer automatiquement dans Gold/ML.

## Exemple

```powershell
python run.py source-capability-audit `
  --source okx `
  --output-path reports/capability_okx.json
```

## Résultat attendu

OKX funding et OKX OI sont signalés comme non recommandés pour ML historique tant que leur profondeur historique réelle n'est pas validée.
