# Sprint 86Y.8A.13.1 — DefiLlama Multi-Month Silver Resolver

## Objectif

Intégrer DefiLlama dans le GOLD avec résolution automatique des Silver mensuels lorsqu'un `date-token` agrégé est demandé, par exemple `2024-H1`.

## Correction

Avant, la commande cherchait un fichier unique :

```text
silver_merged_BTCUSDT_1h_2024-H1.parquet
```

Désormais, si ce fichier n'existe pas, elle résout automatiquement :

```text
silver_merged_BTCUSDT_1h_2024-01.parquet
...
silver_merged_BTCUSDT_1h_2024-06.parquet
```

puis concatène, filtre la fenêtre exacte et déduplique les timestamps.

## Commande

```powershell
python run.py defillama-gold-wiring `
  --symbols BTCUSDT `
  --start 2024-01-01 `
  --end 2024-07-01 `
  --interval 1h `
  --date-token 2024-H1 `
  --project-root C:\Users\satur\Desktop\meta_data-V1 `
  --output-root reports\gold_defillama_btc_h1 `
  --publication-lag 12h `
  --overwrite `
  --continue-on-error
```
