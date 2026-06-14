# Sprint 86X.1 — Economic Feature Registry

Objectif : transformer la dette documentaire en composant institutionnel exploitable par le Gold et le futur ML.

## Ajouts

- Nouveau module `meta_data_factory.governance.economic_feature_registry`.
- Nouvelle commande CLI : `economic-feature-registry`.
- Génération automatique de :
  - `economic_feature_catalog.csv`
  - `economic_feature_catalog.parquet`
  - `economic_feature_catalog.md`
  - `economic_feature_registry.generated.yml`
  - `economic_feature_catalog.manifest.json`
- Seed YAML : `config/economic_feature_registry.yml`.
- Inférence par préfixe source : Binance, Bybit, OKX, Deribit, Dune, DefiLlama, YFinance, FRED/ALFRED, DBnomics.
- Définitions économiques initiales pour :
  - `block_trade_ratio`
  - `combo_trade_ratio`
  - `buy_sell_imbalance`
  - `iv_p90`
  - `premium_vs_mark_mean`
  - funding, open interest, liquidity, netflow, macro stress.

## Usage

```powershell
python run.py economic-feature-registry `
  --dataset-path data_silver_all\BTCUSDT\1h\silver_merged_BTCUSDT_1h_2024-01.parquet `
  --output-dir reports\economic_feature_catalog_2024_01
```

Mode sans dataset :

```powershell
python run.py economic-feature-registry `
  --feature deribit_block_trade_ratio `
  --feature deribit_iv_p90 `
  --feature dbnomics_btc_clean_regime_score `
  --output-dir reports\economic_feature_catalog_manual
```

Mode bloquant pré-Gold/ML :

```powershell
python run.py economic-feature-registry `
  --dataset-path data_gold\BTCUSDT\1h\gold_BTCUSDT_1h_all_sources.parquet `
  --fail-on-undocumented
```

## Limite volontaire

Les entrées inférées sont marquées `needs_review`. Le but est de fournir une base exploitable, pas de prétendre que toutes les hypothèses économiques sont validées.
