# Sprint 85D.5 — Capability Audit Filters

Ce sprint ajoute réellement les filtres CLI qui étaient prévus pour `source-capability-audit`.

## Commandes principales

```powershell
python run.py source-capability-audit `
  --source okx `
  --only-non-ml-safe
```

```powershell
python run.py source-capability-audit `
  --source okx `
  --only-snapshot
```

```powershell
python run.py source-capability-audit `
  --source okx `
  --only-non-pit
```

## Sémantique

- `--only-non-ml-safe` : conserve les datasets non recommandés pour ML/Gold backtest.
- `--only-snapshot` : conserve uniquement les datasets snapshot-only.
- `--only-non-pit` : conserve uniquement les datasets explicitement non PIT-safe.

Les filtres peuvent être combinés : le résultat garde les datasets correspondant à au moins un filtre demandé.
