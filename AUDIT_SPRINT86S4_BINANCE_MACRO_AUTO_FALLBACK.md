# Sprint 86S4 — binance-macro-e2e AUTO fallback routing fix

## Problème corrigé

Le pipeline `binance-macro-e2e --macro-source AUTO` pouvait encore bloquer toute l'exécution lorsqu'une série routée vers ALFRED échouait au fetch, notamment `M2SL` avec une erreur HTTP 500 côté FRED/ALFRED.

Avant correction, le fetch ALFRED était fait en batch pour toutes les séries `alfred_series`. Une seule erreur sur une série faisait échouer tout le pipeline avant que les séries FRED puissent être téléchargées et matérialisées.

## Correction

Dans `src/meta_data_factory/cli.py`, la fonction `_cmd_binance_macro_e2e` fetch désormais les séries ALFRED une par une en mode `AUTO`.

- En mode `ALFRED`, le comportement reste strict : une erreur ALFRED reste bloquante.
- En mode `AUTO`, une erreur ALFRED sur une série individuelle déclenche un fallback FRED pour cette série.
- Le routage JSON final expose désormais `alfred_fallbacks`, avec `series_id`, source d'origine, source de fallback et raison de l'échec.
- `routing[series_id]` devient `FRED_FALLBACK_FROM_ALFRED` pour les séries reroutées.

## Cas validé attendu

`M2SL`, qui peut échouer via ALFRED avec HTTP 500, doit être retentée via FRED sans bloquer l'ensemble du `binance-macro-e2e`.

Commande cible :

```powershell
python run.py binance-macro-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --macro-source AUTO `
  --overwrite
```

## Validation minimale

Après exécution, vérifier dans le JSON de sortie :

- `status: ok`
- `macro.alfred_fallbacks` contient potentiellement `M2SL` si ALFRED échoue
- `macro.routing.M2SL` vaut `FRED_FALLBACK_FROM_ALFRED` en cas de fallback
- le silver contient `macro_m2sl_value`
- le silver contient `macro_bamlh0a0hym2_value`

