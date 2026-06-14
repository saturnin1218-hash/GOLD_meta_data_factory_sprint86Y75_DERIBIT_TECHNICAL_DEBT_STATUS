# Economic Feature Catalog

Sprint 86X.1 — documentation économique officielle des features.

## DBnomics

### `dbnomics_btc_clean_regime_score`

- Catégorie : Macro
- Type : macro_factor
- Formule : `source_specific_transformation`
- Interprétation : Interprétation économique à valider manuellement.
- Hypothèse : Hypothèse de marché à formaliser et tester par audit prédictif.
- Direction attendue : unknown
- Horizon : unknown
- Limites : Documentation générée automatiquement; validation métier requise avant Gold/ML.
- Statut : inferred / needs_review

## Deribit

### `deribit_block_trade_ratio`

- Catégorie : Options Flow
- Type : options_flow
- Formule : `block_trade_volume / total_volume`
- Interprétation : Mesure la part relative des block trades, souvent associés aux flux institutionnels.
- Hypothèse : Une hausse peut signaler une intervention d'acteurs sophistiqués avant variation de prix ou de volatilité.
- Direction attendue : context_dependent
- Horizon : 1h-24h
- Limites : Sensible aux gros prints isolés et à la qualité de classification.
- Statut : manual / needs_review

### `deribit_iv_p90`

- Catégorie : Options Volatility
- Type : implied_volatility
- Formule : `percentile_90(implied_volatility)`
- Interprétation : Mesure le haut de distribution de volatilité implicite.
- Hypothèse : Une hausse peut signaler stress, demande de protection ou anticipation d'un mouvement ample.
- Direction attendue : volatility_up
- Horizon : 4h-24h
- Limites : Indique surtout le risque de mouvement, pas toujours le sens.
- Statut : manual / needs_review
