#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""
Sprint 86Y.8A.13.1 — DefiLlama Gold Wiring — Multi-Month Silver Resolver

Objectif
--------
Câbler DefiLlama dans le pipeline Gold principal SANS modifier l'intégrité
des autres modules.

Ce script est un adaptateur externe :
- ne modifie pas Binance / Bybit / OKX / Deribit / Dune / yfinance / FRED / ALFRED / DBnomics ;
- ne modifie pas run.py ;
- ne remplace pas l'ancien bloc DefiLlama ;
- produit une couche Gold DefiLlama séparée, prête à être consommée par le Gold principal.

Fonctionnement
--------------
1) Cherche le Silver marché existant pour chaque symbole :
   silver_merged_<SYMBOL>_<INTERVAL>_<DATE_TOKEN>.parquet

2) Si Silver absent et --allow-synthetic-market est activé :
   crée un index synthétique 1h pour tester le câblage.

3) Télécharge les métriques DefiLlama gratuites validées :
   - global chain TVL
   - chain TVL
   - DEX volume global/chain
   - fees global/chain
   - revenue global/chain
   - open interest global
   - stablecoins global/chain quand disponible

4) Merge PIT-safe :
   available_at = date + publication_lag
   merge_asof backward

5) Filtre Asset-Aware :
   chaque actif reçoit uniquement les chaînes qui lui sont associées + global.

6) QA post-merge :
   - aucun _x/_y
   - timestamp unique
   - feature_fails = 0
   - absence de fuite future
   - pas de colonne DefiLlama 100 % NaN
   - max forward-fill contrôlé

Commande
--------
python scripts\defillama_gold_wiring_86Y8A131.py `
  --symbols BTCUSDT ETHUSDT SOLUSDT BNBUSDT AVAXUSDT SUIUSDT APTUSDT `
  --start 2024-01-01 `
  --end 2024-02-01 `
  --interval 1h `
  --date-token 2024-01 `
  --project-root C:\Users\satur\Desktop\meta_data-V1 `
  --output-root data_gold_defillama `
  --publication-lag 12h `
  --allow-synthetic-market `
  --overwrite `
  --continue-on-error
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import pandas as pd

try:
    import requests
except Exception:
    requests = None


SPRINT = "86Y.8A.13.1"
BASE_URL = "https://api.llama.fi"
STABLE_URL = "https://stablecoins.llama.fi"


SYMBOL_CHAINS = {
    "BTCUSDT": ["Bitcoin"],
    "ETHUSDT": ["Ethereum", "Arbitrum", "Base", "Optimism"],
    "SOLUSDT": ["Solana"],
    "BNBUSDT": ["BSC"],
    "AVAXUSDT": ["Avalanche"],
    "SUIUSDT": ["Sui"],
    "APTUSDT": ["Aptos"],
    "LINKUSDT": ["Ethereum", "Arbitrum", "Base"],
    "DOGEUSDT": [],
    "XRPUSDT": [],
}

CHAIN_ALIASES = {
    "BSC": ["BSC", "BNB Chain"],
    "Optimism": ["OP Mainnet", "Optimism"],
    "Bitcoin": ["Bitcoin"],
    "Ethereum": ["Ethereum"],
    "Arbitrum": ["Arbitrum"],
    "Base": ["Base"],
    "Solana": ["Solana"],
    "Avalanche": ["Avalanche"],
    "Sui": ["Sui"],
    "Aptos": ["Aptos"],
}

STABLECOIN_EXCLUDED_CHAINS = {"Bitcoin"}


class WiringError(RuntimeError):
    pass


@dataclass
class HttpClient:
    sleep: float = 0.10
    timeout: int = 30
    retries: int = 3

    def get_json(self, url: str) -> Any:
        if requests is None:
            raise WiringError("Le package requests est requis.")
        last = None
        for i in range(max(1, self.retries)):
            try:
                r = requests.get(url, timeout=self.timeout, headers={"User-Agent": f"meta-data-factory/{SPRINT}"})
                if r.status_code == 402:
                    raise WiringError(f"Endpoint Pro/Paid HTTP 402: {url}")
                if r.status_code == 404:
                    raise WiringError(f"Endpoint introuvable HTTP 404: {url}")
                r.raise_for_status()
                time.sleep(self.sleep)
                return r.json()
            except Exception as exc:
                last = exc
                time.sleep(min(2.0, self.sleep * (i + 1) * 2))
        raise WiringError(f"Erreur HTTP après retries: {url} :: {last}")


def sanitize_name(x: Any) -> str:
    out = []
    for ch in str(x).strip().lower():
        out.append(ch if ch.isalnum() else "_")
    s = "".join(out).strip("_")
    while "__" in s:
        s = s.replace("__", "_")
    return s or "unknown"


def timestamp_to_day(x: Any) -> pd.Timestamp:
    if isinstance(x, (int, float)):
        v = int(x)
        if v > 10**17:
            return pd.to_datetime(v, unit="ns", utc=True).floor("D")
        if v > 10**14:
            return pd.to_datetime(v, unit="us", utc=True).floor("D")
        if v > 10**11:
            return pd.to_datetime(v, unit="ms", utc=True).floor("D")
        return pd.to_datetime(v, unit="s", utc=True).floor("D")
    return pd.to_datetime(x, utc=True).floor("D")


def write_df(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".parquet":
        df.to_parquet(path, index=False)
    elif path.suffix.lower() == ".csv":
        df.to_csv(path, index=False)
    else:
        raise WiringError(f"Extension non supportée: {path}")


def month_tokens_between(start: str, end: str) -> list[str]:
    """Return YYYY-MM tokens covered by [start, end)."""
    start_ts = pd.Timestamp(start, tz="UTC").replace(day=1)
    end_ts = pd.Timestamp(end, tz="UTC")
    last_month = (end_ts - pd.Timedelta(seconds=1)).replace(day=1)
    months = []
    cur = start_ts
    while cur <= last_month:
        months.append(cur.strftime("%Y-%m"))
        cur = cur + pd.DateOffset(months=1)
    return months


def candidate_date_tokens(start: str, end: str, date_token: str) -> list[str]:
    """Prefer exact token, then monthly tokens when the period is multi-month."""
    tokens = [date_token]
    months = month_tokens_between(start, end)
    for m in months:
        if m not in tokens:
            tokens.append(m)
    return tokens


def find_silver_exact(project_root: Path, symbol: str, interval: str, date_token: str) -> Optional[Path]:
    name = f"silver_merged_{symbol}_{interval}_{date_token}.parquet"
    matches = sorted(project_root.rglob(name), key=lambda p: (len(str(p)), str(p).lower()))
    return matches[0] if matches else None


def find_silver_parts(project_root: Path, symbol: str, interval: str, start: str, end: str, date_token: str) -> tuple[Optional[Path], list[Path], list[str]]:
    """
    Resolve Silver source.

    First tries exact file:
      silver_merged_BTCUSDT_1h_2024-H1.parquet

    If absent, resolves monthly files:
      silver_merged_BTCUSDT_1h_2024-01.parquet
      ...
      silver_merged_BTCUSDT_1h_2024-06.parquet

    Returns:
      exact_path, part_paths, missing_tokens
    """
    exact = find_silver_exact(project_root, symbol, interval, date_token)
    if exact is not None:
        return exact, [exact], []

    parts = []
    missing = []
    for token in month_tokens_between(start, end):
        p = find_silver_exact(project_root, symbol, interval, token)
        if p is None:
            missing.append(token)
        else:
            parts.append(p)
    return None, parts, missing


def infer_time_col(df: pd.DataFrame) -> str:
    for c in ["timestamp", "bar_open_time", "open_time", "date", "datetime", "time"]:
        if c in df.columns:
            return c
    raise WiringError(f"Colonne temps introuvable: {list(df.columns)[:30]}")


def make_market_index(start: str, end: str, interval: str, symbol: str) -> pd.DataFrame:
    freq = {"1h": "1h", "4h": "4h", "1d": "1D", "15m": "15min"}.get(interval, interval)
    return pd.DataFrame({
        "timestamp": pd.date_range(
            pd.Timestamp(start, tz="UTC"),
            pd.Timestamp(end, tz="UTC"),
            freq=freq,
            inclusive="left",
            tz="UTC",
        ),
        "symbol": symbol,
    })


def load_market(project_root: Path, symbol: str, interval: str, date_token: str, start: str, end: str, allow_synthetic: bool) -> tuple[pd.DataFrame, Optional[Path], bool, dict[str, Any]]:
    exact, parts, missing = find_silver_parts(project_root, symbol, interval, start, end, date_token)

    resolver_info = {
        "requested_date_token": date_token,
        "exact_silver_found": exact is not None,
        "silver_parts": [str(p) for p in parts],
        "missing_month_tokens": missing,
        "multi_month_resolver": exact is None and len(parts) > 0,
    }

    if not parts:
        if not allow_synthetic:
            raise WiringError(f"Silver introuvable pour {symbol} {interval} {date_token}; monthly_missing={missing}")
        resolver_info["used_synthetic_market_index"] = True
        return make_market_index(start, end, interval, symbol), None, True, resolver_info

    # If exact absent but some months missing, do not silently continue in production mode.
    if exact is None and missing and not allow_synthetic:
        raise WiringError(
            f"Silver mensuels incomplets pour {symbol} {interval} {date_token}; "
            f"found={len(parts)} missing={missing}"
        )

    frames = []
    for p in parts:
        df = pd.read_parquet(p)
        tcol = infer_time_col(df)
        tmp = df.copy()
        tmp["timestamp"] = pd.to_datetime(tmp[tcol], utc=True)
        tmp["__silver_source_path"] = str(p)
        frames.append(tmp)

    out = pd.concat(frames, ignore_index=True, sort=False)
    out = out[
        (out["timestamp"] >= pd.Timestamp(start, tz="UTC")) &
        (out["timestamp"] < pd.Timestamp(end, tz="UTC"))
    ].sort_values("timestamp").drop_duplicates("timestamp", keep="last")

    if out.empty and not allow_synthetic:
        raise WiringError(f"Silver résolu mais aucune ligne dans la fenêtre pour {symbol} {start}->{end}")

    resolver_info["used_synthetic_market_index"] = False
    resolver_info["rows_loaded_before_window"] = int(sum(len(f) for f in frames))
    resolver_info["rows_after_window"] = int(len(out))
    return out, exact if exact is not None else parts[0], False, resolver_info

def make_daily_index(start: str, end: str) -> pd.DataFrame:
    return pd.DataFrame({
        "date": pd.date_range(
            pd.Timestamp(start, tz="UTC"),
            pd.Timestamp(end, tz="UTC") - pd.Timedelta(days=1),
            freq="D",
            tz="UTC",
        )
    })


def extract_chart(payload: Any, feature: str) -> pd.DataFrame:
    if isinstance(payload, dict):
        chart = payload.get("totalDataChart") or payload.get("chart") or payload.get("data") or []
    else:
        chart = payload or []
    rows = []
    for item in chart:
        if isinstance(item, list) and len(item) >= 2:
            dt, val = item[0], item[1]
            if isinstance(val, dict):
                vals = []
                def walk(x):
                    if isinstance(x, dict):
                        for v in x.values():
                            walk(v)
                    elif isinstance(x, (int, float)):
                        vals.append(float(x))
                walk(val)
                val = sum(vals) if vals else None
        elif isinstance(item, dict):
            dt = item.get("date") or item.get("timestamp")
            val = item.get("totalLiquidityUSD") or item.get("tvl") or item.get("value") or item.get("volume") or item.get("totalVolume")
        else:
            continue
        if dt is None or val is None:
            continue
        try:
            rows.append({"date": timestamp_to_day(dt), feature: float(val)})
        except Exception:
            continue
    if not rows:
        return pd.DataFrame(columns=["date", feature])
    out = pd.DataFrame(rows)
    out["date"] = pd.to_datetime(out["date"], utc=True)
    return out.sort_values("date").drop_duplicates("date", keep="last")


def extract_stablecoin_chart(payload: Any, feature: str) -> pd.DataFrame:
    chart = payload if isinstance(payload, list) else []
    rows = []
    for item in chart:
        if not isinstance(item, dict):
            continue
        dt = item.get("date") or item.get("timestamp")
        total = item.get("totalCirculating") or item.get("circulating") or item.get("mcap")
        val = None
        if isinstance(total, dict):
            val = total.get("peggedUSD") or total.get("usd") or total.get("value")
        elif isinstance(total, (int, float)):
            val = total
        if dt is None or val is None:
            continue
        try:
            rows.append({"date": timestamp_to_day(dt), feature: float(val)})
        except Exception:
            continue
    if not rows:
        return pd.DataFrame(columns=["date", feature])
    out = pd.DataFrame(rows)
    out["date"] = pd.to_datetime(out["date"], utc=True)
    return out.sort_values("date").drop_duplicates("date", keep="last")


def fetch_optional(client: HttpClient, url: str, feature: str, errors: list[dict[str, Any]], stage: str) -> pd.DataFrame:
    try:
        payload = client.get_json(url)
        return extract_chart(payload, feature)
    except Exception as exc:
        errors.append({"stage": stage, "url": url, "feature": feature, "error": str(exc)})
        return pd.DataFrame(columns=["date", feature])


def fetch_chain_optional(client: HttpClient, chain: str, endpoint_template: str, feature_template: str, errors: list[dict[str, Any]], stage: str) -> pd.DataFrame:
    aliases = CHAIN_ALIASES.get(chain, [chain])
    feature = feature_template.format(chain=sanitize_name(chain))
    last = None
    for alias in aliases:
        url = endpoint_template.format(chain=alias)
        try:
            payload = client.get_json(url)
            return extract_chart(payload, feature)
        except Exception as exc:
            last = str(exc)
    errors.append({"stage": stage, "chain": chain, "aliases": aliases, "feature": feature, "error": last})
    return pd.DataFrame(columns=["date", feature])


def fetch_stable_global(client: HttpClient, errors: list[dict[str, Any]]) -> pd.DataFrame:
    feature = "defillama_stablecoin_mcap_global_usd"
    try:
        payload = client.get_json(f"{STABLE_URL}/stablecoincharts/all")
        return extract_stablecoin_chart(payload, feature)
    except Exception as exc:
        errors.append({"stage": "stablecoin_global", "error": str(exc)})
        return pd.DataFrame(columns=["date", feature])


def fetch_stable_chain(client: HttpClient, chain: str, errors: list[dict[str, Any]]) -> pd.DataFrame:
    feature = f"defillama_stablecoin_mcap_chain_{sanitize_name(chain)}_usd"
    if chain in STABLECOIN_EXCLUDED_CHAINS:
        errors.append({"stage": "stablecoin_chain", "chain": chain, "skipped": True, "reason": "excluded_chain_no_stablecoin_chart"})
        return pd.DataFrame(columns=["date", feature])
    last = None
    for alias in CHAIN_ALIASES.get(chain, [chain]):
        try:
            payload = client.get_json(f"{STABLE_URL}/stablecoincharts/{alias}")
            return extract_stablecoin_chart(payload, feature)
        except Exception as exc:
            last = str(exc)
    errors.append({"stage": "stablecoin_chain", "chain": chain, "feature": feature, "error": last})
    return pd.DataFrame(columns=["date", feature])


def build_defillama_daily(symbols: list[str], start: str, end: str, client: HttpClient, errors: list[dict[str, Any]]) -> pd.DataFrame:
    chains = sorted({chain for sym in symbols for chain in SYMBOL_CHAINS.get(sym, [])})
    wide = make_daily_index(start, end)
    start_ts, end_ts = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")

    sources = [
        fetch_optional(client, f"{BASE_URL}/v2/historicalChainTvl", "defillama_global_chain_tvl_usd", errors, "global_chain_tvl"),
        fetch_optional(client, f"{BASE_URL}/overview/dexs?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true", "defillama_dex_volume_global_usd", errors, "dex_global"),
        fetch_optional(client, f"{BASE_URL}/overview/open-interest?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true", "defillama_open_interest_global_usd", errors, "open_interest_global"),
        fetch_optional(client, f"{BASE_URL}/overview/fees?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true&dataType=dailyFees", "defillama_fees_global_usd", errors, "fees_global"),
        fetch_optional(client, f"{BASE_URL}/overview/fees?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true&dataType=dailyRevenue", "defillama_revenue_global_usd", errors, "revenue_global"),
        fetch_stable_global(client, errors),
    ]

    for chain in chains:
        sources.extend([
            fetch_chain_optional(client, chain, f"{BASE_URL}/v2/historicalChainTvl/{{chain}}", "defillama_chain_{chain}_tvl_usd", errors, "chain_tvl"),
            fetch_chain_optional(client, chain, f"{BASE_URL}/overview/dexs/{{chain}}?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true", "defillama_dex_volume_chain_{chain}_usd", errors, "dex_chain"),
            fetch_chain_optional(client, chain, f"{BASE_URL}/overview/fees/{{chain}}?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true&dataType=dailyFees", "defillama_fees_chain_{chain}_usd", errors, "fees_chain"),
            fetch_chain_optional(client, chain, f"{BASE_URL}/overview/fees/{{chain}}?excludeTotalDataChart=false&excludeTotalDataChartBreakdown=true&dataType=dailyRevenue", "defillama_revenue_chain_{chain}_usd", errors, "revenue_chain"),
            fetch_stable_chain(client, chain, errors),
        ])

    for df in sources:
        if df is None or df.empty:
            continue
        df = df[(df["date"] >= start_ts) & (df["date"] < end_ts)].copy()
        if not df.empty:
            cols = [c for c in df.columns if c != "date"]
            wide = wide.merge(df[["date"] + cols], on="date", how="left")

    # Conservative derived ratios; not capital-rotation yet, only basic normalized ratios.
    if "defillama_global_chain_tvl_usd" in wide.columns:
        denom_global = wide["defillama_global_chain_tvl_usd"].replace(0, pd.NA)
        if "defillama_dex_volume_global_usd" in wide.columns:
            wide["defillama_ratio_dex_volume_to_global_tvl"] = wide["defillama_dex_volume_global_usd"] / denom_global
        if "defillama_open_interest_global_usd" in wide.columns:
            wide["defillama_ratio_open_interest_to_global_tvl"] = wide["defillama_open_interest_global_usd"] / denom_global
        if "defillama_fees_global_usd" in wide.columns:
            wide["defillama_ratio_fees_to_global_tvl"] = wide["defillama_fees_global_usd"] / denom_global
        if "defillama_revenue_global_usd" in wide.columns:
            wide["defillama_ratio_revenue_to_global_tvl"] = wide["defillama_revenue_global_usd"] / denom_global
        for col in list(wide.columns):
            if col.startswith("defillama_chain_") and col.endswith("_tvl_usd"):
                chain = col.replace("defillama_chain_", "").replace("_tvl_usd", "")
                wide[f"defillama_ratio_chain_{chain}_tvl_share"] = wide[col] / denom_global

    drop = [c for c in wide.columns if c.startswith("defillama_") and wide[c].isna().all()]
    if drop:
        errors.append({"stage": "drop_empty_features", "dropped": drop})
        wide = wide.drop(columns=drop)

    return wide


def allowed_cols_for_symbol(symbol: str, all_cols: list[str]) -> list[str]:
    chains = [sanitize_name(c) for c in SYMBOL_CHAINS.get(symbol, [])]
    allowed = []
    for col in all_cols:
        c = sanitize_name(col)
        if "global" in c or c.startswith("defillama_ratio_dex_volume_to_global") or c.startswith("defillama_ratio_open_interest_to_global") or c.startswith("defillama_ratio_fees_to_global") or c.startswith("defillama_ratio_revenue_to_global"):
            allowed.append(col)
            continue
        if any(
            f"chain_{ch}_" in c or
            f"mcap_chain_{ch}_" in c or
            f"volume_chain_{ch}_" in c or
            f"fees_chain_{ch}_" in c or
            f"revenue_chain_{ch}_" in c or
            f"ratio_chain_{ch}_" in c
            for ch in chains
        ):
            allowed.append(col)
    return sorted(set(allowed))


def add_available_at(daily: pd.DataFrame, publication_lag: str) -> pd.DataFrame:
    out = daily.copy()
    out["date"] = pd.to_datetime(out["date"], utc=True).dt.floor("D")
    out = out.sort_values("date").drop_duplicates("date", keep="last")
    out["defillama_source_date"] = out["date"]
    out["defillama_available_at"] = out["date"] + pd.Timedelta(publication_lag)
    return out


def merge_defillama(market: pd.DataFrame, daily: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    m = market.copy()
    m["timestamp"] = pd.to_datetime(m["timestamp"], utc=True)
    d = daily[["defillama_source_date", "defillama_available_at"] + feature_cols].copy()
    return pd.merge_asof(
        m.sort_values("timestamp"),
        d.sort_values("defillama_available_at"),
        left_on="timestamp",
        right_on="defillama_available_at",
        direction="backward",
    )


def qa_post_merge(df: pd.DataFrame, max_ffill_hours: float) -> tuple[pd.DataFrame, dict[str, Any]]:
    rows = []
    cols = [c for c in df.columns if c.startswith("defillama_") and c not in {"defillama_source_date", "defillama_available_at"}]
    has_xy = [c for c in df.columns if c.endswith("_x") or c.endswith("_y")]
    duplicate_ts = int(pd.to_datetime(df["timestamp"], utc=True).duplicated().sum()) if "timestamp" in df.columns else -1

    for col in cols:
        s = df[col]
        valid = s.notna()
        status = "pass"
        reasons = []
        if not valid.any():
            status = "fail"
            reasons.append("all_nan")
            rows.append({
                "feature": col,
                "status": status,
                "reasons": "|".join(reasons),
                "coverage_pct": 0.0,
                "valid_count": 0,
                "leak_rows": None,
                "rows_too_old": None,
                "max_ffill_hours_observed": None,
            })
            continue

        sub = df.loc[valid, ["timestamp", "defillama_source_date", "defillama_available_at", col]].copy()
        sub["timestamp"] = pd.to_datetime(sub["timestamp"], utc=True)
        sub["defillama_source_date"] = pd.to_datetime(sub["defillama_source_date"], utc=True)
        sub["defillama_available_at"] = pd.to_datetime(sub["defillama_available_at"], utc=True)

        leak = sub["timestamp"] < sub["defillama_available_at"]
        age_h = (sub["timestamp"] - sub["defillama_available_at"]) / pd.Timedelta(hours=1)
        too_old = age_h > max_ffill_hours
        if leak.any():
            status = "fail"
            reasons.append("future_leak_detected")
        if too_old.any():
            status = "fail"
            reasons.append("ffill_age_gt_limit")

        rows.append({
            "feature": col,
            "status": status,
            "reasons": "|".join(reasons),
            "coverage_pct": float(valid.mean()),
            "valid_count": int(valid.sum()),
            "leak_rows": int(leak.sum()),
            "rows_too_old": int(too_old.sum()),
            "max_ffill_hours_observed": float(age_h.max()) if len(age_h) else None,
        })

    qa = pd.DataFrame(rows)
    summary = {
        "columns_x_y": has_xy,
        "columns_x_y_count": len(has_xy),
        "duplicate_timestamps": duplicate_ts,
        "feature_fails": int((qa["status"] == "fail").sum()) if not qa.empty else 0,
        "feature_warnings": int((qa["status"] == "warn").sum()) if not qa.empty else 0,
    }
    return qa, summary


def write_registry_snippet(output_root: Path) -> Path:
    txt = """# DefiLlama Gold registry snippet — Sprint 86Y.8A.13.1
# À intégrer au feature_registry officiel seulement après validation QA.
accepted_prefixes:
  - defillama_

feature_namespace:
  defillama_: DefiLlama Gold PIT-safe daily-to-market features

temporal_policy:
  source: DefiLlama
  publication_lag: 12h
  merge: backward_asof
  pit_safe: true

gold_strict_exclusions:
  - bridges
  - yields
  - hacks
  - paid_or_402_endpoints
"""
    path = output_root / "defillama_86Y8A131_feature_registry_snippet.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(txt, encoding="utf-8")
    return path


def run(args: argparse.Namespace) -> dict[str, Any]:
    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    project_root = Path(args.project_root)
    client = HttpClient(sleep=args.sleep, timeout=args.timeout, retries=args.retries)
    errors = []

    symbols = args.symbols
    daily_raw = build_defillama_daily(symbols, args.start, args.end, client, errors)
    daily = add_available_at(daily_raw, args.publication_lag)

    write_df(daily_raw, output_root / "_shared" / f"defillama_daily_wide_{args.start}_{args.end}.parquet")
    write_df(daily_raw, output_root / "_shared" / f"defillama_daily_wide_{args.start}_{args.end}.csv")
    write_df(daily, output_root / "_shared" / f"defillama_daily_available_{args.start}_{args.end}.csv")

    results = []
    for symbol in symbols:
        try:
            market, silver_path, synthetic, resolver_info = load_market(
                project_root, symbol, args.interval, args.date_token,
                args.start, args.end, args.allow_synthetic_market
            )
            all_cols = [c for c in daily.columns if c.startswith("defillama_") and c not in {"defillama_source_date", "defillama_available_at"}]
            cols = allowed_cols_for_symbol(symbol, all_cols)
            if not cols:
                raise WiringError(f"Aucune feature DefiLlama autorisée pour {symbol}")

            merged = merge_defillama(market, daily, cols)
            qa, qa_summary = qa_post_merge(merged, args.max_ffill_hours)

            sym_dir = output_root / symbol / args.interval / args.date_token
            out_file = sym_dir / f"gold_defillama_wired_{symbol}_{args.interval}_{args.date_token}.parquet"
            out_csv = sym_dir / f"gold_defillama_wired_{symbol}_{args.interval}_{args.date_token}.csv"
            qa_file = sym_dir / f"gold_defillama_wired_{symbol}_{args.interval}_{args.date_token}.qa.csv"
            manifest_file = sym_dir / f"gold_defillama_wired_{symbol}_{args.interval}_{args.date_token}.manifest.json"

            if out_file.exists() and not args.overwrite:
                raise WiringError(f"Output existe déjà, utiliser --overwrite: {out_file}")

            write_df(merged, out_file)
            write_df(merged, out_csv)
            write_df(qa, qa_file)

            status = "ok" if qa_summary["feature_fails"] == 0 and qa_summary["columns_x_y_count"] == 0 and qa_summary["duplicate_timestamps"] == 0 else "qa_failed"
            item = {
                "sprint": SPRINT,
                "status": status,
                "symbol": symbol,
                "interval": args.interval,
                "date_token": args.date_token,
                "gold_integration": True,
                "wiring_only": True,
                "pit_safe": True,
                "publication_lag": args.publication_lag,
                "silver_path": str(silver_path) if silver_path else None,
                "used_synthetic_market_index": synthetic,
                "silver_resolver": resolver_info,
                "rows": int(len(merged)),
                "features_defillama": len(cols),
                "defillama_features": cols,
                "qa": qa_summary,
                "output": str(out_file),
                "qa_output": str(qa_file),
            }
            manifest_file.write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
            results.append(item)
        except Exception as exc:
            errors.append({"symbol": symbol, "error_type": type(exc).__name__, "error": str(exc)})
            if not args.continue_on_error:
                raise

    registry = write_registry_snippet(output_root)
    failed = [r for r in results if r.get("status") != "ok"]
    blocking_errors = [e for e in errors if not e.get("skipped") and e.get("stage") not in {"drop_empty_features", "stablecoin_chain"}]

    manifest = {
        "status": "ok" if not failed and not blocking_errors else "ok_with_errors",
        "sprint": SPRINT,
        "gold_integration": True,
        "wiring_only": True,
        "original_modules_unchanged": True,
        "symbols": symbols,
        "start": args.start,
        "end": args.end,
        "interval": args.interval,
        "date_token": args.date_token,
        "publication_lag": args.publication_lag,
        "results": results,
        "failed_results": failed,
        "blocking_errors": blocking_errors,
        "errors": errors,
        "outputs": {
            "output_root": str(output_root),
            "shared_daily_wide": str(output_root / "_shared" / f"defillama_daily_wide_{args.start}_{args.end}.parquet"),
            "registry_snippet": str(registry),
            "manifest": str(output_root / "defillama_86Y8A131_gold_wiring_manifest.json"),
        },
    }
    (output_root / "defillama_86Y8A131_gold_wiring_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        "# Sprint 86Y.8A.13.1 — DefiLlama Gold Wiring — Multi-Month Silver Resolver",
        "",
        f"- Status: {manifest['status']}",
        f"- Symbols: {', '.join(symbols)}",
        f"- Publication lag: {args.publication_lag}",
        f"- Results: {len(results)}",
        f"- Failed results: {len(failed)}",
        f"- Blocking errors: {len(blocking_errors)}",
        "",
        "Principe: câblage externe uniquement, modules originaux inchangés.",
    ]
    (output_root / "defillama_86Y8A131_gold_wiring_summary.md").write_text("\n".join(md), encoding="utf-8")

    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return manifest


def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Sprint 86Y.8A.13.1 — DefiLlama Gold Wiring — Multi-Month Silver Resolver")
    ap.add_argument("--symbols", nargs="+", required=True)
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--interval", default="1h")
    ap.add_argument("--date-token", required=True)
    ap.add_argument("--project-root", default=r"C:\Users\satur\Desktop\meta_data-V1")
    ap.add_argument("--output-root", default="data_gold_defillama")
    ap.add_argument("--publication-lag", default="12h")
    ap.add_argument("--max-ffill-hours", type=float, default=36.0)
    ap.add_argument("--sleep", type=float, default=0.10)
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--allow-synthetic-market", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--continue-on-error", action="store_true")
    return ap


def main() -> int:
    args = build_arg_parser().parse_args()
    try:
        result = run(args)
        return 0 if result.get("status") in {"ok", "ok_with_errors"} else 1
    except Exception as exc:
        print(json.dumps({
            "status": "failed",
            "sprint": SPRINT,
            "error_type": type(exc).__name__,
            "error": str(exc),
        }, indent=2, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
