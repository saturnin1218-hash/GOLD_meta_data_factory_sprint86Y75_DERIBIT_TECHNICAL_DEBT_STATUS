# Sprint 86Y.5A.3E — DBnomics Core16 Whitelist Injection

This patch injects a compact **DBnomics Core16** whitelist into `config/dbnomics_whitelist_controlled.json`.

## Goal

Enable the existing DBnomics pipeline to collect a small set of institutional macro series:

```text
DBnomics Core16 → Raw → Bronze → Silver
```

No new DBnomics fetcher, bronze parser or silver builder is added. The existing code already supports `PROVIDER/DATASET/SERIES` specs.

## Why Core16 instead of 311 validated series?

The 311 validated series are useful for research, but too large for first production integration. Core16 is designed to avoid:

- duplicate information already collected by FRED/ALFRED;
- excessive collinearity;
- overfitting risk;
- slow backfills;
- noisy macro factors.

## Existing FRED/ALFRED overlap considered

The current macro block already covers the US side well, including Fed policy rate, US yields, M2, Fed balance sheet, reverse repo, financial stress, high-yield spread, CPI, unemployment, broad dollar and VIX.

Therefore Core16 focuses on complementary DBnomics content:

- BIS global liquidity indicators;
- BIS total credit and credit gaps;
- BIS debt service ratios;
- non-US central bank policy rates;
- IMF COFER reserve currency shares.

## Enabled series

| Theme | Series | Meaning | Frequency |
|---|---|---|---|
| Global liquidity | `BIS/WS_GLI/Q.USD.3P.N.A.I.B.771` | USD credit to non-bank borrowers outside US | Q |
| Global liquidity | `BIS/WS_GLI/Q.EUR.3P.N.A.I.B.771` | EUR credit to non-bank borrowers outside euro area | Q |
| Global liquidity | `BIS/WS_GLI/Q.USD.4T.N.A.I.B.771` | USD credit to non-bank borrowers in EMEs | Q |
| Credit | `BIS/WS_TC/Q.US.P.A.M.770.A` | US private non-financial credit, % GDP | Q |
| Credit | `BIS/WS_TC/Q.5R.P.A.M.799.A` | Advanced economies private non-financial credit, % GDP PPP | Q |
| Credit | `BIS/WS_TC/Q.CN.P.A.M.770.A` | China private non-financial credit, % GDP | Q |
| Credit gap | `BIS/WS_CREDIT_GAP/Q.US.P.A.C` | US private credit-to-GDP gap | Q |
| Credit gap | `BIS/WS_CREDIT_GAP/Q.CN.P.A.C` | China private credit-to-GDP gap | Q |
| Debt stress | `BIS/WS_DSR/Q.US.P` | US private debt service ratio | Q |
| Debt stress | `BIS/WS_DSR/Q.CN.P` | China private debt service ratio | Q |
| Policy rate | `BIS/WS_CBPOL/M.XM` | Euro area policy rate | M |
| Policy rate | `BIS/WS_CBPOL/M.JP` | Japan policy rate | M |
| Policy rate | `BIS/WS_CBPOL/M.CN` | China policy rate | M |
| Policy rate | `BIS/WS_CBPOL/M.GB` | UK policy rate | M |
| Reserves | `IMF/COFER/Q.W00.RAXGFXARUSDRT_PT` | USD share of allocated FX reserves | Q |
| Reserves | `IMF/COFER/Q.W00.RAXGFXAREURORT_PT` | EUR share of allocated FX reserves | Q |

## Smoke command

```powershell
python run.py dbnomics-e2e `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --whitelist-tiers gold_candidate `
  --start 2020-01-01 `
  --end 2021-01-01 `
  --raw-root data_raw_dbnomics_core16_smoke `
  --bronze-root data_bronze_dbnomics_core16_smoke `
  --silver-root data_silver_dbnomics_core16_smoke `
  --publication-lag 1D `
  --feature-prefix dbnomics_core16_ `
  --overwrite
```

## Production-style command

```powershell
python run.py dbnomics-e2e `
  --whitelist config\dbnomics_whitelist_controlled.json `
  --whitelist-tiers gold_candidate `
  --start 2010-01-01 `
  --end 2026-01-01 `
  --raw-root data_raw_dbnomics_core16 `
  --bronze-root data_bronze_dbnomics_core16 `
  --silver-root data_silver_dbnomics_core16 `
  --publication-lag 1D `
  --feature-prefix dbnomics_core16_ `
  --overwrite
```
