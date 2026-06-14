# Sprint 85D.6 — Global Capability Governance Audit

Commande maîtresse :

```powershell
python run.py governance-global-audit
```

Elle agrège `config/source_capabilities.yml` et produit :

- `reports/governance_global_audit.json`
- `reports/governance_global_audit.md`

## Commandes utiles

Audit global avec écritures :

```powershell
python run.py governance-global-audit `
  --output-json reports\governance_global_audit.json `
  --output-md reports\governance_global_audit.md
```

Audit global sans écrire :

```powershell
python run.py governance-global-audit --no-write
```

Audit limité à certaines sources :

```powershell
python run.py governance-global-audit `
  --sources okx bybit dune
```

Mode strict CI :

```powershell
python run.py governance-global-audit --fail-on-warning
```

## Champs principaux

- `governance_score`
- `ml_safe`
- `snapshot_only`
- `non_pit_safe`
- `historical_limited_or_unknown`
- `warnings`
- `excluded_from_ml`

Le rapport Markdown résume les sources, les datasets exclus du ML/Gold backtest et les warnings capability.
