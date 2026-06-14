# Sprint 86Y.7.0 — Deribit Historical Period Alignment

## Objectif
Empêcher le stage Deribit Advanced Flow du pipeline global de merger un fichier Simple Silver Deribit issu d'une autre période que le mois traité.

## Correctifs
- Le résolveur Deribit Simple Silver exige désormais un fichier exact `START_END_exclusive`.
- Les fallbacks vers un autre mois sont explicitement ignorés et reportés dans l'erreur.
- Le stage global Deribit Advanced Flow construit automatiquement le Simple Silver exact `[month_start, month_end)` si le fichier exact manque.
- Le résultat du stage expose `period_alignment` avec `reused_exact` ou `built_exact`.

## Tests
- `tests/test_sprint86y70_deribit_period_alignment.py`
- Validation locale ciblée : `4 passed`
- Non-régression Deribit global : `1 passed, 3 skipped` selon dépendances parquet.
