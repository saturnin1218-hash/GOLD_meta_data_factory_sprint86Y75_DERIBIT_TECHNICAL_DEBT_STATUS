# Sprint 86Y.2.7B — DBnomics Official API Discovery Integration

## Added
- Intégration de la logique officielle 86A.1b dans `dbnomics-discover`.
- Usage des endpoints officiels DBnomics v22 :
  - `/datasets/{provider}`
  - `/datasets/{provider}/{dataset}`
  - `/series/{provider}/{dataset}`
  - `/series/{provider}/{dataset}/{series}?observations=true`
- Exclusion par défaut de FRED/ALFRED/YFinance.
- Rapport candidates : `dbnomics_official_api_series_candidates.csv`.
- Candidate whitelist exploratoire non-production.

## Governance
- Aucun identifiant inventé dans la whitelist de production.
- La whitelist contrôlée reste vide tant que les candidates n'ont pas été fetchées et validées.
