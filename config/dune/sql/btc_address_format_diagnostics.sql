-- Sprint 86Y.13.2 BTC address format diagnostic.
-- Bronze-compatible: returns a single health row. Use rendered SQL/live validate to inspect format manually if needed.
WITH _params AS (
    SELECT date_trunc('{{granularity}}', TIMESTAMP '{{start_date}}') AS bucket_ts
),
cex_addresses AS (
    SELECT DISTINCT lower(from_utf8(from_hex(substr(cast(address AS varchar), 3)))) AS address
    FROM cex.addresses
    WHERE lower(cast(blockchain AS varchar)) = 'bitcoin'
      AND address IS NOT NULL
),
outputs AS (
    SELECT DISTINCT lower(cast(address AS varchar)) AS address
    FROM bitcoin.outputs
    WHERE block_time >= TIMESTAMP '{{start_date}}'
      AND block_time < TIMESTAMP '{{end_date}}'
      AND address IS NOT NULL
),
stats AS (
    SELECT
        (SELECT count(*) FROM cex_addresses) AS decoded_cex_address_count,
        (SELECT count(*) FROM outputs) AS output_address_count,
        (SELECT count(*) FROM outputs o JOIN cex_addresses c ON o.address = c.address) AS matched_output_address_count
)
SELECT
    (SELECT bucket_ts FROM _params) AS timestamp,
    'btc_address_format_diagnostics' AS metric_name,
    'bitcoin' AS chain,
    'BTC' AS asset,
    cast(decoded_cex_address_count AS double)
      + cast(matched_output_address_count AS double) / 1000000.0 AS value,
    'encoded_count' AS unit,
    '{{output_granularity}}' AS granularity
FROM stats;
