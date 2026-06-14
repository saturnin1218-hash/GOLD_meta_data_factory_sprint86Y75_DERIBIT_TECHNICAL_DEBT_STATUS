-- Sprint 86Y.13.4 — Whale -> CEX flow repaired via Dune cex.addresses resolver.
-- Semantics: USD value of large token transfers (>= 1M USD) into labelled Ethereum CEX wallets.
WITH cex_addresses AS (
    SELECT DISTINCT
        address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'ethereum'
      AND address IS NOT NULL
), whale_transfers AS (
    SELECT
        date_trunc('{{granularity}}', t.block_time) AS timestamp,
        'ethereum' AS chain,
        coalesce(t.symbol, 'UNKNOWN') AS asset,
        coalesce(t.amount_usd, 0) AS value_usd
    FROM tokens.transfers t
    WHERE t.blockchain = 'ethereum'
      AND t.block_time >= TIMESTAMP '{{start_date}}'
      AND t.block_time < TIMESTAMP '{{end_date}}'
      AND t."to" IN (SELECT address FROM cex_addresses)
      AND coalesce(t.amount_usd, 0) >= 1000000
)
SELECT
    timestamp,
    'whale_to_cex_flow' AS metric_name,
    chain,
    'ALL' AS asset,
    sum(value_usd) AS value,
    'USD' AS unit,
    '{{output_granularity}}' AS granularity
FROM whale_transfers
GROUP BY 1, 3
HAVING sum(value_usd) <> 0
ORDER BY 1;
