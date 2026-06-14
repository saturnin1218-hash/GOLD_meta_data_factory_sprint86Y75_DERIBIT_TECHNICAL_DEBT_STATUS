# Sprint 85C — Bybit Stabilization

Ce sprint part du ZIP Sprint 85B réel et stabilise la brique Bybit existante au lieu de créer un module vide.

## Ce qui est corrigé / ajouté

- Ajout du dataset Bybit `index_price_kline` via `/v5/market/index-price-kline`.
- Extension du registry `BYBIT_DATASETS` et des alias `index`, `indexPriceKline`.
- Bronze Bybit accepte désormais `index_price_kline` avec le même contrat PIT que les klines mark/premium.
- Silver Bybit produit maintenant :
  - `bybit_index_price_open/high/low/close`
  - `bybit_mark_index_basis`
  - `bybit_mark_index_basis_pct`
  - `bybit_open_interest_delta`
  - `bybit_open_interest_pct_change`
- Les commandes CLI Bybit par défaut incluent `index_price_kline`.
- Tests ciblés ajoutés : registry, fetch/bronze index, merge Silver basis.

## Limite volontaire

Les liquidations Bybit ne sont pas ajoutées ici tant que le script ne possède pas un endpoint historique public robuste et vérifié. Le sprint stabilise donc les données Bybit réellement présentes dans le code : funding, open interest, premium, mark, index, basis.

## Commande test RAW + Bronze

```powershell
python run.py bybit-e2e `
  --symbol BTCUSDT `
  --category linear `
  --datasets open_interest_history funding_history premium_index_kline mark_price_kline index_price_kline `
  --start 2024-01-01 `
  --end 2024-01-04 `
  --interval 60 `
  --raw-root data_raw_bybit85c_test `
  --bronze-root data_bronze_bybit85c_test `
  --overwrite
```

## Commande merge Silver Bybit

Après avoir un Silver Binance de base :

```powershell
python run.py bybit-silver-merge `
  --symbol BTCUSDT `
  --interval 1h `
  --date-token 2024-01 `
  --datasets open_interest_history funding_history premium_index_kline mark_price_kline index_price_kline `
  --silver-root data_silver_binance_test `
  --bronze-root data_bronze_bybit85c_test `
  --output-root data_silver_bybit85c_test `
  --tolerance 8H `
  --overwrite
```

## Vérifications

```powershell
python -c "import pandas as pd; df=pd.read_parquet(r'data_silver_bybit85c_test\BTCUSDT\1h\2024\01\silver_merged_BTCUSDT_1h_2024-01_bybit.parquet'); print([c for c in df.columns if c.startswith('bybit_')])"
```

```powershell
python -c "import pandas as pd; df=pd.read_parquet(r'data_silver_bybit85c_test\BTCUSDT\1h\2024\01\silver_merged_BTCUSDT_1h_2024-01_bybit.parquet'); print((df['bybit_available_at'] > df['timestamp']).sum() if 'bybit_available_at' in df.columns else 'no_bybit_available_at')"
```

Résultat attendu pour le PIT : `0`.
