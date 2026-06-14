#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sprint 86Y.17.5 — Bridge Asset Route Flow GOLD Integration Patch

But : transformer la production Dune `bridge_asset_route_flow` en features Silver PIT-safe,
puis éventuellement les injecter dans un parquet Silver/Gold global via merge_asof backward.

Entrée attendue 86Y.17.3C / GOLD 86Y.17.5 :
 timestamp, metric_name, source_chain, destination_chain, chain, asset, bridge, route, value, unit, granularity

Sorties :
 - Silver Dune long/feature-ready : data_silver_dune/dune/bridge_asset_route_flow/<granularity>/<YYYY>/<MM>/...
 - Manifest JSON + report JSON
 - Optionnel : Gold merged si --base-silver-file est fourni
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import pandas as pd

SPRINT = "86Y.17.5"
METRIC_IN = "bridge_asset_route_flow"
PREFIX = "dune_bridge_asset_route_flow"

SYMBOL_TO_CHAIN = {
    "BTCUSDT": "bitcoin",
    "ETHUSDT": "ethereum",
    "BNBUSDT": "bnb",
    "AVAXUSDT": "avalanche",
    "MATICUSDT": "polygon",
    "POLUSDT": "polygon",
    "LINKUSDT": "ethereum",
    "ARBUSDT": "arbitrum",
    "OPUSDT": "optimism",
    "SOLUSDT": "solana",   # gardé pour mapping futur, bridge EVM incomplet selon dettes actuelles
    "SUIUSDT": "sui",
    "APTUSDT": "aptos",
    "DOGEUSDT": "dogecoin",
    "XRPUSDT": "xrp",
}

CHAIN_ALIASES = {
    "eth": "ethereum",
    "ethereum": "ethereum",
    "arb": "arbitrum",
    "arbitrum one": "arbitrum",
    "arbitrum": "arbitrum",
    "op": "optimism",
    "optimism": "optimism",
    "matic": "polygon",
    "polygon": "polygon",
    "bnb": "bnb",
    "bsc": "bnb",
    "binance smart chain": "bnb",
    "avalanche": "avalanche",
    "avax": "avalanche",
    "base": "base",
    "zksync": "zksync",
    "zksync era": "zksync",
    "gnosis": "gnosis",
    "fantom": "fantom",
    "linea": "linea",
    "scroll": "scroll",
    "mantle": "mantle",
}

REQUIRED_COLUMNS = [
    "timestamp", "metric_name", "source_chain", "destination_chain", "chain",
    "asset", "bridge", "route", "value", "unit", "granularity"
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def safe_write_json(path: Path, obj: dict) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def normalize_chain(x) -> Optional[str]:
    if pd.isna(x):
        return None
    s = str(x).strip().lower()
    if not s:
        return None
    return CHAIN_ALIASES.get(s, s)


def infer_month_token(start: str) -> Tuple[str, str]:
    ts = pd.Timestamp(start, tz="UTC")
    return f"{ts.year:04d}", f"{ts.month:02d}"


def default_input_path(root: Path, granularity: str, start: str) -> Path:
    y, m = infer_month_token(start)
    return root / "dune" / METRIC_IN / granularity / y / m / f"dune_{METRIC_IN}_{granularity}_{y}-{m}.parquet"


def default_silver_path(root: Path, granularity: str, start: str, symbol: str, chain: str) -> Path:
    y, m = infer_month_token(start)
    name = f"silver_dune_{METRIC_IN}_{symbol}_{chain}_{granularity}_{y}-{m}.parquet"
    return root / "dune" / METRIC_IN / granularity / y / m / name


def default_gold_path(root: Path, granularity: str, start: str, symbol: str, chain: str) -> Path:
    y, m = infer_month_token(start)
    name = f"gold_merged_with_dune_{METRIC_IN}_{symbol}_{chain}_{granularity}_{y}-{m}.parquet"
    return root / "dune" / METRIC_IN / granularity / y / m / name


def load_production(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Input production parquet introuvable: {path}")
    df = pd.read_parquet(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise RuntimeError(f"Colonnes obligatoires manquantes dans input: {missing}")
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["timestamp", "value"])
    df = df[df["metric_name"].astype(str).eq(METRIC_IN)]
    return df


def add_availability_timestamp(df: pd.DataFrame, publication_lag: str) -> pd.DataFrame:
    lag = pd.Timedelta(publication_lag)
    out = df.copy()
    out["available_at"] = out["timestamp"] + lag
    return out


def make_features(df: pd.DataFrame, target_chain: str, include_global: bool = True) -> Tuple[pd.DataFrame, dict]:
    """Agrège les routes bridge en features par timestamp pour une destination chain cible.

    On conserve une logique PIT-safe en utilisant ensuite `available_at` pour le merge.
    Les valeurs sont USD agrégées, car 86Y.17.3C / GOLD 86Y.17.5 utilise asset=ALL_ASSETS_USD.
    """
    if df.empty:
        return pd.DataFrame(), {"status": "needs_attention", "reason": "input_empty"}

    w = df.copy()
    w["source_chain_norm"] = w["source_chain"].map(normalize_chain)
    w["destination_chain_norm"] = w["destination_chain"].map(normalize_chain)
    w["chain_norm"] = w["chain"].map(normalize_chain)
    target = normalize_chain(target_chain)

    inbound = w[w["destination_chain_norm"].eq(target)].copy()
    outbound = w[w["source_chain_norm"].eq(target)].copy()
    related = w[w["destination_chain_norm"].eq(target) | w["source_chain_norm"].eq(target)].copy()
    global_df = w.copy()

    pieces: List[pd.DataFrame] = []

    def ag(frame: pd.DataFrame, suffix: str) -> pd.DataFrame:
        if frame.empty:
            return pd.DataFrame({"timestamp": sorted(w["timestamp"].dropna().unique())})
        g = frame.groupby("timestamp", as_index=False).agg(
            **{
                f"{PREFIX}_{suffix}_usd_sum": ("value", "sum"),
                f"{PREFIX}_{suffix}_route_count": ("route", pd.Series.nunique),
                f"{PREFIX}_{suffix}_bridge_count": ("bridge", pd.Series.nunique),
                f"{PREFIX}_{suffix}_source_chain_count": ("source_chain_norm", pd.Series.nunique),
                f"{PREFIX}_{suffix}_destination_chain_count": ("destination_chain_norm", pd.Series.nunique),
                f"{PREFIX}_{suffix}_row_count": ("value", "size"),
                f"{PREFIX}_{suffix}_usd_mean": ("value", "mean"),
                f"{PREFIX}_{suffix}_usd_max": ("value", "max"),
            }
        )
        # Concentration top route par jour
        top = (
            frame.groupby(["timestamp", "route"], as_index=False)["value"].sum()
            .sort_values(["timestamp", "value"], ascending=[True, False])
            .groupby("timestamp", as_index=False).head(1)
            .rename(columns={"value": f"{PREFIX}_{suffix}_top_route_usd", "route": f"{PREFIX}_{suffix}_top_route"})
        )
        g = g.merge(top[["timestamp", f"{PREFIX}_{suffix}_top_route", f"{PREFIX}_{suffix}_top_route_usd"]], on="timestamp", how="left")
        denom = g[f"{PREFIX}_{suffix}_usd_sum"].replace(0, pd.NA)
        g[f"{PREFIX}_{suffix}_top_route_share"] = g[f"{PREFIX}_{suffix}_top_route_usd"] / denom
        return g

    base = pd.DataFrame({"timestamp": sorted(w["timestamp"].dropna().unique())})
    for suffix, frame in [
        ("inbound", inbound),
        ("outbound", outbound),
        ("related", related),
    ]:
        base = base.merge(ag(frame, suffix), on="timestamp", how="left")
    if include_global:
        base = base.merge(ag(global_df, "global"), on="timestamp", how="left")

    # Net flow cible = inbound - outbound, utile pour rotation inter-chain.
    base[f"{PREFIX}_target_net_usd"] = (
        base.get(f"{PREFIX}_inbound_usd_sum", 0).fillna(0) -
        base.get(f"{PREFIX}_outbound_usd_sum", 0).fillna(0)
    )
    inbound_sum = base.get(f"{PREFIX}_inbound_usd_sum", pd.Series(0, index=base.index)).fillna(0)
    outbound_sum = base.get(f"{PREFIX}_outbound_usd_sum", pd.Series(0, index=base.index)).fillna(0)
    gross = (inbound_sum + outbound_sum).replace(0, pd.NA)
    base[f"{PREFIX}_target_net_over_gross"] = base[f"{PREFIX}_target_net_usd"] / gross

    base["chain"] = target
    base["metric_name"] = METRIC_IN
    base["asset"] = "ALL_ASSETS_USD"
    base["unit"] = "USD"
    return base.sort_values("timestamp").reset_index(drop=True), {
        "status": "ok",
        "target_chain": target,
        "input_rows": int(len(df)),
        "inbound_rows": int(len(inbound)),
        "outbound_rows": int(len(outbound)),
        "related_rows": int(len(related)),
        "feature_rows": int(len(base)),
    }


def apply_publication_lag(features: pd.DataFrame, publication_lag: str) -> pd.DataFrame:
    if features.empty:
        return features
    out = features.copy()
    out["timestamp_raw"] = out["timestamp"]
    out["available_at"] = out["timestamp"] + pd.Timedelta(publication_lag)
    return out.sort_values("available_at").reset_index(drop=True)


def merge_into_base(base_path: Path, features: pd.DataFrame, tolerance: str, timestamp_col: str = "timestamp") -> Tuple[pd.DataFrame, dict]:
    if not base_path.exists():
        raise FileNotFoundError(f"Base Silver/Gold introuvable: {base_path}")
    base = pd.read_parquet(base_path).copy()
    if timestamp_col not in base.columns:
        # fallback fréquent dans certains exports
        candidates = [c for c in ["open_time", "bar_open_time", "datetime", "date"] if c in base.columns]
        if not candidates:
            raise RuntimeError(f"Aucune colonne timestamp trouvée dans base. Attendue: {timestamp_col}")
        timestamp_col = candidates[0]

    base[timestamp_col] = pd.to_datetime(base[timestamp_col], utc=True, errors="coerce")
    base = base.dropna(subset=[timestamp_col]).sort_values(timestamp_col)

    feat_cols = [c for c in features.columns if c not in {"timestamp", "timestamp_raw"}]
    feat = features[["available_at"] + feat_cols].copy().sort_values("available_at")
    before_cols = set(base.columns)
    merged = pd.merge_asof(
        base,
        feat,
        left_on=timestamp_col,
        right_on="available_at",
        direction="backward",
        tolerance=pd.Timedelta(tolerance),
    )
    new_cols = [c for c in merged.columns if c not in before_cols]
    # QA anti future leakage : chaque ligne mergée doit vérifier available_at <= timestamp base
    bad = merged["available_at"].notna() & (merged["available_at"] > merged[timestamp_col])
    report = {
        "base_rows": int(len(base)),
        "merged_rows": int(len(merged)),
        "new_columns": new_cols,
        "new_column_count": int(len(new_cols)),
        "negative_age_count": int(bad.sum()),
        "timestamp_col": timestamp_col,
        "tolerance": tolerance,
    }
    if bad.any():
        raise RuntimeError(f"Anti-leakage FAIL: {int(bad.sum())} lignes avec available_at future")
    return merged, report


def write_parquet(df: pd.DataFrame, path: Path, overwrite: bool) -> None:
    ensure_dir(path.parent)
    if path.exists() and not overwrite:
        raise FileExistsError(f"Fichier existe déjà, utiliser --overwrite: {path}")
    df.to_parquet(path, index=False)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="86Y.17.4 Bridge Asset Route Flow Silver/Gold Injection")
    p.add_argument("--input-file", default=None, help="Parquet production 86Y.17.3C / GOLD 86Y.17.5. Si absent, chemin inféré depuis --production-root/start/granularity.")
    p.add_argument("--production-root", default="data_production_dune", help="Racine data_production_dune")
    p.add_argument("--silver-root", default="data_silver_dune", help="Racine sortie Silver Dune")
    p.add_argument("--gold-root", default="data_gold", help="Racine sortie Gold merged")
    p.add_argument("--reports-root", default="reports", help="Racine rapports")
    p.add_argument("--start", required=True, help="Début période, ex: 2024-01-01")
    p.add_argument("--end", required=True, help="Fin période exclusive, ex: 2024-02-01")
    p.add_argument("--granularity", default="1d", choices=["1d"], help="Granularité supportée")
    p.add_argument("--symbol", default="BTCUSDT", help="Symbole cible pour mapping chain")
    p.add_argument("--target-chain", default=None, help="Override chain cible, ex: ethereum/arbitrum/polygon")
    p.add_argument("--publication-lag", default="1D", help="Lag de disponibilité Dune, ex: 1D ou 12H")
    p.add_argument("--merge-tolerance", default="370D", help="Tolérance merge_asof pour base 1h/1d")
    p.add_argument("--base-silver-file", default=None, help="Optionnel: parquet Silver/Gold global à enrichir")
    p.add_argument("--base-timestamp-col", default="timestamp", help="Colonne temps dans base")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--no-global-features", action="store_true", help="Désactive features globales bridge")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    report = {
        "sprint": SPRINT,
        "created_at": utc_now(),
        "status": "started",
        "args": vars(args),
    }
    reports_dir = Path(args.reports_root) / "bridge_asset_route_flow_injection"
    report_path = reports_dir / "bridge_asset_route_flow_injection_report.json"

    try:
        target_chain = args.target_chain or SYMBOL_TO_CHAIN.get(args.symbol.upper())
        if not target_chain:
            raise RuntimeError(f"Impossible d'inférer target_chain depuis symbol={args.symbol}. Fournir --target-chain.")
        target_chain = normalize_chain(target_chain)

        input_path = Path(args.input_file) if args.input_file else default_input_path(Path(args.production_root), args.granularity, args.start)
        df = load_production(input_path)
        df = df[(df["timestamp"] >= pd.Timestamp(args.start, tz="UTC")) & (df["timestamp"] < pd.Timestamp(args.end, tz="UTC"))]

        features, feature_report = make_features(df, target_chain, include_global=not args.no_global_features)
        if feature_report.get("status") != "ok":
            report.update({"status": "needs_attention", "feature_report": feature_report, "input_file": str(input_path)})
            safe_write_json(report_path, report)
            print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
            return 2

        features = apply_publication_lag(features, args.publication_lag)
        silver_path = default_silver_path(Path(args.silver_root), args.granularity, args.start, args.symbol.upper(), target_chain)
        write_parquet(features, silver_path, args.overwrite)
        manifest = {
            "sprint": SPRINT,
            "stage": "silver_feature_ready",
            "metric": METRIC_IN,
            "symbol": args.symbol.upper(),
            "target_chain": target_chain,
            "publication_lag": args.publication_lag,
            "rows": int(len(features)),
            "columns": list(features.columns),
            "input_path": str(input_path),
            "input_sha256": sha256_file(input_path),
            "output_path": str(silver_path),
            "output_sha256": sha256_file(silver_path),
            "created_at": utc_now(),
            "pit_policy": "available_at = timestamp + publication_lag; downstream merge_asof backward only",
            "asset_resolution": "aggregate_usd_bucket_not_token_level",
        }
        manifest_path = silver_path.with_suffix(".manifest.json")
        safe_write_json(manifest_path, manifest)

        report.update({
            "status": "ok",
            "input_file": str(input_path),
            "input_rows": int(len(df)),
            "feature_report": feature_report,
            "silver": {
                "status": "ok",
                "path": str(silver_path),
                "manifest_path": str(manifest_path),
                "rows": int(len(features)),
                "columns": list(features.columns),
                "publication_lag": args.publication_lag,
            }
        })

        if args.base_silver_file:
            merged, merge_report = merge_into_base(Path(args.base_silver_file), features, args.merge_tolerance, args.base_timestamp_col)
            gold_path = default_gold_path(Path(args.gold_root), args.granularity, args.start, args.symbol.upper(), target_chain)
            write_parquet(merged, gold_path, args.overwrite)
            gold_manifest = {
                "sprint": SPRINT,
                "stage": "gold_merge_asof",
                "metric": METRIC_IN,
                "symbol": args.symbol.upper(),
                "target_chain": target_chain,
                "base_silver_file": args.base_silver_file,
                "base_sha256": sha256_file(Path(args.base_silver_file)),
                "silver_feature_file": str(silver_path),
                "publication_lag": args.publication_lag,
                "merge_tolerance": args.merge_tolerance,
                "merge_report": merge_report,
                "output_path": str(gold_path),
                "output_sha256": sha256_file(gold_path),
                "created_at": utc_now(),
            }
            gold_manifest_path = gold_path.with_suffix(".manifest.json")
            safe_write_json(gold_manifest_path, gold_manifest)
            report["gold"] = {
                "status": "ok",
                "path": str(gold_path),
                "manifest_path": str(gold_manifest_path),
                **merge_report,
            }

        safe_write_json(report_path, report)
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
        return 0
    except Exception as e:
        report.update({
            "status": "error",
            "error_type": type(e).__name__,
            "message": str(e),
        })
        safe_write_json(report_path, report)
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
