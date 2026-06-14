# Sprint 75B.3 — OKX OI Hourly Reality Guard

## Pourquoi ce hotfix existe

Le test réel suivant :

```powershell
python run.py okx-oi-hourly-silver-e2e `
  --symbol BTCUSDT `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --period 1H `
  --mode range `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --base-silver-root data_silver `
  --output-root data_silver_okx `
  --overwrite
```

a montré que OKX renvoie `mode=latest` avec des lignes 2026-06, malgré une demande historique 2024-05.

Conclusion : **OKX OI Hourly Rubik est exploitable en live/rolling capture**, mais **pas validé comme backfill historique profond 1H**.

## Ce qui est corrigé

- Ne tente plus de merger des lignes `latest` dans un mois historique demandé.
- Retourne `skipped_latest_mode_outside_requested_period` lorsque la période demandée ne correspond pas aux timestamps réellement retournés.
- Ajoute un hint clair si le fichier Silver de base est absent.

## Commande live/rolling correcte

Utiliser une fenêtre proche de la date actuelle retournée par OKX :

```powershell
python run.py okx-oi-hourly-silver-e2e `
  --symbol BTCUSDT `
  --start 2026-06-09 `
  --end 2026-06-14 `
  --period 1H `
  --mode latest `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --base-silver-root data_silver `
  --output-root data_silver_okx `
  --overwrite
```

Mais il faut d'abord avoir un Silver de base sur le même mois (`2026-06`).

## Commande pour créer le Silver de base du mois live

```powershell
python run.py binance-bybit-okx-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2026-06-01 `
  --end 2026-07-01 `
  --overwrite
```

## Décision gouvernance

- `open_interest_history_daily` : historique OK.
- `open_interest_history` 1H : live/rolling capture OK.
- Deep historical OI 1H : non validé tant que OKX renvoie `latest` au lieu de `range`.
