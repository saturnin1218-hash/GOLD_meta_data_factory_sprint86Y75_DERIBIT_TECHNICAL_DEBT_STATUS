# Sprint 75B.5 — OKX OI Daily Pagination Repair

## Objectif

Corriger `open_interest_history_daily` pour qu'il utilise la même pagination officielle Rubik que le Sprint 75B.4 sur l'OI 1H :

```text
/api/v5/rubik/stat/contracts/open-interest-history
begin=<start_ms>
end=<cursor_end_ms>
period=1D
limit=100
puis end=<oldest_ts - 1>
```

## Décision de gouvernance OI 1H

Les tests réels ont borné la rétention OKX OI 1H BTCUSDT au 14/06/2026 :

| Fenêtre | Résultat |
|---|---:|
| 2024-05 | 0 ligne |
| 2025-01 | 0 ligne |
| 2026-04 | 376 lignes, première donnée `2026-04-15 08:00 UTC` |
| 2026-05 | 744 lignes |

Conclusion : l'OI 1H OKX est un historique récent / live append, pas une source de backtest profond 2024-2025.

## Patch réalisé

- `open_interest_history_daily` passe désormais par `_fetch_rubik_open_interest_history_range(...)`.
- La pagination Daily est `begin/end + end=<oldest_ts - 1>`.
- Le manifest indique maintenant :
  - `history_mode=true_range_daily_paginated`
  - `supports_true_pagination=true` si `mode=range`
  - `retention_semantics=begin_end_paginated_daily_range`
- Le `pit_note` OI 1H documente la rétention observée.

## Commande de validation Daily 2 ans

```powershell
python run.py okx-e2e `
  --datasets open_interest_history_daily `
  --inst-id BTC-USDT-SWAP `
  --ccy BTC `
  --index-inst-id BTC-USDT `
  --period 1D `
  --start 2024-01-01 `
  --end 2026-01-01 `
  --limit 100 `
  --max-requests 20 `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

Résultat attendu si OKX conserve toute la période : environ 731 lignes. Si la rétention Daily est plus courte, le manifest donnera la première date disponible.

## Commande de validation OI 1H rétention

```powershell
python run.py okx-oi-hourly-e2e `
  --symbol BTCUSDT `
  --start 2026-04-01 `
  --end 2026-05-01 `
  --period 1H `
  --mode range `
  --limit 100 `
  --max-requests 50 `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

Référence observée : première donnée BTCUSDT `2026-04-15 08:00 UTC`, soit environ 60 jours glissants au 14/06/2026.
