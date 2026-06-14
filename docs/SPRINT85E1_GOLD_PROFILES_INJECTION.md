# Sprint 85E.1 — Gold Profiles Injection

Ajoute la section `gold_profiles` dans `config/source_capabilities.yml` afin de séparer les usages Gold :

- `core` : ML/backtest institutionnel principal.
- `microstructure` : order-flow/HFT, datasets coûteux mais qualitatifs.
- `realtime` : signaux live non backtest-safe.
- `research` : exploration non encore qualifiée.

La gouvernance globale ignore désormais `gold_profiles` comme pseudo-source lors des audits.
