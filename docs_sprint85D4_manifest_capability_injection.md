# Sprint 85D.4 — Manifest Capability Injection

Ce sprint injecte la gouvernance `config/source_capabilities.yml` dans les manifests Bronze/Silver.

## Ce qui est injecté

Chaque manifest concerné contient maintenant un bloc :

```json
"capability": {
  "source": "okx",
  "registry_path": "config/source_capabilities.yml",
  "dataset_count": 4,
  "warning_count": 2,
  "warnings": [...],
  "by_dataset": {
    "open_interest_history": {
      "historical_depth": "none",
      "snapshot_only": true,
      "pit_safe": false,
      "recommended_for_ml": false
    }
  }
}
```

## Modules patchés

- `sources/okx/adapter.py` : Bronze OKX manifests
- `normalization/okx_silver.py` : Silver OKX manifests
- `sources/bybit/adapter.py` : Bronze Bybit manifests
- `normalization/bybit_silver.py` : Silver Bybit manifests
- `governance/source_capabilities.py` : helper `build_capability_manifest_block`

## Vérification rapide

```powershell
python run.py source-capability-audit --source okx
```

Après un run OKX/Bybit, vérifier :

```powershell
python -c "import json; p=r'data_silver_okx85d2\BTCUSDT\1h\2024\01\silver_merged_BTCUSDT_1h_2024-01_okx.manifest.json'; d=json.load(open(p,'r',encoding='utf-8')); print(d.get('capability'))"
```
