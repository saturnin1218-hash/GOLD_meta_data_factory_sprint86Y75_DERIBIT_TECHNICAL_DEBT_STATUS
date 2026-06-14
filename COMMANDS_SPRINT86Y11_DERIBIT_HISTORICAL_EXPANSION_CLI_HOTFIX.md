# Commandes Sprint 86Y.1.1 — CLI Hotfix

## 1) Test pytest

```powershell
python -m pytest tests\test_sprint86y1_deribit_historical_expansion.py tests\test_sprint86y11_deribit_historical_expansion_cli_hotfix.py -q
```

## 2) Dry-run janvier 2023 avec `--output-root`

```powershell
python run.py deribit-options-historical-expansion `
  --currency BTC `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2023-01-01 `
  --end 2023-02-01 `
  --output-root data_raw_deribit_options_history `
  --dry-run
```

## 3) Run réel janvier 2023

```powershell
python run.py deribit-options-historical-expansion `
  --currency BTC `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2023-01-01 `
  --end 2023-02-01 `
  --window monthly `
  --output-root data_raw_deribit_options_history `
  --bronze-root data_bronze_deribit_options_history `
  --silver-root data_silver_deribit_options_history `
  --manifest-root manifests\deribit_options_historical_expansion `
  --coverage-report reports\deribit_coverage_2023_01.json
```

## 4) Contrôle fichiers

```powershell
Get-ChildItem data_silver_deribit_options_history -Recurse | Measure-Object
Get-Content reports\deribit_coverage_2023_01.json | Select-Object -First 30
```
