-- Sprint 86Y.13.4 — ETH CEX netflow repaired via Dune cex.addresses resolver.
-- Semantics: ETH inflow to labelled CEX wallets minus ETH outflow from labelled CEX wallets.
WITH cex_addresses AS (
    SELECT DISTINCT
        address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'ethereum'
      AND address IS NOT NULL
), eth_transfers AS (
    SELECT
        date_trunc('{{granularity}}', block_time) AS timestamp,
        CASE
            WHEN "to" IN (SELECT address FROM cex_addresses) THEN cast(value AS double) / 1e18
            WHEN "from" IN (SELECT address FROM cex_addresses) THEN -cast(value AS double) / 1e18
            ELSE 0
        END AS signed_value_eth
    FROM ethereum.traces
    WHERE block_time >= TIMESTAMP '{{start_date}}'
      AND block_time < TIMESTAMP '{{end_date}}'
      AND success = true
      AND value > 0
      AND ("to" IN (SELECT address FROM cex_addresses) OR "from" IN (SELECT address FROM cex_addresses))
)
SELECT
    timestamp,
    'eth_cex_netflow' AS metric_name,
    'ethereum' AS chain,
    'ETH' AS asset,
    sum(signed_value_eth) AS value,
    'ETH' AS unit,
    '{{output_granularity}}' AS granularity
FROM eth_transfers
GROUP BY 1
HAVING sum(signed_value_eth) <> 0
ORDER BY 1;
