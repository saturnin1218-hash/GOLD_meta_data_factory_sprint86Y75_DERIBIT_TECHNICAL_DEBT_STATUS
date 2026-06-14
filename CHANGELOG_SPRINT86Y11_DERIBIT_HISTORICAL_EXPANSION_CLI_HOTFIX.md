# Sprint 86Y.1.1 — Deribit Historical Expansion CLI Hotfix

## Correction
- Ajout de `--output-root` comme alias rétro-compatible de `--raw-root` pour la commande `deribit-options-historical-expansion`.
- Ajout de `--coverage-report` pour écrire une copie JSON du manifest de coverage à un chemin explicite.
- Alignement CLI ↔ documentation ↔ commandes utilisateur.

## Validation
```powershell
python -m pytest tests\test_sprint86y1_deribit_historical_expansion.py tests\test_sprint86y11_deribit_historical_expansion_cli_hotfix.py -q
```

Résultat attendu : `5 passed`.
