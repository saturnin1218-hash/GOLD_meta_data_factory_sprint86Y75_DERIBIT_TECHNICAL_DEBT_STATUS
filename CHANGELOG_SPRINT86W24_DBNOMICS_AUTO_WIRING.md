# Sprint 86W.2.4 — DBnomics Auto-Wiring

Objectif : connecter les facteurs macro DBnomics au même niveau d'orchestration que YFinance/DefiLlama.

## Ajouts

- `--include-dbnomics`
- `--dbnomics-mode required|optional|off`
- `--dbnomics-root`
- `--dbnomics-output-root`
- `--dbnomics-feature-prefix`
- `--dbnomics-tolerance`

## Comportement

- Stage DBnomics exécuté après le Silver Global final de marché.
- Merge `backward_asof` sur `decision_timestamp` ou `bar_open_time`.
- Préfixage automatique des colonnes facteurs avec `dbnomics_`.
- Fail-fast si colonnes `_x/_y` résiduelles.
- En mode `optional`, le pipeline continue si aucun export DBnomics n'est trouvé.
- En mode `required`, l'absence d'artifact ou une erreur rend le global partiel.

## Limite volontaire

Ce sprint ne recrée pas les scripts analytiques 86A→86O. Il industrialise leur injection lorsqu'un export/facteur DBnomics existe déjà dans `--dbnomics-root`.
