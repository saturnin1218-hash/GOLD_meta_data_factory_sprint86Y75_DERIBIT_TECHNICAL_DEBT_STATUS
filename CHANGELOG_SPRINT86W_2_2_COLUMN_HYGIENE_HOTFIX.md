# Sprint 86W.2.2 — Column Hygiene Hotfix

## Objectif

Éliminer les colonnes résiduelles suffixées `_x` / `_y` dans le Silver Global enrichi Deribit options avant passage Gold / ML.

## Problème corrigé

Le merge Deribit historical options pouvait laisser apparaître des colonnes ambiguës issues de pandas, notamment :

- `bar_open_time_x`
- `bar_open_time_y`

Ces colonnes sont dangereuses car elles rendent le schéma instable et masquent la provenance exacte des timestamps.

## Correctif

Fichier modifié :

- `src/meta_data_factory/sources/deribit/options_history.py`

Ajouts :

- préfixage des colonnes temporelles Deribit avant merge ;
- `bar_open_time` Deribit devient `deribit_opt_hist_bar_open_time` ou `deribit_opt_bar_open_time` selon le flux ;
- `bar_close_time` Deribit devient `deribit_opt_hist_bar_close_time` ou `deribit_opt_bar_close_time` ;
- nettoyage final du schéma après merge ;
- blocage fail-fast de toute colonne suffixée `_x` / `_y` ;
- ajout du bloc `column_hygiene` dans les manifests Silver Deribit options merged.

## Tests ajoutés

Fichier ajouté :

- `tests/test_sprint86w22_column_hygiene_hotfix.py`

Contrôles :

- aucune colonne finale ne doit finir par `_x` ou `_y` ;
- `bar_open_time` Binance/base reste conservé ;
- le timestamp Deribit est préfixé proprement ;
- une colonne inconnue comme `mystery_x` déclenche une erreur bloquante.

## Commandes de test

```powershell
python -m pytest -q tests/test_sprint86w22_column_hygiene_hotfix.py
python -m py_compile src/meta_data_factory/sources/deribit/options_history.py
```

## Commande de validation terrain recommandée

```powershell
python run.py deribit-options-advanced-flow-auto-e2e `
  --symbol BTCUSDT `
  --currency BTC `
  --interval 1h `
  --date-token 2024-01 `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --base-silver-root data_silver `
  --raw-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --output-root data_silver_all_deribit_options `
  --overwrite
```

Puis vérifier :

```powershell
python -c "import pandas as pd; f=r'data_silver_all_deribit_options\BTCUSDT\1h\2024\01\silver_deribit_options_history_merged_BTCUSDT_1h_2024-01.parquet'; df=pd.read_parquet(f); print([c for c in df.columns if c.endswith('_x') or c.endswith('_y')]); print([c for c in df.columns if 'bar_open_time' in c])"
```

Résultat attendu :

```text
[]
```
