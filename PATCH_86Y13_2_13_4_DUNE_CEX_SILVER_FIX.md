# Patch 86Y.13.2 / 86Y.13.4 — Dune CEX Resolver + Silver Bundle Fix

Corrections incluses :

1. `btc_cex_netflow.sql`
   - Décodage des adresses Bitcoin Dune `cex.addresses` stockées en hex ASCII.
   - Correction validée en live : `btc_cex_netflow` produit 7 lignes sur 2024-01-01 → 2024-01-08.

2. `dune_corepack_v1.sql`
   - Même correction de décodage BTC dans le corepack.
   - Correction validée en live : `dune_corepack_v1` produit maintenant `btc_cex_netflow` + `stablecoin_net_issuance`.

3. `src/meta_data_factory/normalization/dune_silver.py`
   - Correction du filtrage Silver pour les bundles multi-métriques.
   - Avant : `metric_name == cfg.metric`, ce qui supprimait les sous-métriques du corepack.
   - Après : `metric_name in cfg.output_metrics`.

4. `src/meta_data_factory/sources/dune/config.py`
   - Résolution des `sql_file` dans des sous-dossiers, par exemple `diagnostics/*.sql`.

5. Diagnostics Dune ajoutés :
   - `btc_cex_netflow_diagnostics`
   - `btc_address_format_diagnostics`

Tests locaux exécutés :

```bash
python -m pytest tests/test_sprint60_dune_cost_optimization.py tests/test_sprint59_3_dune_silver.py -q
# 6 passed
```

Validation live effectuée pendant le debug :

- `btc_cex_netflow`: OK, 7 lignes.
- `dune_corepack_v1`: OK, 14 lignes = 7 `btc_cex_netflow` + 7 `stablecoin_net_issuance`.
- Silver Dune : merge 744 lignes, 6998 colonnes, `negative_age_count = 0` avant correction Silver bundle ; après patch, les sous-métriques du corepack ne devraient plus être filtrées.
