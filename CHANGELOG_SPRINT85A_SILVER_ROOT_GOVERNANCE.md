# Sprint 85A — Silver Root Governance

Objectif : supprimer l'écriture implicite Dune dans `data_silver_dune` lorsque l'utilisateur fournit une racine Silver personnalisée.

## Changements

- `dune-incremental-e2e` : `--output-root` devient optionnel.
- Si `--output-root` est omis, le Silver Dune enrichi est écrit dans `--silver-root` / `--binance-silver-root`.
- `dune-silver-merge` : même comportement de gouvernance.
- `DuneSilverIntegrator` : `output_root=None` signifie désormais `binance_silver_root`.
- Le planner incrémental expose maintenant `silver_output_path` dans les fenêtres planifiées pour faciliter l'audit.
- Les chemins séparés restent possibles via `--output-root` explicite.

## Validation

- `tests/test_sprint85A_silver_root_governance.py` : 3 passed.
- Tests ciblés Dune incrémental 84F/84G/84H + 85A : 5 passed, 2 skipped.
- Tests Gold Dune 84I + 85A : 4 passed, 2 skipped.
