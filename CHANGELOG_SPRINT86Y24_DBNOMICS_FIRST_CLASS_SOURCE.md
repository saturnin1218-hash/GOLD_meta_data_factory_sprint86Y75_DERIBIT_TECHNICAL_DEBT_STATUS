# Sprint 86Y.2.4 — DBnomics First-Class Source

## Changement principal

DBnomics devient une source native du pipeline :

```text
fetch -> raw -> bronze -> silver -> global merge
```

## Ajouts CLI

- `dbnomics-fetch`
- `dbnomics-raw-to-bronze`
- `dbnomics-e2e`

## Ajouts global-cross-exchange-e2e

- `--dbnomics-series`
- `--dbnomics-raw-root`
- `--dbnomics-bronze-root`
- `--dbnomics-silver-root`
- `--dbnomics-base-url`
- `--dbnomics-publication-lag`
- `--dbnomics-sleep-sec`

## Gouvernance

- Pas de faux facteur généré.
- Les séries doivent venir de DBnomics.
- Silver DBnomics produit un `dbnomics_available_at`.
- Merge final en backward-asof via le module existant.
- Garde-fou anti `_x/_y` conservé.

## Limite connue

Les séries DBnomics doivent être fournies explicitement au format `PROVIDER/DATASET/SERIES`.
