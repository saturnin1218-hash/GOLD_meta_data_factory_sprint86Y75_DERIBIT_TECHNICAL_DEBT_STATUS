# Sprint 86W.2.1 — Auto-Wiring Deribit Advanced Flow

Cette livraison ajoute une commande unique :

`deribit-options-advanced-flow-auto-e2e`

Elle enchaîne automatiquement :

`Deribit RAW → Bronze → Silver Advanced Flow → Silver Global Injection`

Elle ne crée pas le Silver Binance/base : celui-ci doit déjà exister dans `--base-silver-root`.
