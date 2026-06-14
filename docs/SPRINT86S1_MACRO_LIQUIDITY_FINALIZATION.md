# Sprint 86S.1 — Finalisation Macro Liquidity

Objectif: sécuriser la mise en production du bloc FRED/ALFRED Macro Liquidity ajouté en Sprint 86S.

## Corrections appliquées

1. **Anti-silent-drop des séries macro demandées**
   - Le Silver merge échoue désormais si une série explicitement demandée dans `--macro-series` n'apparaît pas réellement dans le merge final.
   - Cela évite le cas observé où `BAMLH0A0HYM2` était présent dans le fingerprint mais absent des colonnes Silver et du coverage report.

2. **Résilience HTTP FRED/ALFRED**
   - Ajout d'un retry exponentiel sur les erreurs HTTP temporaires: `429`, `500`, `502`, `503`, `504`.
   - Ajout d'une pause courte entre séries FRED/ALFRED pour réduire les erreurs de rate limit.
   - La pause peut être réglée via la variable d'environnement:

```powershell
$env:FRED_REQUEST_SLEEP_SEC="1.0"
```

## Commandes de pré-fetch recommandées

Pour éviter les `HTTP 429`, précharger les séries une par une:

```powershell
python run.py macro-fred-fetch --series DGS2 --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
python run.py macro-fred-fetch --series DGS10 --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
python run.py macro-fred-fetch --series WALCL --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
python run.py macro-fred-fetch --series RRPONTSYD --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
python run.py macro-fred-fetch --series STLFSI4 --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
python run.py macro-fred-fetch --series BAMLH0A0HYM2 --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
```

Pour `FEDFUNDS` et `M2SL`, le mode strict reste ALFRED en `AUTO`:

```powershell
python run.py macro-alfred-fetch --series FEDFUNDS --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
python run.py macro-alfred-fetch --series M2SL --start 2020-01-01 --end 2026-01-01 --raw-root data_raw --overwrite
```

Si `M2SL` renvoie encore une erreur ALFRED 500 en output_type complet, garder `M2SL` hors du run Silver principal et le traiter dans un sprint dédié, plutôt que de basculer silencieusement en FRED revised snapshot.

## Commande Silver recommandée après pré-fetch

```powershell
$env:FRED_REQUEST_SLEEP_SEC="1.0"

python run.py binance-macro-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2020-01-01 `
  --end 2026-01-01 `
  --datasets klines fundingRate `
  --macro-series FEDFUNDS DGS2 DGS10 WALCL RRPONTSYD STLFSI4 BAMLH0A0HYM2 `
  --macro-source AUTO `
  --macro-publication-lag 1D `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --silver-root data_silver `
  --reuse-raw `
  --overwrite
```

## Validation attendue

Dans chaque manifest Silver:

- `qa_report.passed = true`
- `negative_availability_age_count = 0`
- `coverage_report.macro.coverage_avg_per_series = 1.0` ou proche selon période
- présence réelle des colonnes:
  - `macro_walcl_value`
  - `macro_rrpontsyd_value`
  - `macro_stlfsi4_value`
  - `macro_bamlh0a0hym2_value`

Si une série demandée manque, le run doit désormais échouer explicitement.
