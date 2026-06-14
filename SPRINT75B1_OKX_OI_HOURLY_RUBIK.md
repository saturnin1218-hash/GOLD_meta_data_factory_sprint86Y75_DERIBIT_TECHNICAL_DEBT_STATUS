# Sprint 75B.1 — OKX OI Hourly Rubik Collector

## Objectif

Ajout d’un collecteur dédié OKX Open Interest Hourly Rubik, sans remplacer les commandes OKX existantes.

Commandes ajoutées :

- `okx-oi-hourly-fetch`
- `okx-oi-hourly-raw-to-bronze`
- `okx-oi-hourly-e2e`

Correction incluse :

- `NameError: final_silver_root is not defined` dans les orchestrateurs cross-exchange.

## Gouvernance importante

L’endpoint OKX Rubik :

```text
/api/v5/rubik/stat/contracts/open-interest-history
```

est officiel et fournit bien de l’OI 1H réel.

Mais en mode intraday, il doit rester gouverné comme :

```text
rolling/live-capture
available_at = fetched_at si mode latest
pas de backfill historique profond garanti
```

Donc :

- OKX OI Daily = historique safe
- OKX OI Hourly = officiel, utile, mais à valider par profondeur réelle / mode retourné
- pas de reconstruction artificielle depuis volume

## Commandes test

### OI Hourly BTC — RAW → BRONZE

```powershell
python run.py okx-oi-hourly-e2e `
  --symbol BTCUSDT `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --period 1H `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

### OI Hourly multi-assets

```powershell
python run.py okx-oi-hourly-e2e `
  --symbols BTCUSDT ETHUSDT SOLUSDT BNBUSDT XRPUSDT DOGEUSDT APTUSDT SUIUSDT `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --period 1H `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

### Test profondeur ancienne

```powershell
python run.py okx-oi-hourly-e2e `
  --symbol BTCUSDT `
  --start 2021-01-01 `
  --end 2021-02-01 `
  --period 1H `
  --mode auto `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

Interprétation :

- `mode=range` avec timestamps 2021 = profondeur historique confirmée.
- `mode=latest` avec timestamps récents = rolling uniquement, non backfill profond.
- `rows=0` = pas de couverture pour la période demandée.

### Correction NameError — test orchestration

```powershell
python run.py binance-bybit-okx-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --overwrite
```

Le run ne doit plus échouer en fin de pipeline sur :

```text
NameError: name 'final_silver_root' is not defined
```

## Sorties attendues

RAW :

```text
data_raw/okx/open_interest_history/instId/BTC-USDT-SWAP/1H/*.json
```

BRONZE :

```text
data_bronze/okx/open_interest_history/instId/BTC-USDT-SWAP/1H/*.parquet
```

Colonnes Bronze principales :

- `ts`
- `oi_contracts`
- `oi_ccy`
- `oi_usd`
- `okx_source_timestamp`
- `okx_available_at`
- `okx_fetched_at`
- `okx_period`
- `okx_mode`

## Décision SAFE V3

Ce sprint ne force pas l’OI Hourly dans le Silver historique global tant que la profondeur historique réelle n’est pas prouvée.

La prochaine étape logique est :

```text
Sprint 75B.2 — OKX SAFE V3 Silver Wiring
```

avec deux chemins séparés :

- `open_interest_history_daily` → Silver historique safe
- `open_interest_history` 1H → Silver live/rolling ou historique seulement si `mode=range` validé
