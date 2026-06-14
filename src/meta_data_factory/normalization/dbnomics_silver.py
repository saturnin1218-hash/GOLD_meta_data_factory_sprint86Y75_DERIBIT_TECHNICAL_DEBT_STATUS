from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass
class DBnomicsSilverResult:
    date_token: str
    status: str
    input_path: str | None = None
    output_path: str | None = None
    rows_base: int = 0
    rows_dbnomics: int = 0
    columns_added: list[str] | None = None
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["columns_added"] = d.get("columns_added") or []
        return d


TIME_CANDIDATES = [
    "available_at", "effective_available_at", "published_at", "timestamp", "date", "datetime",
    "time", "period", "as_of_date", "context_timestamp", "source_timestamp",
]


def _global_silver_path(root: str | Path, symbol: str, interval: str, date_token: str, suffix: str = "okx") -> Path:
    year, month = str(date_token).split("-", 1)
    sym = str(symbol).upper()
    return Path(root) / sym / interval / year / month / f"silver_merged_{sym}_{interval}_{date_token}_{suffix}.parquet"


def _out_path(root: str | Path, symbol: str, interval: str, date_token: str) -> Path:
    year, month = str(date_token).split("-", 1)
    sym = str(symbol).upper()
    return Path(root) / sym / interval / year / month / f"silver_merged_{sym}_{interval}_{date_token}_dbnomics.parquet"


def canonical_dbnomics_factor_path(root: str | Path, *, start: str, end: str) -> Path:
    """Sprint 86Y.6.6: canonical DBnomics Silver factor output path.

    The DBnomics global merge should not pick an arbitrary parquet from a root.
    The canonical producer writes exactly this file name via build_dbnomics_silver.
    """
    return Path(root) / f"silver_dbnomics_factors_{start}_{end}.parquet"


def _read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() in {".json", ".jsonl"}:
        return pd.read_json(path, lines=path.suffix.lower() == ".jsonl")
    raise ValueError(f"Unsupported DBnomics factor file: {path}")


def _find_time_col(df: pd.DataFrame) -> str | None:
    lower = {str(c).lower(): c for c in df.columns}
    for c in TIME_CANDIDATES:
        if c in lower:
            return str(lower[c])
    for c in df.columns:
        s = str(c).lower()
        if "date" in s or "time" in s or "timestamp" in s:
            return str(c)
    return None


def _discover_factor_files(root: str | Path) -> list[Path]:
    base = Path(root)
    if not base.exists():
        return []
    files: list[Path] = []
    for ext in ("*.parquet", "*.csv", "*.json", "*.jsonl"):
        files.extend(base.rglob(ext))
    # Prefer explicit macro/factor outputs, avoid manifests/reports when possible.
    files = [p for p in files if not any(x in p.name.lower() for x in ["manifest", "audit", "report", "schema"])]
    return sorted(files, key=lambda p: ("factor" not in p.name.lower(), len(str(p))))


def _load_dbnomics_features(
    root: str | Path,
    *,
    prefix: str,
    start: str,
    end: str,
    factor_file: str | Path | None = None,
    allow_discovery_fallback: bool = False,
) -> tuple[pd.DataFrame | None, str | None, str | None]:
    canonical = Path(factor_file) if factor_file else canonical_dbnomics_factor_path(root, start=start, end=end)
    candidates: list[Path] = []
    if canonical.exists():
        candidates.append(canonical)
    elif allow_discovery_fallback:
        candidates.extend(_discover_factor_files(root))
    else:
        return None, None, f"canonical_dbnomics_factor_file_missing:{canonical}"

    seen_paths: set[str] = set()
    loaded_candidate_paths: list[str] = []
    empty_after_pit_paths: list[str] = []
    for path in candidates:
        spath = str(path)
        if spath in seen_paths:
            continue
        seen_paths.add(spath)
        try:
            df = _read_any(path)
            loaded_candidate_paths.append(spath)
            if df.empty:
                last_error = f"dbnomics_factor_file_empty:{spath}"
                continue
            tcol = _find_time_col(df)
            if tcol is None:
                last_error = f"dbnomics_factor_time_column_missing:{spath}"
                continue
            df = df.copy()
            df["dbnomics_available_at"] = pd.to_datetime(df[tcol], utc=True, errors="coerce")
            df = df.dropna(subset=["dbnomics_available_at"]).sort_values("dbnomics_available_at")
            if df.empty:
                last_error = f"dbnomics_factor_available_at_empty:{spath}"
                continue
            start_ts = pd.to_datetime(start, utc=True)
            end_ts = pd.to_datetime(end, utc=True)
            # keep a lookback so slow macro factors can asof-merge into the first bars
            df = df[(df["dbnomics_available_at"] < end_ts) & (df["dbnomics_available_at"] >= start_ts - pd.Timedelta(days=730))]
            if df.empty:
                empty_after_pit_paths.append(spath)
                last_error = f"dbnomics_factor_file_loaded_but_no_pit_rows:{spath}; window=[{start},{end})"
                continue
            protected = {tcol, "dbnomics_available_at"}
            rename: dict[str, str] = {}
            for c in df.columns:
                if c in protected:
                    continue
                sc = str(c)
                if sc.startswith(prefix):
                    rename[sc] = sc
                else:
                    rename[sc] = f"{prefix}{sc}"
            df = df.rename(columns=rename)
            # Sprint 86Y.5A.5: exclude dbnomics_available_at from feature columns
            # when the feature prefix is the default "dbnomics_".
            feature_cols = [
                c for c in df.columns
                if str(c).startswith(prefix) and str(c) != "dbnomics_available_at"
            ]
            keep = ["dbnomics_available_at"] + feature_cols
            seen = set()
            keep = [c for c in keep if not (c in seen or seen.add(c))]
            return df[keep].drop_duplicates("dbnomics_available_at"), str(path), None
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            continue
    if empty_after_pit_paths:
        return None, None, locals().get("last_error")
    if loaded_candidate_paths:
        return None, None, locals().get("last_error") or f"dbnomics_factor_file_loaded_but_unusable:{loaded_candidate_paths[0]}"
    return None, None, locals().get("last_error")



def qa_dbnomics_merged_silver(
    *,
    input_path: str | Path,
    output: str | Path | None = None,
    feature_prefix: str = "dbnomics_",
    min_feature_columns: int = 1,
    max_nan_ratio: float = 1.0,
    fail_on_warning: bool = False,
) -> dict[str, Any]:
    """Sprint 86Y.6.5: QA post-merge for DBnomics-enriched Silver Global."""
    path = Path(input_path)
    report: dict[str, Any] = {
        "command": "dbnomics-merge-qa",
        "sprint": "86Y.6.5",
        "input_path": str(path),
        "status": "ok",
        "errors": [],
        "warnings": [],
    }
    if not path.exists():
        report["status"] = "error"
        report["errors"].append("input_path_missing")
    else:
        df = pd.read_parquet(path)
        report["row_count"] = int(len(df))
        report["column_count"] = int(len(df.columns))
        hygiene_bad = [str(c) for c in df.columns if str(c).endswith("_x") or str(c).endswith("_y")]
        if hygiene_bad:
            report["errors"].append({"column_hygiene_suffixes": hygiene_bad})
        feature_cols = [str(c) for c in df.columns if str(c).startswith(feature_prefix) and str(c) != "dbnomics_available_at"]
        report["feature_columns"] = feature_cols
        report["feature_column_count"] = int(len(feature_cols))
        if len(feature_cols) < int(min_feature_columns):
            report["errors"].append(f"feature_column_count_below_min:{len(feature_cols)}<{int(min_feature_columns)}")
        if "dbnomics_available_at" not in df.columns:
            report["errors"].append("dbnomics_available_at_missing")
        left_key = "decision_timestamp" if "decision_timestamp" in df.columns else ("bar_open_time" if "bar_open_time" in df.columns else None)
        report["left_key"] = left_key
        if left_key and "dbnomics_available_at" in df.columns:
            lk = pd.to_datetime(df[left_key], utc=True, errors="coerce")
            av = pd.to_datetime(df["dbnomics_available_at"], utc=True, errors="coerce")
            future_mask = av.notna() & lk.notna() & (av > lk)
            report["future_leakage_count"] = int(future_mask.sum())
            if int(future_mask.sum()) > 0:
                report["errors"].append("dbnomics_available_at_after_left_key")
            report["dbnomics_available_at_min"] = str(av.min()) if av.notna().any() else None
            report["dbnomics_available_at_max"] = str(av.max()) if av.notna().any() else None
        if feature_cols:
            nan_rates = {c: float(df[c].isna().mean()) for c in feature_cols}
            report["nan_rate_by_feature"] = nan_rates
            over = {c: v for c, v in nan_rates.items() if v > float(max_nan_ratio)}
            if over:
                report["warnings"].append({"nan_rate_above_threshold": over})
            report["rows_with_any_dbnomics_feature_ratio"] = float(df[feature_cols].notna().any(axis=1).mean()) if len(df) else 0.0
        if report["errors"] or (fail_on_warning and report["warnings"]):
            report["status"] = "error"
        elif report["warnings"]:
            report["status"] = "warning"
    if output:
        out = Path(output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return report


def merge_dbnomics_to_silver(
    *,
    symbol: str,
    interval: str,
    date_token: str,
    base_silver_root: str | Path,
    dbnomics_root: str | Path,
    output_root: str | Path,
    base_suffix: str = "okx",
    feature_prefix: str = "dbnomics_",
    tolerance: str = "370D",
    start: str,
    end: str,
    overwrite: bool = False,
    factor_file: str | Path | None = None,
    allow_discovery_fallback: bool = False,
    required: bool = False,
    min_non_null_ratio: float = 0.0,
) -> DBnomicsSilverResult:
    src = _global_silver_path(base_silver_root, symbol, interval, date_token, base_suffix)
    if not src.exists():
        # Deribit advanced output uses its own suffix in this sprint.
        alt = _global_silver_path(base_silver_root, symbol, interval, date_token, "deribit_advanced")
        src = alt if alt.exists() else src
    out = _out_path(output_root, symbol, interval, date_token)
    if out.exists() and not overwrite:
        return DBnomicsSilverResult(date_token, "ok", output_path=str(out), message="reused_existing")
    if not src.exists():
        return DBnomicsSilverResult(date_token, "error", input_path=str(src), message="missing_base_silver")

    base = pd.read_parquet(src)
    left_key = "decision_timestamp" if "decision_timestamp" in base.columns else "bar_open_time"
    base = base.sort_values(left_key)
    base[left_key] = pd.to_datetime(base[left_key], utc=True, errors="coerce")
    feats, fpath, err = _load_dbnomics_features(
        dbnomics_root,
        prefix=feature_prefix,
        start=start,
        end=end,
        factor_file=factor_file,
        allow_discovery_fallback=allow_discovery_fallback,
    )
    if feats is None or feats.empty:
        msg = f"no_dbnomics_factor_file_found {err or ''}".strip()
        if required:
            return DBnomicsSilverResult(date_token, "error", input_path=str(src), rows_base=len(base), message=msg)
        out.parent.mkdir(parents=True, exist_ok=True)
        base.to_parquet(out, index=False)
        return DBnomicsSilverResult(date_token, "skipped", input_path=str(src), output_path=str(out), rows_base=len(base), message=msg)
    merged = pd.merge_asof(
        base.sort_values(left_key),
        feats.sort_values("dbnomics_available_at"),
        left_on=left_key,
        right_on="dbnomics_available_at",
        direction="backward",
        tolerance=pd.Timedelta(tolerance),
    )
    bad = [c for c in merged.columns if str(c).endswith("_x") or str(c).endswith("_y")]
    if bad:
        raise RuntimeError(json.dumps({"DBnomicsColumnHygieneError": bad}, ensure_ascii=False))
    added = [c for c in merged.columns if str(c).startswith(feature_prefix)] + (["dbnomics_available_at"] if "dbnomics_available_at" in merged.columns else [])
    feature_added = [c for c in added if c != "dbnomics_available_at"]
    if required and not feature_added:
        return DBnomicsSilverResult(date_token, "error", input_path=str(fpath), rows_base=len(base), rows_dbnomics=len(feats), columns_added=added, message="required_dbnomics_no_feature_columns_added")
    if required and feature_added:
        non_null = merged[feature_added].notna().any(axis=1).mean() if len(merged) else 0.0
        if non_null < float(min_non_null_ratio):
            return DBnomicsSilverResult(date_token, "error", input_path=str(fpath), rows_base=len(base), rows_dbnomics=len(feats), columns_added=added, message=f"required_dbnomics_non_null_ratio_below_threshold:{non_null:.6f}<{float(min_non_null_ratio):.6f}")
    out.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(out, index=False)
    return DBnomicsSilverResult(date_token, "ok", input_path=str(fpath), output_path=str(out), rows_base=len(base), rows_dbnomics=len(feats), columns_added=added)
