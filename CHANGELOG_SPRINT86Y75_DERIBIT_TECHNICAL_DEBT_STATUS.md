# Sprint 86Y.7.5.B — Deribit Technical Debt Status Injection

## Objectif

Inscrire dans le livrable Gold le point d'étape Deribit consolidé après :

- 86Y.1 Historical Expansion
- 86Y.7.3 USDC Linear Options Asset Resolver
- 86Y.7.4 Historical Greeks & OI Discovery indépendant
- 86Y.7.5 Full API Surface Mapping indépendant
- audit CCXT `fetchOpenInterest`

## Ajout principal

Nouveau document :

```text
DERIBIT_TECHNICAL_DEBT_STATUS_86Y75.md
```

Il contient :

- dettes fermées ;
- dettes partiellement fermées ;
- dettes encore ouvertes ;
- décisions de gouvernance ;
- classement des actifs Deribit ;
- règles no-data gating ;
- roadmap 86Y.7.6 / 86Y.7.7.

## Décisions inscrites

- BTC, ETH, SOL, XRP, BNB sont considérés exploitables côté Deribit options history, avec liquidité variable.
- SOL/XRP/BNB/PAXG/AVAX/TRX nécessitent le routage `api_currency=USDC` + filtre de préfixe.
- OI/Greeks historiques natifs n'ont pas été trouvés dans la surface API publique testée.
- OI/Greeks live sont disponibles via snapshots et doivent faire l'objet d'un collecteur forward-only.
- Greeks historiques sont candidats à une reconstruction via IV, strike, maturité, sous-jacent et modèle de pricing.

## Fichiers ajoutés

- `DERIBIT_TECHNICAL_DEBT_STATUS_86Y75.md`
- `CHANGELOG_SPRINT86Y75_DERIBIT_TECHNICAL_DEBT_STATUS.md`

## Impact code

Aucun changement fonctionnel. Sprint documentaire/gouvernance.
