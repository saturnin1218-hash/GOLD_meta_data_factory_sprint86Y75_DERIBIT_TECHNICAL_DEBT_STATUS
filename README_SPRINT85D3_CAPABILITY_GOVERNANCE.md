# Sprint 85D.3 — Capability Governance

Ce sprint ajoute une gouvernance locale des capacités de collecte avant le feature engineering.

Commande principale :

```powershell
python run.py source-capability-audit --source okx
```

Commandes utiles :

```powershell
python run.py source-capability-audit --source bybit
python run.py source-capability-audit --source binance
python run.py source-capability-audit --source okx --dataset open_interest_history
python run.py source-capability-audit --output-path manifests/source_capabilities_full.json
```

Champs principaux :

- `historical_depth`
- `snapshot_only`
- `pit_safe`
- `recommended_for_ml`
- `recommended_for_realtime`
- `recommended_for_regimes`

Interprétation :

- `recommended_for_ml: false` => exclusion du Gold/backtest ML par défaut.
- `snapshot_only: true` => usage live/realtime seulement, sauf archive externe.
- `pit_safe: partial/false` => warning obligatoire avant feature registry.
