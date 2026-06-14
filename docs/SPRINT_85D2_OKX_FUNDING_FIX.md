# Sprint 85D.2 — OKX Funding Fix

## Objectif

Corriger la collecte `funding_rate_history` OKX.

Le funding OKX n'est pas une série de candles : l'endpoint officiel est :

```text
GET /api/v5/public/funding-rate-history
```

Il utilise des curseurs `before` / `after` sur `fundingTime`. Il n'utilise pas `bar`, `begin` ou `end` comme les candles.

## Correction incluse

- pagination dédiée pour `funding_rate_history` ;
- essai des curseurs `after` puis `before` ;
- diagnostic explicite si la fenêtre demandée est hors rétention REST récente ;
- manifest RAW/Bronze enrichi avec `RETENTION_WINDOW` ;
- `pct_change(fill_method=None)` côté OKX Silver pour supprimer le warning pandas.

## Commande de test récente recommandée

L'endpoint REST funding history OKX ne couvre qu'une fenêtre récente. Pour tester le funding, utiliser une période récente :

```powershell
python run.py okx-e2e `
  --symbol BTCUSDT `
  --period 1h `
  --start 2026-05-01 `
  --end 2026-05-26 `
  --datasets funding_rate_history `
  --raw-root data_raw_okx85d2 `
  --bronze-root data_bronze_okx85d2 `
  --skip-silver `
  --overwrite
```

## Commande historique 2024

Sur 2024, le pipeline doit rester propre mais peut produire `row_count=0` avec diagnostic de rétention :

```powershell
python run.py okx-e2e `
  --symbol BTCUSDT `
  --period 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --datasets funding_rate_history `
  --raw-root data_raw_okx85d2 `
  --bronze-root data_bronze_okx85d2 `
  --skip-silver `
  --overwrite
```
