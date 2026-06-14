-- Sprint 86Y.13.4 — Stablecoin CEX netflow repaired via Dune cex.addresses resolver.
-- Semantics: stablecoin inflow to labelled Ethereum CEX wallets minus stablecoin outflow from CEX wallets.
WITH stablecoins(symbol, contract_address) AS (
    VALUES
        ('USDT', 0xdAC17F958D2ee523a2206206994597C13D831ec7),
        ('USDC', 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48),
        ('DAI',  0x6B175474E89094C44Da98b954EedeAC495271d0F)
), cex_addresses AS (
    SELECT DISTINCT
        address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'ethereum'
      AND address IS NOT NULL
), transfers AS (
    SELECT
        date_trunc('{{granularity}}', t.block_time) AS timestamp,
        'ethereum' AS chain,
        CASE
            WHEN t."to" IN (SELECT address FROM cex_addresses) THEN coalesce(t.amount_usd, 0)
            WHEN t."from" IN (SELECT address FROM cex_addresses) THEN -coalesce(t.amount_usd, 0)
            ELSE 0
        END AS signed_value_usd
    FROM tokens.transfers t
    JOIN stablecoins s
      ON t.blockchain = 'ethereum'
     AND t.contract_address = s.contract_address
    WHERE t.block_time >= TIMESTAMP '{{start_date}}'
      AND t.block_time < TIMESTAMP '{{end_date}}'
      AND (t."to" IN (SELECT address FROM cex_addresses) OR t."from" IN (SELECT address FROM cex_addresses))
)
SELECT
    timestamp,
    'cex_stablecoin_netflow' AS metric_name,
    chain,
    'STABLECOINS' AS asset,
    sum(signed_value_usd) AS value,
    'USD' AS unit,
    '{{output_granularity}}' AS granularity
FROM transfers
GROUP BY 1, 3
HAVING sum(signed_value_usd) <> 0
ORDER BY 1;
