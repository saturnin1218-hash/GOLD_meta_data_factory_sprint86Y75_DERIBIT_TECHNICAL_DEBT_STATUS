# Sprint 86Y.17.5 — Dune Bridge Asset Route Flow Gold Integration + Local-First

## Ajout

- Intégration de `bridge_asset_route_flow` dans `config/dune/dune_metrics.yml`.
- Ajout du SQL `config/dune/sql/bridge_asset_route_flow.sql`.
- Ajout du module Python `src/meta_data_factory/sources/dune/bridge_asset_route_flow.py`.
- Ajout de la commande CLI :

```powershell
python run.py dune-bridge-asset-route-flow-inject `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --granularity 1d `
  --symbol ETHUSDT `
  --overwrite
```

## Local-first Dune

Le fetch Dune devient local-first par défaut : si un RAW + manifest existent localement, le pipeline réutilise le local et n'appelle pas Dune, même si le SQL/hash ou l'overwrite changent.

Pour exécuter réellement Dune, il faut désormais utiliser explicitement :

```powershell
--force-dune-execute
```

Un flag de désactivation existe pour `dune-fetch` :

```powershell
--no-local-first
```

## Limitation assumée

`bridge_asset_route_flow` est validé comme flux bridge USD agrégé :

```text
asset = ALL_ASSETS_USD
asset_resolution = aggregate_usd_bucket_not_token_level
```

Le sprint `stablecoin_chain_rotation via bridges_evms.flows` reste rejeté pour coût après consommation excessive observée.
