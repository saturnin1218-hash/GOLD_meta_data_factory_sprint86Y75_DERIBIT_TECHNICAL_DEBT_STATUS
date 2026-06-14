# Sprint 85E — Global Cross-Exchange Orchestrator Refactor

## Objectif

`global-cross-exchange-e2e` peut maintenant être utilisé comme orchestrateur moderne Binance + Bybit + OKX, sans lancer automatiquement l'ancien full-stack institutionnel.

## Nouveaux alias CLI

- `--binance-datasets` est un alias de `--datasets` pour le socle Binance.
- `--period` est un alias de `--okx-period` pour OKX.
- `--legacy-institutional` permet de revenir à l'ancien orchestrateur global complet.

## Pipeline par défaut

```text
Binance RAW -> Bronze -> Silver
             ↓
Bybit RAW -> Bronze -> Silver merge
             ↓
OKX RAW -> Bronze -> Silver merge final
```

## Commande type

```powershell
python run.py global-cross-exchange-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --period 1h `
  --start 2024-01-01 `
  --end 2024-01-05 `
  --binance-datasets klines fundingRate metrics `
  --bybit-datasets funding_history open_interest_history mark_price_kline index_price_kline premium_index_kline `
  --okx-datasets funding_rate_history open_interest_history mark_price_history index_price_history `
  --raw-root data_raw_cross85 `
  --bronze-root data_bronze_cross85 `
  --silver-root data_silver_cross85 `
  --output-root data_silver_cross85_final `
  --fetch-workers 1 `
  --bronze-workers 1 `
  --overwrite
```

## Notes

- `1h` est normalisé vers `60` pour Bybit.
- `1h` est normalisé vers `1H` pour OKX.
- OKX funding peut rester vide selon endpoint/période, mais le pipeline accepte `qa_status=empty` sans casser le merge.
