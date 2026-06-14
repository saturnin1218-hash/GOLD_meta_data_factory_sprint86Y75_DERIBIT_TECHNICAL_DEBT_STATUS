# Sprint 86S — Macro Liquidity Context FRED/ALFRED

Objectif: intégrer officiellement le noyau macro/liquidité BTC dans les profils par défaut.

## Profil BTC core

- ALFRED en mode AUTO: `FEDFUNDS`, `M2SL` car séries révisables / sensibles aux vintages.
- FRED en mode AUTO: `DGS2`, `DGS10`, `WALCL`, `RRPONTSYD`, `STLFSI4`, `BAMLH0A0HYM2`.

## Séries ajoutées

- `WALCL`: total assets Fed, proxy QE/QT.
- `RRPONTSYD`: reverse repo, proxy liquidité immobilisée.
- `STLFSI4`: stress financier St Louis Fed.
- `BAMLH0A0HYM2`: spread high yield, proxy appétit/aversion au risque crédit.

## Commande de validation rapide

```powershell
python run.py binance-macro-e2e `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2024-01-01 `
  --end 2024-01-15 `
  --datasets klines fundingRate metrics `
  --macro-source AUTO `
  --macro-series FEDFUNDS DGS2 DGS10 M2SL WALCL RRPONTSYD STLFSI4 BAMLH0A0HYM2 `
  --macro-publication-lag 1D `
  --strict-feature-availability `
  --raw-root data_raw_macro_86S `
  --bronze-root data_bronze_86S `
  --silver-root data_silver_86S `
  --overwrite
```

Critères d'acceptation:

- `FEDFUNDS` et `M2SL` routés vers `macroALFRED` en mode `AUTO`.
- `DGS2`, `DGS10`, `WALCL`, `RRPONTSYD`, `STLFSI4`, `BAMLH0A0HYM2` routés vers `macroFRED`.
- `negative_age_count = 0` dans les diagnostics de merge macro.
- Colonnes attendues en Silver: `macro_walcl_value`, `macro_rrpontsyd_value`, `macro_stlfsi4_value`, `macro_bamlh0a0hym2_value`.
