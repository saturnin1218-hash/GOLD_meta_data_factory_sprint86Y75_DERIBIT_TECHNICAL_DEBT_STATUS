# Sprint 75B.0 — OKX Funding Bulk Collector

## Objectif

Intégrer le funding historique profond OKX via l'endpoint public officiel :

`GET /api/v5/public/market-data-history`

avec `module=3` (`FundingRate`).

## Commandes ajoutées

### 1. Découverte + téléchargement RAW ZIP

```powershell
python run.py okx-funding-bulk-fetch `
  --inst-families BTC-USDT ETH-USDT SOL-USDT BNB-USDT XRP-USDT DOGE-USDT APT-USDT SUI-USDT `
  --months 202405 `
  --inst-type SWAP `
  --raw-root data_raw `
  --overwrite
```

### 2. RAW ZIP -> Bronze compatible Silver OKX

```powershell
python run.py okx-funding-bulk-raw-to-bronze `
  --zip-paths data_raw\okx\funding_bulk_zip\SWAP\BTC-USDT\202405\BTC-USDT-SWAP-fundingrates-2024-05.zip `
  --bronze-root data_bronze `
  --settlement-lag 1h `
  --overwrite
```

### 3. E2E Funding Bulk

```powershell
python run.py okx-funding-bulk-e2e `
  --inst-families BTC-USDT ETH-USDT SOL-USDT BNB-USDT XRP-USDT DOGE-USDT APT-USDT SUI-USDT `
  --months 202405 `
  --inst-type SWAP `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --settlement-lag 1h `
  --overwrite
```

### 4. Injection Silver existante

Le Bronze produit est volontairement écrit sous le dataset normalisé `funding_rate_history`.
Il est donc compatible avec la commande existante :

```powershell
python run.py okx-silver-merge `
  --symbol BTCUSDT `
  --interval 1h `
  --date-token 2024-05 `
  --datasets funding_rate_history open_interest_history open_interest_history_daily mark_price_history index_price_history `
  --base-silver-root data_silver `
  --okx-bronze-root data_bronze `
  --output-root data_silver_okx `
  --overwrite
```

## Décisions SAFE

- `okx_available_at = fundingTime + settlement_lag`, par défaut `1h`.
- Silver reste en `merge_asof backward`.
- Le dataset Raw reste identifié comme `funding_bulk_zip`.
- Le Bronze est normalisé en `funding_rate_history` pour réutiliser la couche Silver existante.
- Aucun dataset orderbook, long/short, taker volume ou OI volume n'est activé.

## Fichiers ajoutés/modifiés

- `src/meta_data_factory/sources/okx/funding_bulk.py`
- `src/meta_data_factory/sources/okx/__init__.py`
- `src/meta_data_factory/cli.py`
