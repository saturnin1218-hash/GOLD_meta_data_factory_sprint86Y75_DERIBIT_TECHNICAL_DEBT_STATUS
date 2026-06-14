# Dune Roadmap — Sprint 86Y.16

## Production Dune Core

- `generic_cex_netflow`
- `stablecoin_net_issuance`
- `stablecoin_supply_by_chain_token`
- `bridge_chain_netflow`
- `defi_lending_global_stress`
- `chain_whale_to_cex_flow`

## Removed / research only

- `bridge_flows_by_route`: research_only because credit-cost is too high and Silver cardinality explodes.
- `generic_cex_netflow_ethereum_fdusd`: removed from production because it returned no rows on the January 2024 validation window.

## Sprint 86Y.16 scope

`chain_whale_to_cex_flow` is implemented as split Dune SQL queries:

- `chain_whale_to_cex_flow_btc`
- `chain_whale_to_cex_flow_ethereum`
- `chain_whale_to_cex_flow_arbitrum`
- `chain_whale_to_cex_flow_base`
- `chain_whale_to_cex_flow_optimism`
- `chain_whale_to_cex_flow_polygon`
- `chain_whale_to_cex_flow_avalanche_c`
- `chain_whale_to_cex_flow_bnb`

All split queries emit the same logical metric:

```text
chain_whale_to_cex_flow
```

with dimensions:

```text
timestamp, chain, asset, value, unit, granularity
```

## Thresholds

- EVM stablecoins: transfer to labelled CEX wallet with `amount_usd >= 1,000,000`.
- Bitcoin: output to labelled CEX wallet with `value >= 100 BTC`.

## Technical debt

- `DT-DUNE-001`: Generic CEX Netflow economic normalization.
- `DT-DUNE-002`: Chain Whale Flow economic normalization, including USD normalization for BTC and asset-specific relative thresholds.
