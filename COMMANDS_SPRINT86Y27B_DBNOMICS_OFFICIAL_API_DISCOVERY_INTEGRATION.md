# Sprint 86Y.2.7B — DBnomics Official API Discovery Integration

Objectif : reprendre la logique fiable du sprint 86A.1b et l'intégrer au pipeline courant.

## 1. Test unitaire

```powershell
python -m pytest tests\test_sprint86y27b_dbnomics_official_api_discovery.py -q
```

## 2. Discovery prudente BIS/OECD/IMF/WB/China

```powershell
python run.py dbnomics-discover `
  --providers BIS OECD IMF WB CNBS `
  --themes liquidity credit rates stress growth fx reserves `
  --dataset-keywords "credit,money,M2,M3,broad money,cross-border,liquidity,reserves,industrial production,leading indicator" `
  --series-queries "credit,M2,M3,broad money,reserves,exchange rate,industrial production,leading indicator" `
  --max-datasets-per-provider 10 `
  --max-series-per-dataset 15 `
  --output-root dbnomics_discovery_official `
  --exclude-providers FRED ALFRED YFINANCE
```

## 3. Lire les candidates

```powershell
Get-ChildItem dbnomics_discovery_official -Recurse
```

```powershell
Import-Csv dbnomics_discovery_official\reports\dbnomics_official_api_series_candidates.csv |
  Sort-Object semantic_score -Descending |
  Select-Object -First 30 series_spec,provider,dataset,series_name,semantic_score,tier |
  Format-Table -AutoSize
```

## 4. Fetch de validation sur quelques candidates

Ne pas copier directement la candidate whitelist en production. Prendre quelques `series_spec` du CSV puis tester :

```powershell
python run.py dbnomics-fetch `
  --series <PROVIDER/DATASET/SERIES> `
  --start 2020-01-01 `
  --end 2024-01-01 `
  --raw-root data_raw_dbnomics `
  --overwrite
```

## 5. Règle production

Une série ne rentre dans `config\dbnomics_whitelist_controlled.json` que si :

- elle vient du CSV de candidates officiel ;
- `dbnomics-fetch` retourne `row_count > 0` ;
- elle n'est pas FRED/ALFRED/YFinance ;
- elle apporte une donnée macro internationale non déjà couverte.
