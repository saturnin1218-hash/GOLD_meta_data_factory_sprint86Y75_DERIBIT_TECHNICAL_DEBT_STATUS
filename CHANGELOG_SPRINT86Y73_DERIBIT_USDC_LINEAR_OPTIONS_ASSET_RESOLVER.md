# Sprint 86Y.7.3 — Deribit USDC Linear Options Asset Resolver

## Contexte

L'audit live a montré que `currency=SOL&kind=option` retourne zéro trade sur `history.deribit.com`, alors que `currency=USDC&kind=option` retourne des instruments `SOL_USDC-*`, `XRP_USDC-*`, `BNB_USDC-*`, `PAXG_USDC-*`.

La documentation/API ne rend pas explicite ce routage logique. Le pipeline cherchait donc certains actifs linéaires au mauvais endroit.

## Patch

Ajout d'un résolveur :

```python
logical_currency -> api_currency + instrument_prefix
```

Routes intégrées :

| Logical asset | API currency | Instrument prefix |
|---|---|---|
| BTC | BTC | BTC- |
| ETH | ETH | ETH- |
| SOL | USDC | SOL_USDC- |
| XRP | USDC | XRP_USDC- |
| BNB | USDC | BNB_USDC- |
| PAXG | USDC | PAXG_USDC- |
| AVAX | USDC | AVAX_USDC- |
| TRX | USDC | TRX_USDC- |

## Comportement

- Les chemins restent organisés par actif logique : `data_raw_deribit_options_history/SOL/...`.
- L'appel API utilise `currency=USDC` pour les actifs USDC-settled.
- Les trades sont filtrés par `instrument_name.startswith("SOL_USDC-")` etc.
- Les manifests exposent `asset_routing`.
- Les anciens fichiers no-data 5 colonnes pré-86Y.7.3 ne sont pas réutilisés comme Silver valide.

## Fichiers modifiés

- `src/meta_data_factory/sources/deribit/options_history.py`
- `src/meta_data_factory/sources/deribit/__init__.py`
- `src/meta_data_factory/cli.py`
- `tests/test_sprint86y73_deribit_usdc_linear_options_asset_resolver.py`

## Tests

```powershell
python -m py_compile src/meta_data_factory/sources/deribit/options_history.py src/meta_data_factory/sources/deribit/__init__.py src/meta_data_factory/cli.py
pytest -q tests/test_sprint86y73_deribit_usdc_linear_options_asset_resolver.py
```

Résultat local sandbox : `3 passed`.
