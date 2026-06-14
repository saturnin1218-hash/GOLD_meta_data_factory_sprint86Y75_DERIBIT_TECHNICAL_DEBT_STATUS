# Sprint 86Y.25 — DBnomics Semantic Ontology Source

Inspiré de `dbnomics_sprint86A2_semantic_ontology_engine`.

Ajouts :
- commande `dbnomics-discover` ;
- découverte par providers/thèmes ;
- scoring sémantique conservateur ;
- génération `dbnomics_semantic_series_candidates.csv` ;
- génération `dbnomics_semantic_whitelist.json` ;
- `dbnomics-fetch` et `dbnomics-e2e` acceptent désormais `--whitelist` ;
- `global-cross-exchange-e2e` accepte `--dbnomics-whitelist` ;
- DBnomics reste une vraie source `fetch → raw → bronze → silver → merge`.

Note : `BTC_CLEAN_REGIME_SCORE` reste un facteur interne non téléchargeable depuis DBnomics. Ce sprint remplace cette ambiguïté par une découverte de vraies séries DBnomics au format `PROVIDER/DATASET/SERIES`.
