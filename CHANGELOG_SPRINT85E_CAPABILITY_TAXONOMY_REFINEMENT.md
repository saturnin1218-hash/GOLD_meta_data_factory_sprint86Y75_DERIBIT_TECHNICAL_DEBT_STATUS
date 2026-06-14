# Sprint 85E — Capability Taxonomy Refinement

- Added refined dataset capability taxonomy fields to `config/source_capabilities.yml`.
- Reclassified Binance `aggTrades` and `bookTicker` as specialized microstructure datasets, not unreliable datasets.
- Added global audit keys:
  - `non_ml_safe`
  - `snapshot_only`
  - `non_pit_safe`
  - `historical_limited`
  - `high_operational_cost`
  - `specialized_datasets`
  - `realtime_only`
  - `microstructure_datasets`
  - `score_breakdown`
- Enhanced Markdown governance report with score breakdown and specialized/high-cost/microstructure sections.
