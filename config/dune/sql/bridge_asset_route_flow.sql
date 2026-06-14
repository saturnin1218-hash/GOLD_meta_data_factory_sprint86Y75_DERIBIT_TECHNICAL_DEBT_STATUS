-- Sprint 86Y.17.5 — Bridge Asset Route Flow Gold Integration
-- Local-first/cost-safe source: same low-cost aggregated pattern validated in 86Y.17.3C.
-- NOTE: asset is intentionally ALL_ASSETS_USD because bridges_evms.flows does not expose reliable token symbol here.
SELECT
  date_trunc('{{granularity}}', deposit_block_time) AS timestamp,
  'bridge_asset_route_flow' AS metric_name,
  lower(deposit_chain) AS source_chain,
  lower(withdrawal_chain) AS destination_chain,
  lower(withdrawal_chain) AS chain,
  'ALL_ASSETS_USD' AS asset,
  COALESCE(bridge_name, 'unknown_bridge') AS bridge,
  lower(deposit_chain) || '->' || lower(withdrawal_chain) AS route,
  SUM(amount_usd) AS value,
  'usd' AS unit,
  '{{output_granularity}}' AS granularity
FROM bridges_evms.flows
WHERE deposit_block_time >= TIMESTAMP '{{start_date}}'
  AND deposit_block_time <  TIMESTAMP '{{end_date}}'
  AND amount_usd IS NOT NULL
GROUP BY 1,2,3,4,5,6,7,8,10,11
