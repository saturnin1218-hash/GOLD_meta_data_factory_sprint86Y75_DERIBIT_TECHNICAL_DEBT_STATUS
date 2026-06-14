# Sprint 86Y.1 — Deribit Historical Expansion

## Ajouté

- Commande `deribit-options-historical-expansion`.
- Découpage historique `monthly` ou `yearly`.
- Mode `--dry-run` pour générer un plan sans API.
- Reprise automatique par Silver mensuel existant.
- Manifest global `deribit_options_historical_expansion_*.manifest.json`.
- Garde-fou de gouvernance : Deribit Settlements explicitement exclu.
- Tests dédiés : `tests/test_sprint86y1_deribit_historical_expansion.py`.

## Objectif

Augmenter la couverture Deribit Options avant le Predictive Feature Audit / ML.
