# Sprint 86Y.1 — Deribit Historical Expansion

Objectif : corriger le déficit de couverture Deribit Options avant ML en produisant l'historique BTC options par fenêtres mensuelles, avec reprise automatique et manifest global.

## 1) Test rapide sans API

```powershell
python run.py deribit-options-historical-expansion `
  --currency BTC `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-04-01 `
  --dry-run
```

## 2) Expansion réelle courte, recommandée pour valider

```powershell
python run.py deribit-options-historical-expansion `
  --currency BTC `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --window monthly `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history
```

## 3) Expansion historique complète cible

```powershell
python run.py deribit-options-historical-expansion `
  --currency BTC `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2020-01-01 `
  --end 2026-01-01 `
  --window monthly `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --manifest-root manifests\deribit_options_historical_expansion
```

## 4) Test pytest

```powershell
python -m pytest tests\test_sprint86y1_deribit_historical_expansion.py -q
```

## Notes de gouvernance

- Contrat temporel : `[start, end)`.
- Découpage recommandé : mensuel.
- Reprise : si le Silver mensuel existe, il est réutilisé sauf `--overwrite`.
- Deribit Settlements reste exclu de la roadmap active.
