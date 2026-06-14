# Sprint 75B.2 HOTFIX1 — OKX OI Hourly Symbol IDs

## Fix

The command `okx-oi-hourly-silver-e2e` failed with:

```text
NameError: name '_okx_symbol_to_ids' is not defined
```

The sprint had shipped `_infer_okx_ids(...)` but the Silver E2E command called `_okx_symbol_to_ids(...)`.

## Resolution

Added a local CLI helper:

```python
def _okx_symbol_to_ids(symbol, inst_id, ccy, index_inst_id):
    return symbol_label, inst_id, ccy, index_inst_id
```

It wraps `_infer_okx_ids(...)` and returns the four values required by the command.

## Validation

- `python -m compileall src` OK
- `python run.py okx-oi-hourly-silver-e2e --help` OK
- `python run.py okx-silver-merge --help` OK and confirms `--okx-root` alias is available

## Main test command

```powershell
python run.py okx-oi-hourly-silver-e2e `
  --symbol BTCUSDT `
  --start 2024-05-01 `
  --end 2024-06-01 `
  --period 1H `
  --mode range `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --base-silver-root data_silver `
  --output-root data_silver_okx `
  --overwrite
```
