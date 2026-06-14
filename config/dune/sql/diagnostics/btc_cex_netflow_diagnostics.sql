-- Sprint 86Y.13.2 BTC CEX address match health diagnostic.
-- Produces a compact encoded diagnostic value:
-- address_count + output_match_rows / 1e6 + input_match_rows / 1e12.
WITH _params AS (
    SELECT date_trunc('{{granularity}}', TIMESTAMP '{{start_date}}') AS bucket_ts
),
cex_addresses AS (
    SELECT DISTINCT
        lower(from_utf8(from_hex(substr(cast(address AS varchar), 3)))) AS address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'bitcoin'
      AND address IS NOT NULL
),
label_stats AS (
    SELECT count(*) AS address_count FROM cex_addresses
),
output_matches AS (
    SELECT count(*) AS output_match_rows
    FROM bitcoin.outputs o
    JOIN cex_addresses c ON lower(cast(o.address AS varchar)) = c.address
    WHERE o.block_time >= TIMESTAMP '{{start_date}}'
      AND o.block_time < TIMESTAMP '{{end_date}}'
      AND o.address IS NOT NULL
),
input_matches AS (
    SELECT count(*) AS input_match_rows
    FROM bitcoin.inputs i
    JOIN cex_addresses c ON lower(cast(i.address AS varchar)) = c.address
    WHERE i.block_time >= TIMESTAMP '{{start_date}}'
      AND i.block_time < TIMESTAMP '{{end_date}}'
      AND i.address IS NOT NULL
      AND coalesce(i.is_coinbase, false) = false
)
SELECT
    (SELECT bucket_ts FROM _params) AS timestamp,
    'btc_cex_netflow_diagnostics' AS metric_name,
    'bitcoin' AS chain,
    'BTC' AS asset,
    cast(address_count AS double)
      + cast(output_match_rows AS double) / 1000000.0
      + cast(input_match_rows AS double) / 1000000000000.0 AS value,
    'encoded_count' AS unit,
    '{{output_granularity}}' AS granularity
FROM label_stats, output_matches, input_matches;
