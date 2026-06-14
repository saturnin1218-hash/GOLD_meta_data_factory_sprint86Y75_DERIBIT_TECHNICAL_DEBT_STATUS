# Sprint 85E — Capability Taxonomy Refinement

This sprint refines `config/source_capabilities.yml` with institutional taxonomy fields:

- `data_quality`: `excellent | good | partial | unknown`
- `historical_integrity`: `full | good | limited | snapshot_only | none | unknown`
- `pit_integrity`: `true | partial | false`
- `operational_cost`: `low | medium | high | very_high | extreme`
- `ml_scope`: `core | derivatives | macro | macro_onchain | options | microstructure | market_context | realtime_only | research`
- `gold_policy`: `core_default | optional | specialized | research | excluded`

Important semantic change:

- Binance `aggTrades` and `bookTicker` are no longer treated as poor datasets.
- They are now high-quality specialized microstructure datasets with high operational cost.

Run:

```powershell
python run.py governance-global-audit `
  --output-json reports\governance_global_audit.json `
  --output-md reports\governance_global_audit.md
```

Useful checks:

```powershell
python -c "import json,pprint; d=json.load(open(r'reports\governance_global_audit.json','r',encoding='utf-8')); pprint.pprint(d['score_breakdown'])"
python -c "import json,pprint; d=json.load(open(r'reports\governance_global_audit.json','r',encoding='utf-8')); pprint.pprint(d['microstructure_datasets'])"
python -c "import json,pprint; d=json.load(open(r'reports\governance_global_audit.json','r',encoding='utf-8')); pprint.pprint(d['high_operational_cost'])"
```
