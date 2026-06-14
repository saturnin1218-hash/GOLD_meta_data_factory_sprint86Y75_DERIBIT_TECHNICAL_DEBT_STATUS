-- Sprint 86Y.15.2 — Generic CEX Netflow Ethereum FDUSD split query.
-- Rationale: ethereum all-stablecoins query can exceed Dune 2 min timeout.
-- Output metric_name remains generic_cex_netflow for chain+asset aggregation downstream.
WITH cex_addresses AS (
    SELECT DISTINCT address
    FROM cex.addresses
    WHERE address IS NOT NULL
      AND lower(cast(blockchain AS varchar)) = 'ethereum'
), transfers AS (
    SELECT
        date_trunc('{{granularity}}', t.block_time) AS bucket_ts,
        lower(cast(t.blockchain AS varchar)) AS chain,
        upper(coalesce(nullif(cast(t.symbol AS varchar), ''), 'UNKNOWN')) AS asset,
        CASE
            WHEN t."to" = c.address THEN coalesce(cast(t.amount_usd AS double), 0)
            WHEN t."from" = c.address THEN -coalesce(cast(t.amount_usd AS double), 0)
            ELSE 0
        END AS signed_usd
    FROM tokens.transfers t
    JOIN cex_addresses c
      ON t."to" = c.address OR t."from" = c.address
    WHERE t.block_time >= TIMESTAMP '{{start_date}}'
      AND t.block_time < TIMESTAMP '{{end_date}}'
      AND lower(cast(t.blockchain AS varchar)) = 'ethereum'
      AND upper(cast(t.symbol AS varchar)) = 'FDUSD'
)
SELECT
    bucket_ts AS timestamp,
    'generic_cex_netflow' AS metric_name,
    chain,
    asset,
    sum(signed_usd) AS value,
    'USD' AS unit,
    '{{output_granularity}}' AS granularity
FROM transfers
GROUP BY 1, 3, 4
HAVING abs(sum(signed_usd)) > 0
ORDER BY 1, 3, 4;
