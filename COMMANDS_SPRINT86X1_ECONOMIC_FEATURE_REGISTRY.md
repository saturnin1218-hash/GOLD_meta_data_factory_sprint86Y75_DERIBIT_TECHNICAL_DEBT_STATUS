# Commandes Sprint 86X.1 — Economic Feature Registry

## 1. Test unitaire

```powershell
python -m pytest tests\test_sprint86x1_economic_feature_registry.py -q
```

## 2. Générer un catalogue depuis un Silver/Gold

```powershell
python run.py economic-feature-registry `
  --dataset-path data_silver_all\BTCUSDT\1h\silver_merged_BTCUSDT_1h_2024-01.parquet `
  --output-dir reports\economic_feature_catalog_2024_01
```

## 3. Générer un catalogue ciblé sans dataset

```powershell
python run.py economic-feature-registry `
  --feature deribit_block_trade_ratio `
  --feature deribit_combo_trade_ratio `
  --feature deribit_buy_sell_imbalance `
  --feature deribit_iv_p90 `
  --feature deribit_premium_vs_mark_mean `
  --feature dbnomics_btc_clean_regime_score `
  --output-dir reports\economic_feature_catalog_manual
```

## 4. Préparer un garde-fou avant Gold/ML

```powershell
python run.py economic-feature-registry `
  --dataset-path data_gold\BTCUSDT\1h\gold_BTCUSDT_1h_all_sources.parquet `
  --output-dir reports\economic_feature_catalog_gold `
  --fail-on-undocumented
```
