# Sprint 75B.4 — OKX OI Hourly Historical Recovery

Objectif : remplacer la logique 75B.x simplifiée, qui retombait trop vite en `latest`, par une vraie récupération historique de l'Open Interest OKX 1H via Rubik.

Endpoint utilisé :

```text
/api/v5/rubik/stat/contracts/open-interest-history
```

Paramètres :

```text
instId=BTC-USDT-SWAP
period=1H
begin=<start_ms>
end=<end_ms>
limit=100
```

Pagination :

```text
page 1: begin=start_ms, end=end_ms
page 2: begin=start_ms, end=<oldest_ts_page_1 - 1>
page 3: begin=start_ms, end=<oldest_ts_page_2 - 1>
...
```

Le collector filtre ensuite strictement `[start, end)`.

## Commande RAW → Bronze

```powershell
python run.py okx-oi-hourly-e2e `
  --symbol BTCUSDT `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --period 1H `
  --mode range `
  --limit 100 `
  --max-requests 50 `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

## Commande RAW → Bronze → Silver

```powershell
python run.py okx-oi-hourly-silver-e2e `
  --symbol BTCUSDT `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --period 1H `
  --mode range `
  --limit 100 `
  --max-requests 50 `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --base-silver-root data_silver `
  --output-root data_silver_okx `
  --overwrite
```

## Interprétation attendue

Si OKX renvoie de l'historique réel :

```json
"mode": "range",
"timestamp_min": "2024-05-...",
"timestamp_max": "2024-05-..."
```

Si l'API refuse / ne retourne pas de lignes pour la plage :

```json
"mode": "range_empty"
```

En `--mode auto`, le script peut retomber en `latest`, mais `--mode range` reste strict et ne mélange plus des lignes live 2026 dans un mois historique 2024.

## Patchs inclus

- Ajout `_fetch_rubik_open_interest_history_range`.
- Ajout pagination `begin/end` + curseur `end=<oldest_ts-1>`.
- Ajout fallback diagnostic `end` seul.
- Ajout `--max-requests` aux commandes OI hourly.
- `okx-oi-hourly-silver-e2e` utilise maintenant la récupération historique paginée.
- `mode=range` devient historique strict ; `mode=latest` reste live/rolling capture.

## Tests locaux

- `python -m compileall` OK.
- `python run.py okx-oi-hourly-e2e --help` OK.
- `python run.py okx-oi-hourly-silver-e2e --help` OK.
- Test unitaire local avec session OKX simulée : pagination multi-pages OK.
