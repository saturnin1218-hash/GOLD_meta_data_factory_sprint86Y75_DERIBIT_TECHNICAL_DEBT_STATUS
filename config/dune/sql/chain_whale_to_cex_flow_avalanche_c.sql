-- Sprint 86Y.16 — Chain Whale -> CEX Flow: avalanche_c stablecoins.
-- Optimized split query: one chain per Dune execution to avoid 2-minute timeouts.
-- Semantics: large stablecoin transfers (>= 1M USD) into labelled CEX wallets.
WITH cex_addresses AS (
    SELECT DISTINCT address
    FROM cex.addresses
    WHERE address IS NOT NULL
      AND lower(cast(blockchain AS varchar)) = 'avalanche_c'
), whale_transfers AS (
    SELECT
        date_trunc('{{granularity}}', t.block_time) AS bucket_ts,
        lower(cast(t.blockchain AS varchar)) AS chain,
        upper(coalesce(nullif(cast(t.symbol AS varchar), ''), 'UNKNOWN')) AS asset,
        coalesce(cast(t.amount_usd AS double), 0) AS value_usd
    FROM tokens.transfers t
    JOIN cex_addresses c
      ON t."to" = c.address
    WHERE t.block_time >= TIMESTAMP '{{start_date}}'
      AND t.block_time < TIMESTAMP '{{end_date}}'
      AND lower(cast(t.blockchain AS varchar)) = 'avalanche_c'
      AND upper(cast(t.symbol AS varchar)) IN ('USDT', 'USDC', 'DAI', 'FDUSD', 'TUSD')
      AND coalesce(cast(t.amount_usd AS double), 0) >= 1000000
)
SELECT
    bucket_ts AS timestamp,
    'chain_whale_to_cex_flow' AS metric_name,
    chain,
    asset,
    sum(value_usd) AS value,
    'USD' AS unit,
    '{{output_granularity}}' AS granularity
FROM whale_transfers
GROUP BY 1, 3, 4
HAVING sum(value_usd) <> 0
ORDER BY 1, 3, 4;
