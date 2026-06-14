# Sprint 85E.3 — Governance JSON Consistency

Ajout d’alias JSON publics pour aligner les exports avec le Markdown et les checks CLI :

- `excluded_from_gold` -> alias de `non_ml_safe`
- `excluded_from_ml` -> alias de `non_ml_safe`
- `realtime_only_datasets` -> alias de `realtime_only`
- `snapshot_only_datasets` -> alias de `snapshot_only`
- `non_pit_safe_datasets` -> alias de `non_pit_safe`
- `historical_limited_or_unknown_datasets` -> alias de `historical_limited`
- `high_operational_cost_datasets` -> alias de `high_operational_cost`

Les anciennes clés sont conservées pour compatibilité.
