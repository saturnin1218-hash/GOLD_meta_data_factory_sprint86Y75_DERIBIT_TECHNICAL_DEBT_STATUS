# Sprint 86W.2.3 — Deribit Advanced Flow Auto-Wiring

## Objectif

Intégrer le flux `deribit-options-advanced-flow-auto-e2e` dans l'orchestrateur `global-cross-exchange-e2e`, afin d'éviter une seconde commande manuelle après le Silver Global Binance/Bybit/OKX.

## Ajouts CLI

Nouveaux arguments sur `global-cross-exchange-e2e` :

- `--include-deribit-advanced-flow`
- `--deribit-advanced-flow-mode {required,optional,off}`
- `--deribit-advanced-output-root`
- `--deribit-advanced-raw-root`
- `--deribit-advanced-bronze-root`
- `--deribit-advanced-silver-root`
- `--deribit-advanced-count`
- `--deribit-advanced-timeout`
- `--deribit-advanced-sleep-sec`
- `--deribit-advanced-tolerance`
- `--deribit-advanced-reuse-raw`
- `--deribit-advanced-reuse-bronze`
- `--deribit-advanced-reuse-silver`

## Sémantique

Le stage Deribit Advanced Flow est exécuté après OKX :

```text
Binance base
  -> Bybit
  -> OKX
  -> Deribit Options Advanced Flow
  -> Gold export
```

Le Gold utilise désormais `final_silver_root`, c'est-à-dire :

- `args.output_root` si Deribit Advanced Flow est désactivé ;
- `--deribit-advanced-output-root` si l'injection Deribit Advanced Flow réussit.

## Gouvernance

Le manifest global contient :

- `deribit_advanced_flow_results`
- `deribit_advanced_output_root`
- la nouvelle étape dans `merge_hierarchy`
- la sémantique PIT du merge Deribit Advanced Flow

## Modes

- `off` : comportement legacy, aucun stage Deribit Advanced Flow.
- `optional` : exécute le stage, mais continue en degraded si erreur.
- `required` ou `--include-deribit-advanced-flow` : exécute le stage et rend le statut global partial si l'injection échoue.
