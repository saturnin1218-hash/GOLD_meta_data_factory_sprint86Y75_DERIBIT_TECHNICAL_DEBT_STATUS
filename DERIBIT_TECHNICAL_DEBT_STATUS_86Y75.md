# Deribit — Point d'étape dette technique après 86Y.7.5

Date de consolidation : 2026-06-14

Ce document fige l'état Deribit après les validations suivantes :

- 86Y.1 — Deribit Options Historical Expansion
- 86Y.7.3 — Deribit USDC Linear Options Asset Resolver
- 86Y.7.4 — Historical Greeks & Open Interest Discovery, script indépendant
- 86Y.7.5 — Full API Surface Mapping, script indépendant
- audit complémentaire CCXT `fetchOpenInterest`

## 1. Décisions stabilisées

### 1.1. Deribit n'est plus seulement BTC/ETH

Le routage initial `currency=<asset>` était incomplet. Les options linéaires USDC-settled sont exposées via `currency=USDC`, puis doivent être filtrées par préfixe d'instrument.

Routage validé :

| Actif logique | API currency | Préfixe instrument |
|---|---|---|
| BTC | BTC | `BTC-` |
| ETH | ETH | `ETH-` |
| SOL | USDC | `SOL_USDC-` |
| XRP | USDC | `XRP_USDC-` |
| BNB | USDC | `BNB_USDC-` |
| PAXG | USDC | `PAXG_USDC-` |
| AVAX | USDC | `AVAX_USDC-` |
| TRX | USDC | `TRX_USDC-` |

Conséquence : les chemins RAW/Bronze/Silver restent organisés par actif logique (`SOL`, `XRP`, `BNB`...), mais les appels API peuvent utiliser `USDC` en interne.

### 1.2. Coverage Deribit = activité réelle, pas perte de données

Dans le Silver options history, `coverage_fraction` mesure :

```text
nombre d'heures avec au moins un trade option / nombre total d'heures
```

Une couverture inférieure à 100 % signifie donc généralement :

```text
aucun trade option pendant certaines heures
```

et non :

```text
perte de données ou bug de collecte
```

Les signes qui indiquent un pipeline sain sont :

- `status = ok`
- `missing_timestamp_count = 0`
- pagination API correcte
- `column_count = 44` pour un Silver enrichi réel
- `trade_count > 0`

Un ancien Silver no-data pré-86Y.7.3 se repère typiquement par :

- `trade_count = 0`
- `coverage_fraction = 0.0`
- `column_count = 5`

Ces fichiers ne doivent pas être réutilisés comme données valides.

## 2. Dette fermée

### 2.1. Historique options BTC

Statut : **FERMÉ / VALIDÉ**

Validation : run 2024-01-01 -> 2025-01-01, 1h, monthly.

Résultat :

- `window_count = 12`
- `ok_count = 12`
- `error_count = 0`
- `total_silver_rows = 8784`
- couverture quasiment complète sur année bissextile 2024

### 2.2. Historique options ETH

Statut : **FERMÉ PARTIELLEMENT / À ÉTENDRE 1 AN POUR SYMÉTRIE BTC**

Validation courte : février 2024.

Résultat observé :

- `raw_rows = 304634`
- `instrument_count = 1823`
- `expiry_count = 41`
- `silver_rows = 696`
- `coverage_fraction = 1.0`

Décision : ETH est exploitable. Un run 1 an reste recommandé pour aligner la profondeur de validation sur BTC.

### 2.3. SOL options

Statut : **FERMÉ / VALIDÉ**

Avant 86Y.7.3, `currency=SOL` retournait zéro trade. Après le routing `SOL -> USDC + SOL_USDC-`, SOL devient exploitable.

Validation 2025-01-01 -> 2025-03-01 :

| Mois | Trades | Instruments | Expiries | Coverage |
|---|---:|---:|---:|---:|
| 2025-01 | 30337 | 1309 | 36 | 99.5968 % |
| 2025-02 | 33774 | 1100 | 33 | 100 % |

Décision : SOL est prioritaire après BTC/ETH.

### 2.4. XRP options

Statut : **FERMÉ / VALIDÉ**

Validation 2025-01-01 -> 2025-03-01 :

| Mois | Trades | Instruments | Expiries | Coverage |
|---|---:|---:|---:|---:|
| 2025-01 | 13053 | 1035 | 36 | 95.1613 % |
| 2025-02 | 10154 | 928 | 33 | 92.2619 % |

Décision : XRP est exploitable, avec activité plus intermittente que SOL mais suffisante pour features ML.

### 2.5. BNB options

Statut : **FERMÉ / VALIDÉ MAIS MOINS LIQUIDE**

Validation 2025-01-01 -> 2025-03-01 :

| Mois | Trades | Instruments | Expiries | Coverage |
|---|---:|---:|---:|---:|
| 2025-01 | 4095 | 538 | 36 | 73.5215 % |
| 2025-02 | 5494 | 613 | 33 | 80.0595 % |

Décision : BNB est exploitable mais à classer derrière BTC/ETH/SOL/XRP.

### 2.6. Recherche endpoint historique OI/Greeks

Statut : **FERMÉ CÔTÉ API PUBLIQUE TESTÉE**

Les scripts indépendants 86Y.7.4 et 86Y.7.5 ont montré :

| Donnée | Historique natif public trouvé | Snapshot live trouvé |
|---|---|---|
| Trades options | Oui | Oui |
| IV historique | Oui | Oui |
| Open Interest | Non | Oui |
| Delta | Non | Oui |
| Gamma | Non | Oui |
| Vega | Non | Oui |
| Theta | Non | Oui |
| Rho | Non | Oui |

86Y.7.5 a testé 174 probes, dont 125 OK, et n'a trouvé aucun candidat historique natif OI/Greeks.

Conclusion : la dette de recherche Deribit publique est quasi soldée. Les prochaines étapes sont de l'implémentation.

## 3. Dette partiellement fermée

### 3.1. OI Deribit

Statut : **EXPLORATION FERMÉE / IMPLÉMENTATION OUVERTE**

Confirmé : OI disponible en live/snapshot via :

- `public/get_book_summary_by_currency`
- `public/get_book_summary_by_instrument`
- `public/get_order_book`

CCXT `fetchOpenInterest` pour Deribit utilise `public/get_book_summary_by_instrument`, par exemple sur `BTC-PERPETUAL`. Cela confirme le bon endpoint live/snapshot, mais ne prouve pas un backfill historique.

À implémenter : collecte forward-only append-only.

### 3.2. Greeks Deribit

Statut : **EXPLORATION FERMÉE / IMPLÉMENTATION OUVERTE**

Confirmé : Greeks live disponibles via `public/get_order_book` :

- `delta`
- `gamma`
- `vega`
- `theta`
- `rho`

Non trouvé : historique natif public.

À implémenter :

- reconstruction historique à partir des trades + IV ;
- collecte live forward-only pour disposer de Greeks natifs à partir du présent.

## 4. Dette ouverte priorisée

### P0 — 86Y.7.6 Historical Reconstructed Greeks

Objectif : reconstruire historiquement :

- delta
- gamma
- vega
- theta
- rho

à partir de :

- `iv`
- `mark_price`
- `index_price`
- `instrument_name`
- strike
- expiry
- option type
- timestamp
- taux/rate configurable

Actifs cibles :

- BTC
- ETH
- SOL
- XRP
- BNB

Nature : features historiques utilisables en backtest.

Important : ce seront des Greeks **reconstruits**, pas les Greeks natifs Deribit.

### P1 — 86Y.7.7 Live Snapshot OI & Greeks Collector

Objectif : collecter en forward-only :

- open_interest
- mark_iv
- bid_iv
- ask_iv
- delta
- gamma
- vega
- theta
- rho
- underlying_price
- interest_rate

Endpoints :

- `public/get_book_summary_by_currency`
- `public/get_book_summary_by_instrument`
- `public/get_order_book`

Actifs cibles :

- BTC
- ETH
- SOL
- XRP
- BNB
- AVAX
- TRX
- PAXG si utile

Gouvernance :

- append-only
- timestamp UTC de snapshot
- pas de merge dans backtests passés
- pas de réécriture silencieuse
- manifest par run

### P2 — Injection multi-assets Silver Global / Gold

Objectif : vérifier que les features Deribit options history sont correctement injectées pour :

- BTCUSDT
- ETHUSDT
- SOLUSDT
- XRPUSDT
- BNBUSDT

Points de contrôle :

- pas de colonnes `_x/_y`
- `negative_age_count = 0`
- tolérance PIT correcte
- présence des colonnes Deribit dans Silver Global
- manifests cohérents avec `asset_routing`

## 5. Classement actuel des actifs Deribit

| Actif | Statut | Qualité données options |
|---|---|---|
| BTC | Validé 1 an | Institutionnelle |
| ETH | Validé court, 1 an recommandé | Institutionnelle |
| SOL | Validé 2 mois après routing USDC | Très élevée |
| XRP | Validé 2 mois après routing USDC | Élevée |
| BNB | Validé 2 mois après routing USDC | Moyenne mais exploitable |
| PAXG | Détecté trades USDC | À qualifier |
| AVAX | Instruments actifs détectés | À tester historiquement |
| TRX | Instruments actifs détectés | À tester historiquement |

## 6. Règles de gouvernance à conserver dans le code

### 6.1. No-data gating

Ne pas considérer un run comme exploitable si :

```text
trade_count == 0
ou coverage_fraction == 0
ou column_count <= 5
```

Le statut technique `ok` signifie seulement que le pipeline n'a pas crashé. Il ne signifie pas que la donnée est économiquement exploitable.

### 6.2. Routing explicite obligatoire

Tout actif Deribit options doit passer par un résolveur :

```text
logical_currency -> api_currency + instrument_prefix
```

Ne jamais supposer que `logical_currency == api_currency`.

### 6.3. Séparation historical vs snapshot

Ne jamais mélanger :

- historique trades Deribit PIT-safe ;
- snapshots live OI/Greeks collectés à partir du présent.

Les snapshots live ne doivent pas être injectés dans des périodes de backtest antérieures à leur `snapshot_timestamp`.

## 7. Conclusion

La dette de recherche Deribit est désormais presque soldée. Les problèmes importants ne sont plus des inconnues API, mais des chantiers d'industrialisation :

1. reconstruction historique des Greeks ;
2. collecte live forward-only OI/Greeks ;
3. injection multi-assets dans Silver Global / Gold ;
4. audit ML de la valeur prédictive des features options.

Maturité Deribit estimée après 86Y.7.5 : **9/10 à 9.5/10**.
