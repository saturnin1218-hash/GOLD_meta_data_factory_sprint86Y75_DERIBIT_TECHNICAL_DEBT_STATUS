# Sprint 85B — Collection Coverage Audit

## Objectif
Ajouter une commande d'audit multi-source permettant de vérifier l'état réel de la collecte avant de poursuivre le feature engineering.

## Commande ajoutée

```powershell
python run.py collection-coverage-audit `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-01-10 `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --silver-root data_silver `
  --gold-root data_gold `
  --output-path manifests/collection_coverage_audit.json
```

## Sources auditées
- Binance
- Dune
- Deribit
- Bybit
- OKX
- yfinance
- FRED
- ALFRED
- DefiLlama

## Informations produites
- statut par source : OK / PARTIAL / ABSENT
- fichiers RAW / Bronze / Silver / Gold
- manifests détectés
- somme des row_count dans les manifests
- negative_age_count si disponible
- granularités vues
- date tokens vus
- chemins exemples
- warnings opérationnels

## Tests
- `tests/test_sprint85B_collection_coverage_audit.py`
- Résultat local : 2 passed
