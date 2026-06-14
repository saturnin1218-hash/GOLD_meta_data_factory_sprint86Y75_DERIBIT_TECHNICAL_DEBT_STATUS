# Sprint 86Y.15 — Generic CEX Netflow Production Candidate

## Objectif

Introduire une métrique Dune générique :

```text
generic_cex_netflow
```

avec dimensions :

```text
chain
asset
```

au lieu de créer une métrique spécifique pour chaque actif (`btc_cex_netflow`, `eth_cex_netflow`, etc.).

## Périmètre de cette version

Cette première version production-candidate couvre :

- Bitcoin native BTC netflow via `bitcoin.inputs` / `bitcoin.outputs` ;
- EVM stablecoin netflow par chaîne et token via `tokens.transfers` ;
- chaînes EVM activées : `ethereum`, `arbitrum`, `base`, `optimism`, `polygon`, `avalanche_c`, `bnb` ;
- stablecoins activés : `USDT`, `USDC`, `DAI`, `FDUSD`, `TUSD`.

## Schéma Dune canonique

Le SQL retourne le schéma Dune compatible Bronze/Silver existant :

```text
timestamp
metric_name
chain
asset
value
unit
granularity
```

## Note importante sur la normalisation

La normalisation économique complète n'est pas encore réalisée.

Dans cette version :

- les lignes BTC sont en unité native `BTC` ;
- les lignes stablecoins EVM sont en `USD` ;
- les features relatives `netflow_pct_mcap`, `netflow_pct_exchange_balance`, `zscore_30d`, `zscore_90d` sont reportées.

Cette dette est suivie sous `DT-DUNE-001`.

## Commande de validation

```powershell
python run.py dune-sql-validate `
  --metrics generic_cex_netflow `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --granularity 1d `
  --live
```

Puis :

```powershell
python run.py dune-incremental-e2e `
  --metrics generic_cex_netflow `
  --start 2024-01-01 `
  --end 2024-01-08 `
  --granularity 1d `
  --raw-root data_raw_dune `
  --bronze-root data_bronze_dune `
  --output-root reports\dune_generic_cex_netflow_probe `
  --skip-silver `
  --force-dune-execute `
  --overwrite
```
