# Sprint 86X.1.1 — Deribit Settlements Roadmap Cleanup

## Décision

`Deribit Settlements` est retiré de la roadmap active et déplacé dans `BACKLOG_ARCHIVE`.

## Motifs

- ROI insuffisant.
- Faible fréquence par rapport au pipeline 1h.
- Reproductibilité live limitée.
- Redondance avec les features Deribit Advanced Flow déjà collectées : IV, skew, term structure, OI, block trades, combo trades, buy/sell imbalance.

## Effets attendus

Le projet ne doit pas créer de pipeline actif dédié aux settlements Deribit :

- pas de Bronze dédié ;
- pas de Silver dédié ;
- pas de Gold dédié ;
- pas de features ML dédiées ;
- pas d'étape dans l'orchestrateur global ;
- pas d'entrée active dans le capability registry.

## Réévaluation

Uniquement si un futur audit prédictif montre un signal robuste lié aux expirations.
