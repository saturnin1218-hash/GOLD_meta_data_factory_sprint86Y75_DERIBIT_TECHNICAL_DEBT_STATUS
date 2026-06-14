-- Sprint 86Y.15 — Generic CEX Netflow Production Candidate.
--
-- Purpose:
--   Produce one canonical CEX netflow metric with chain + asset dimensions.
--
-- Current production-safe scope:
--   1) Bitcoin native BTC netflow via bitcoin.inputs / bitcoin.outputs.
--   2) EVM stablecoin CEX netflow by chain + stablecoin symbol via tokens.transfers.
--
-- Important economic-normalization note:
--   The canonical Dune Bronze schema currently supports a single numeric `value`.
--   In this first production candidate:
--     * BTC rows are native BTC units.
--     * EVM stablecoin rows are USD-valued stablecoin flows.
--   Full cross-asset comparability, including value_usd for native assets,
--   netflow_pct_mcap and z-scores, is intentionally deferred under DT-DUNE-001.
--
-- Required canonical output schema:
--   timestamp, metric_name, chain, asset, value, unit, granularity

WITH btc_cex_addresses AS (
    SELECT DISTINCT
        lower(from_utf8(from_hex(substr(cast(address AS varchar), 3)))) AS address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'bitcoin'
      AND address IS NOT NULL
),
btc_inflows AS (
    SELECT
        date_trunc('{{granularity}}', o.block_time) AS bucket_ts,
        sum(cast(o.value AS double)) AS inflow_btc
    FROM bitcoin.outputs o
    JOIN btc_cex_addresses c
      ON lower(cast(o.address AS varchar)) = c.address
    WHERE o.block_time >= TIMESTAMP '{{start_date}}'
      AND o.block_time < TIMESTAMP '{{end_date}}'
      AND o.address IS NOT NULL
    GROUP BY 1
),
btc_outflows AS (
    SELECT
        date_trunc('{{granularity}}', i.block_time) AS bucket_ts,
        sum(cast(i.value AS double)) AS outflow_btc
    FROM bitcoin.inputs i
    JOIN btc_cex_addresses c
      ON lower(cast(i.address AS varchar)) = c.address
    WHERE i.block_time >= TIMESTAMP '{{start_date}}'
      AND i.block_time < TIMESTAMP '{{end_date}}'
      AND i.address IS NOT NULL
      AND coalesce(i.is_coinbase, false) = false
    GROUP BY 1
),
btc_calendar AS (
    SELECT bucket_ts FROM btc_inflows
    UNION
    SELECT bucket_ts FROM btc_outflows
),
btc_rows AS (
    SELECT
        c.bucket_ts AS timestamp,
        'generic_cex_netflow' AS metric_name,
        'bitcoin' AS chain,
        'BTC' AS asset,
        coalesce(i.inflow_btc, 0) - coalesce(o.outflow_btc, 0) AS value,
        'BTC' AS unit,
        '{{output_granularity}}' AS granularity
    FROM btc_calendar c
    LEFT JOIN btc_inflows i ON c.bucket_ts = i.bucket_ts
    LEFT JOIN btc_outflows o ON c.bucket_ts = o.bucket_ts
    WHERE coalesce(i.inflow_btc, 0) <> 0
       OR coalesce(o.outflow_btc, 0) <> 0
),
evm_cex_addresses AS (
    SELECT DISTINCT
        lower(cast(blockchain AS varchar)) AS chain,
        address
    FROM cex.addresses
    WHERE address IS NOT NULL
      AND lower(cast(blockchain AS varchar)) IN (
          'ethereum', 'arbitrum', 'base', 'optimism', 'polygon', 'avalanche_c', 'bnb'
      )
),
evm_stablecoin_transfers AS (
    SELECT
        date_trunc('{{granularity}}', t.block_time) AS timestamp,
        lower(cast(t.blockchain AS varchar)) AS chain,
        upper(coalesce(nullif(cast(t.symbol AS varchar), ''), 'UNKNOWN')) AS asset,
        CASE
            WHEN t."to" = c.address THEN coalesce(cast(t.amount_usd AS double), 0)
            WHEN t."from" = c.address THEN -coalesce(cast(t.amount_usd AS double), 0)
            ELSE 0
        END AS signed_usd
    FROM tokens.transfers t
    JOIN evm_cex_addresses c
      ON lower(cast(t.blockchain AS varchar)) = c.chain
     AND (t."to" = c.address OR t."from" = c.address)
    WHERE t.block_time >= TIMESTAMP '{{start_date}}'
      AND t.block_time < TIMESTAMP '{{end_date}}'
      AND lower(cast(t.blockchain AS varchar)) IN (
          'ethereum', 'arbitrum', 'base', 'optimism', 'polygon', 'avalanche_c', 'bnb'
      )
      AND upper(cast(t.symbol AS varchar)) IN ('USDT', 'USDC', 'DAI', 'FDUSD', 'TUSD')
),
evm_rows AS (
    SELECT
        timestamp,
        'generic_cex_netflow' AS metric_name,
        chain,
        asset,
        sum(signed_usd) AS value,
        'USD' AS unit,
        '{{output_granularity}}' AS granularity
    FROM evm_stablecoin_transfers
    GROUP BY 1, 3, 4
    HAVING abs(sum(signed_usd)) > 0
)
SELECT timestamp, metric_name, chain, asset, value, unit, granularity FROM btc_rows
UNION ALL
SELECT timestamp, metric_name, chain, asset, value, unit, granularity FROM evm_rows
ORDER BY 1, 3, 4;
