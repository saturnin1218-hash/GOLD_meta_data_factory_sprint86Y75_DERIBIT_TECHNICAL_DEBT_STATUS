# Sprint 86P — YFinance Market Context Pack

## Objectif

Ajout propre du pack yfinance demandé pour le Market Context Layer, avec un seul niveau de priorité côté source yfinance.

Pack par défaut unique : `^IXIC`, `^GSPC`, `^VIX`, `DX-Y.NYB`, `TLT`, `GC=F`, `CL=F`, `^RUT`, `HYG`, `LQD`, `JPY=X`, `CNH=X`.

## Changements

- Centralisation des tickers dans `YFINANCE_MARKET_CONTEXT_TICKERS` et `YFINANCE_DEFAULT_TICKERS`.
- Suppression de la distinction `Niveau 1 / Niveau 2` dans le code, les tests et la documentation yfinance.
- Remplacement des listes yfinance codées en dur dans les orchestrateurs CLI par `YFINANCE_DEFAULT_TICKERS`.
- Ajout des profils calendrier/PIT pour `^RUT`, `HYG`, `LQD`, `JPY=X`, `CNH=X`.
- Mise à jour de la gouvernance : raw data catalog et documentation des calendriers yfinance.
- Ajout de tests dédiés pour verrouiller la composition du pack par défaut, le CLI global et les profils calendrier crédit/FX.

## Commande recommandée

```powershell
python run.py yfinance-e2e `
  --tickers ^IXIC ^GSPC ^VIX DX-Y.NYB TLT GC=F CL=F ^RUT HYG LQD JPY=X CNH=X `
  --interval 1d `
  --start 2010-01-01 `
  --end 2026-01-01 `
  --raw-root data_raw `
  --bronze-root data_bronze `
  --overwrite
```

Puis merge causal dans une Silver existante :

```powershell
python run.py yfinance-silver-merge `
  --symbol BTCUSDT `
  --interval 1h `
  --start 2010-01-01 `
  --end 2026-01-01 `
  --tickers ^IXIC ^GSPC ^VIX DX-Y.NYB TLT GC=F CL=F ^RUT HYG LQD JPY=X CNH=X `
  --silver-root data_silver `
  --yfinance-root data_bronze `
  --output-root data_silver_yfinance `
  --yfinance-availability-policy market_close_plus_delay `
  --yfinance-market-delay 15m `
  --tolerance 370D `
  --overwrite
```

## Notes PIT

Les données yfinance restent `latest_snapshot_non_vintage`. Elles sont acceptables pour le contexte de marché si elles sont mergées uniquement via `effective_available_at` en backward/asof, avec diagnostics d'âge et de couverture.


## Sprint 86P3 — extension crypto/risk proxies

- Pack yfinance unique porté à 22 symboles.
- Ajout: `BTC-USD`, `ETH-USD`, `MSTR`, `COIN`, `BITO`, `ARKK`, `KWEB`, `EEM`, `XLF`, `XLE`.
- `--tickers` devient optionnel pour `yfinance-e2e`; sans argument, le pack gouverné complet est utilisé.
- `CNH=X` reste le ticker gouverné; si Yahoo renvoie un téléchargement vide, `CNY=X` est tenté comme fallback explicite et tracé dans le manifest.
- Les téléchargements vides sont marqués `empty_download` au lieu d'être considérés comme des téléchargements complets.
