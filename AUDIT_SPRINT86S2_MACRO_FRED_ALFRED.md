# Audit Sprint 86S.2 — FRED/ALFRED Macro Liquidity

## Diagnostic

1. `M2SL` est routée vers ALFRED en mode strict, car elle est dans `REVISION_SENSITIVE_SERIES`. C'est conceptuellement correct pour éviter un lookahead, mais l'appel ALFRED `output_type=2` peut provoquer des erreurs HTTP 500 côté API. Le code avait bien un retry bas niveau dans `fetch_fred_series`, mais plusieurs commandes CLI n'exposaient/passaient pas réellement `--max-retries` / `--retry-backoff-sec`, et `fetch_many_alfred_series` n'avait pas ces paramètres.

2. `BAMLH0A0HYM2` est une série de marché/liquidité routée vers FRED en mode `AUTO`. Le Bronze `macroFRED` peut donc être correct, mais le Silver peut la déclarer absente si le run force `macro_dataset=macroALFRED`. Le piège principal venait du sous-commande `binance-macro-e2e`, dont le défaut était encore `--macro-source ALFRED`, alors que la documentation Sprint 86S.1 recommande explicitement `AUTO`.

3. `silver_merge.py` contient déjà un correctif partiel : il valide les séries demandées contre le Bronze chargé avant de conclure qu'elles sont absentes, et il crée des colonnes stables pour les séries chargées mais sans valeur PIT disponible. La logique est saine si `macro_dataset=auto` voit bien `macroALFRED` + `macroFRED`.

## Correctifs appliqués dans ce zip

- Défaut de `binance-macro-e2e` changé de `ALFRED` vers `AUTO`.
- `fetch_many_alfred_series()` accepte maintenant `max_http_retries`, `retry_backoff_sec`, `request_sleep_sec`.
- Les commandes CLI macro passent réellement `--max-retries` et `--retry-backoff-sec` au fetcher FRED/ALFRED.
- Les commandes `macro-fred-fetch`, `macro-fred-e2e`, `macro-alfred-fetch`, `macro-alfred-e2e` exposent maintenant les options de retry.

## Commande recommandée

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

## Traitement de M2SL

Ne pas basculer silencieusement `M2SL` vers FRED dans le run principal si tu veux rester PIT strict. Si ALFRED continue à renvoyer HTTP 500, fais un run principal sans `M2SL`, puis un sprint dédié `M2SL_ALFRED_FALLBACK` avec tests `output_type=3`, `output_type=4`, et éventuellement fenêtres plus courtes de vintages.
