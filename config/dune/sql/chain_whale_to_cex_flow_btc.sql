-- Sprint 86Y.16 — Chain Whale -> CEX Flow: Bitcoin native BTC.
-- Optimized split query. BTC whale threshold is native-only for now.
-- DT-DUNE-002: add USD normalization / dynamic threshold once reliable BTC price join is added.
WITH cex_addresses AS (
    SELECT DISTINCT
        lower(from_utf8(from_hex(substr(cast(address AS varchar), 3)))) AS address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'bitcoin'
      AND address IS NOT NULL
), whale_inflows AS (
    SELECT
        date_trunc('{{granularity}}', o.block_time) AS bucket_ts,
        sum(cast(o.value AS double)) AS whale_inflow_btc
    FROM bitcoin.outputs o
    JOIN cex_addresses c
      ON lower(cast(o.address AS varchar)) = c.address
    WHERE o.block_time >= TIMESTAMP '{{start_date}}'
      AND o.block_time < TIMESTAMP '{{end_date}}'
      AND o.address IS NOT NULL
      AND cast(o.value AS double) >= 100
    GROUP BY 1
)
SELECT
    bucket_ts AS timestamp,
    'chain_whale_to_cex_flow' AS metric_name,
    'bitcoin' AS chain,
    'BTC' AS asset,
    whale_inflow_btc AS value,
    'BTC' AS unit,
    '{{output_granularity}}' AS granularity
FROM whale_inflows
WHERE whale_inflow_btc <> 0
ORDER BY 1;
