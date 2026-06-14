from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import pandas as pd

DEFAULT_BASE_URL = "https://api.db.nomics.world/v22/series"


@dataclass
class DBnomicsFetchResult:
    series: str
    status: str
    raw_path: str | None = None
    row_count: int = 0
    url: str | None = None
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DBnomicsBronzeResult:
    series: str
    status: str
    bronze_path: str | None = None
    manifest_path: str | None = None
    row_count: int = 0
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DBnomicsSilverBuildResult:
    status: str
    output_path: str | None = None
    manifest_path: str | None = None
    row_count: int = 0
    column_count: int = 0
    series_count: int = 0
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _safe_slug(s: str) -> str:
    return str(s).replace("/", "__").replace("\\", "__").replace(":", "_")


def _parse_series_spec(spec: str) -> tuple[str, str, str]:
    parts = [p for p in str(spec).split("/") if p]
    if len(parts) != 3:
        raise ValueError(f"DBnomics series must use PROVIDER/DATASET/SERIES format, got: {spec}")
    return parts[0], parts[1], parts[2]


def _fetch_json(url: str, timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "meta-data-factory/86Y.2.4"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec - user-configurable public data URL
        data = resp.read().decode("utf-8")
    return json.loads(data)


def fetch_dbnomics_series(
    *,
    series: list[str],
    start: str,
    end: str,
    raw_root: str | Path = "data_raw_dbnomics",
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
    sleep_sec: float = 0.2,
    overwrite: bool = False,
) -> list[DBnomicsFetchResult]:
    out_root = Path(raw_root)
    results: list[DBnomicsFetchResult] = []
    for spec in series:
        try:
            provider, dataset, code = _parse_series_spec(spec)
            slug = _safe_slug(spec)
            out_dir = out_root / provider / dataset / code
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"dbnomics_{slug}_{start}_{end}.json"
            if out_path.exists() and not overwrite:
                try:
                    payload = json.loads(out_path.read_text(encoding="utf-8"))
                    rc = len(_extract_observations(payload, spec))
                except Exception:
                    rc = 0
                results.append(DBnomicsFetchResult(spec, "ok", str(out_path), rc, message="reused_existing"))
                continue
            path = "/".join(urllib.parse.quote(x, safe="") for x in (provider, dataset, code))
            query = urllib.parse.urlencode({"observations": "1", "format": "json"})
            url = f"{base_url.rstrip('/')}/{path}?{query}"
            payload = _fetch_json(url, timeout=timeout)
            payload["_meta_data_factory"] = {
                "series_spec": spec,
                "provider": provider,
                "dataset": dataset,
                "series_code": code,
                "start": start,
                "end": end,
                "source_url": url,
                "fetched_at_utc": pd.Timestamp.utcnow().isoformat(),
                "time_contract": "[start,end)",
            }
            out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            rc = len(_extract_observations(payload, spec, start=start, end=end))
            results.append(DBnomicsFetchResult(spec, "ok", str(out_path), rc, url=url))
            if sleep_sec > 0:
                time.sleep(sleep_sec)
        except Exception as exc:
            results.append(DBnomicsFetchResult(spec, "error", message=f"{type(exc).__name__}: {exc}"))
    return results


def _dbnomics_docs(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Return DBnomics series documents from all v22 shapes used by the API.

    Important production bug fixed in Sprint 86Y.5A.4:
    DBnomics v22 single-series responses are shaped as::

        {"series": {"docs": [{"period": [...], "value": [...]}]}}

    The previous parser wrapped ``payload["series"]`` itself as a document and
    therefore never reached ``series.docs[0].period/value``.
    """
    if not isinstance(payload, dict):
        return []

    buckets: list[Any] = []
    series = payload.get("series")
    if isinstance(series, dict):
        buckets.append(series.get("docs"))
        # Some DBnomics responses may directly put a single doc-like object under
        # ``series``. Keep this fallback, but only after trying ``series.docs``.
        if any(k in series for k in ("period", "periods", "original_period", "value", "values", "observations")):
            buckets.append(series)
    elif isinstance(series, list):
        buckets.append(series)

    buckets.append(payload.get("docs"))

    docs: list[dict[str, Any]] = []
    for bucket in buckets:
        if not bucket:
            continue
        if isinstance(bucket, dict):
            # Either a single doc or a mapping of doc_id -> doc.
            if any(k in bucket for k in ("period", "periods", "original_period", "value", "values", "observations")):
                docs.append(bucket)
            else:
                docs.extend(v for v in bucket.values() if isinstance(v, dict))
        elif isinstance(bucket, list):
            docs.extend(x for x in bucket if isinstance(x, dict))
    return docs


def _period_to_timestamp(period: Any) -> pd.Timestamp | pd.NaT:
    """Parse DBnomics periods, including quarterly strings like ``1999-Q1``.

    We store the first day of the represented period. Downstream PIT safety is
    handled downstream by frequency-aware availability rules.
    """
    if period is None:
        return pd.NaT
    p = str(period).strip()
    if not p:
        return pd.NaT

    # Common DBnomics/BIS quarterly shape: 1999-Q1. Pandas parses this
    # inconsistently across versions, so handle explicitly.
    import re
    m = re.fullmatch(r"(\d{4})[- ]?Q([1-4])", p, flags=re.IGNORECASE)
    if m:
        year = int(m.group(1))
        quarter = int(m.group(2))
        month = (quarter - 1) * 3 + 1
        return pd.Timestamp(year=year, month=month, day=1, tz="UTC")

    # Monthly shapes such as 2024-01 or 2024M01.
    m = re.fullmatch(r"(\d{4})[- ]?M([0-1]?\d)", p, flags=re.IGNORECASE)
    if m:
        year = int(m.group(1))
        month = int(m.group(2))
        if 1 <= month <= 12:
            return pd.Timestamp(year=year, month=month, day=1, tz="UTC")

    return pd.to_datetime(p, utc=True, errors="coerce")


def _extract_observations(payload: dict[str, Any], spec: str, start: str | None = None, end: str | None = None) -> list[dict[str, Any]]:
    meta = payload.get("_meta_data_factory", {}) if isinstance(payload, dict) else {}
    provider, dataset, code = _parse_series_spec(meta.get("series_spec", spec))
    docs = _dbnomics_docs(payload)

    rows: list[dict[str, Any]] = []
    start_ts = pd.to_datetime(start, utc=True) if start is not None else None
    end_ts = pd.to_datetime(end, utc=True) if end is not None else None

    for doc in docs:
        periods = doc.get("period") or doc.get("periods") or doc.get("original_period") or []
        values = doc.get("value") or doc.get("values") or doc.get("observations") or []

        if isinstance(values, dict):
            iterator = values.items()
        else:
            iterator = zip(periods, values)

        doc_series_code = str(doc.get("series_code") or code)
        doc_series_spec = f"{provider}/{dataset}/{doc_series_code}"
        series_name = doc.get("series_name") or doc.get("name") or ""
        frequency = doc.get("@frequency") or doc.get("frequency") or ""

        for period, value in iterator:
            ts = _period_to_timestamp(period)
            if pd.isna(ts):
                continue
            if start_ts is not None and ts < start_ts:
                continue
            if end_ts is not None and ts >= end_ts:
                continue
            num = pd.to_numeric(value, errors="coerce")
            if pd.isna(num):
                continue
            rows.append({
                "timestamp": ts,
                "period": str(period),
                "provider": provider,
                "dataset": dataset,
                "series_code": doc_series_code,
                "series_spec": doc_series_spec,
                "series_name": series_name,
                "frequency": frequency,
                "value": num,
                "source": "DBnomics",
            })
    return rows



# ---------- Sprint 86Y.6.3: frequency-aware PIT availability ----------
def _normalize_frequency_token(value: Any, period: Any = None) -> str:
    """Infer a stable frequency token for DBnomics observations.

    DBnomics metadata is not homogeneous across providers. This helper accepts
    explicit metadata when present and falls back to the observation period
    string, so quarterly/monthly macro data is not treated as available on the
    first day of the represented period.
    """
    f = str(value or "").strip().lower()
    p = str(period or "").strip()
    if f in {"d", "day", "daily"}:
        return "D"
    if f in {"m", "month", "monthly"}:
        return "M"
    if f in {"q", "quarter", "quarterly"}:
        return "Q"
    if f in {"a", "y", "year", "annual", "yearly"}:
        return "A"
    import re
    if re.fullmatch(r"\d{4}[- ]?Q[1-4]", p, flags=re.IGNORECASE):
        return "Q"
    if re.fullmatch(r"\d{4}[- ]?M(0?[1-9]|1[0-2])", p, flags=re.IGNORECASE):
        return "M"
    if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", p):
        return "M"
    if re.fullmatch(r"\d{4}", p):
        return "A"
    return "D"


def _period_end_timestamp(timestamp: Any, frequency: Any) -> pd.Timestamp | pd.NaT:
    ts = pd.to_datetime(timestamp, utc=True, errors="coerce")
    if pd.isna(ts):
        return pd.NaT
    f = _normalize_frequency_token(frequency)
    if f == "Q":
        q_month = ((int(ts.month) - 1) // 3 + 1) * 3
        return pd.Timestamp(year=int(ts.year), month=q_month, day=1, tz="UTC") + pd.offsets.MonthEnd(0)
    if f == "M":
        return pd.Timestamp(year=int(ts.year), month=int(ts.month), day=1, tz="UTC") + pd.offsets.MonthEnd(0)
    if f == "A":
        return pd.Timestamp(year=int(ts.year), month=12, day=31, tz="UTC")
    return ts


def _parse_lag_map(publication_lag: str | dict[str, str] | None = None) -> dict[str, pd.Timedelta]:
    """Return frequency-aware conservative lags.

    Defaults are intentionally conservative for macro data:
    daily=1D, monthly=30D after month end, quarterly=45D after quarter end,
    annual=90D after year end. A scalar publication_lag is kept for backward
    compatibility and overrides only the daily rule; lower frequencies remain
    conservative unless a mapping is passed by code/tests.
    """
    lag_map = {"D": "1D", "M": "30D", "Q": "45D", "A": "90D"}
    if isinstance(publication_lag, dict):
        for k, v in publication_lag.items():
            kk = _normalize_frequency_token(k)
            lag_map[kk] = str(v)
    elif publication_lag:
        # Backward-compatible CLI scalar. Keep it for daily series only; the
        # whole point of 86Y.6.3 is to avoid 1D leakage on monthly/quarterly.
        lag_map["D"] = str(publication_lag)
    return {k: pd.Timedelta(v) for k, v in lag_map.items()}


def compute_dbnomics_available_at(timestamp: Any, frequency: Any = None, publication_lag: str | dict[str, str] | None = None) -> pd.Timestamp | pd.NaT:
    f = _normalize_frequency_token(frequency)
    base = _period_end_timestamp(timestamp, f)
    if pd.isna(base):
        return pd.NaT
    lag = _parse_lag_map(publication_lag).get(f, pd.Timedelta("1D"))
    return base + lag


def dbnomics_core16_smoke_validation(
    *,
    whitelist: str | Path = "config/dbnomics_whitelist_controlled.json",
    start: str,
    end: str,
    raw_root: str | Path = "data_raw_dbnomics_core16",
    bronze_root: str | Path = "data_bronze_dbnomics_core16",
    silver_root: str | Path = "data_silver_dbnomics_core16",
    output: str | Path = "reports/dbnomics_core16_smoke.json",
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
    sleep_sec: float = 0.2,
    publication_lag: str = "1D",
    feature_prefix: str = "dbnomics_",
    overwrite: bool = False,
    fail_on_empty: bool = False,
) -> dict[str, Any]:
    """Fetch and validate the controlled Core16 DBnomics whitelist.

    This is a production smoke command: every enabled whitelist series is
    checked for fetch status, bronze rows, dates, frequency and silver presence.
    """
    series = load_dbnomics_series_from_whitelist(whitelist, tiers=["gold_candidate", "silver_candidate", "gold", "production"])
    result = dbnomics_e2e(
        series=series,
        start=start,
        end=end,
        raw_root=raw_root,
        bronze_root=bronze_root,
        silver_root=silver_root,
        base_url=base_url,
        timeout=timeout,
        sleep_sec=sleep_sec,
        publication_lag=publication_lag,
        feature_prefix=feature_prefix,
        overwrite=overwrite,
    )
    rows: list[dict[str, Any]] = []
    bronze_by_series = {x.get("series"): x for x in result.get("bronze", []) if isinstance(x, dict)}
    fetch_by_series = {x.get("series"): x for x in result.get("fetch", []) if isinstance(x, dict)}
    for spec in series:
        b = bronze_by_series.get(spec, {})
        f = fetch_by_series.get(spec, {})
        row = {
            "series_id": spec,
            "fetch_status": f.get("status", "missing"),
            "bronze_status": b.get("status", "missing"),
            "rows": int(b.get("row_count") or 0),
            "min_date": None,
            "max_date": None,
            "frequency": None,
            "nan_rate": None,
            "status": "unknown",
        }
        bp = b.get("bronze_path")
        if bp and Path(bp).exists():
            try:
                df = pd.read_parquet(bp)
                if not df.empty:
                    row["min_date"] = str(pd.to_datetime(df["timestamp"], utc=True).min())
                    row["max_date"] = str(pd.to_datetime(df["timestamp"], utc=True).max())
                    if "frequency" in df.columns:
                        vals = [str(x) for x in df["frequency"].dropna().unique().tolist() if str(x)]
                        row["frequency"] = vals[0] if vals else None
                    row["nan_rate"] = float(pd.to_numeric(df["value"], errors="coerce").isna().mean())
            except Exception as exc:
                row["read_error"] = f"{type(exc).__name__}: {exc}"
        ok = row["fetch_status"] == "ok" and row["bronze_status"] == "ok" and row["rows"] > 0 and not row.get("read_error")
        row["status"] = "ok" if ok else "empty_or_error"
        rows.append(row)
    empty = [r for r in rows if r["status"] != "ok"]
    silver = result.get("silver", {}) if isinstance(result.get("silver"), dict) else {}
    manifest = {
        "status": "ok" if not empty else ("error" if fail_on_empty else "partial"),
        "command": "dbnomics-core16-smoke",
        "whitelist": str(whitelist),
        "requested_series_count": len(series),
        "ok_series_count": len(rows) - len(empty),
        "empty_or_error_series_count": len(empty),
        "series": rows,
        "silver": silver,
        "pit_policy": {
            "sprint": "86Y.6.3",
            "daily": "observation date + daily lag",
            "monthly": "month end + 30D",
            "quarterly": "quarter end + 45D",
            "annual": "year end + 90D",
        },
        "e2e_status": result.get("status"),
        "sprint": "86Y.6.4",
    }
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return manifest


def dbnomics_raw_to_bronze(
    *,
    raw_root: str | Path = "data_raw_dbnomics",
    bronze_root: str | Path = "data_bronze_dbnomics",
    start: str,
    end: str,
    overwrite: bool = False,
) -> list[DBnomicsBronzeResult]:
    raw_root = Path(raw_root)
    results: list[DBnomicsBronzeResult] = []
    for raw_path in sorted(raw_root.rglob("*.json")):
        try:
            payload = json.loads(raw_path.read_text(encoding="utf-8"))
            spec = payload.get("_meta_data_factory", {}).get("series_spec") or raw_path.stem.replace("dbnomics_", "").split("_")[0].replace("__", "/")
            rows = _extract_observations(payload, spec, start=start, end=end)
            if not rows:
                results.append(DBnomicsBronzeResult(spec, "empty", message=f"no_rows_in_window:{raw_path}"))
                continue
            df = pd.DataFrame(rows).dropna(subset=["timestamp", "value"]).sort_values("timestamp")
            if df.empty:
                results.append(DBnomicsBronzeResult(spec, "empty", message=f"all_rows_invalid:{raw_path}"))
                continue
            provider, dataset, code = _parse_series_spec(str(df["series_spec"].iloc[0]))
            out_dir = Path(bronze_root) / provider / dataset / code
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"bronze_dbnomics_{_safe_slug(df['series_spec'].iloc[0])}_{start}_{end}.parquet"
            manifest_path = out_path.with_suffix(".manifest.json")
            if out_path.exists() and not overwrite:
                results.append(DBnomicsBronzeResult(str(df["series_spec"].iloc[0]), "ok", str(out_path), str(manifest_path), len(df), "reused_existing"))
                continue
            df["frequency_inferred"] = [
                _normalize_frequency_token(freq, period)
                for freq, period in zip(df.get("frequency", pd.Series([None] * len(df))), df.get("period", pd.Series([None] * len(df))))
            ]
            df["dbnomics_published_at"] = df.apply(lambda r: _period_end_timestamp(r["timestamp"], r.get("frequency_inferred")), axis=1)
            df["dbnomics_available_at"] = df["dbnomics_published_at"]
            df.to_parquet(out_path, index=False)
            manifest = {
                "status": "ok",
                "source": "DBnomics",
                "storage_layer": "bronze",
                "series_spec": str(df["series_spec"].iloc[0]),
                "row_count": int(len(df)),
                "timestamp_min": str(df["timestamp"].min()),
                "timestamp_max": str(df["timestamp"].max()),
                "raw_path": str(raw_path),
                "output_path": str(out_path),
                "schema_version": "dbnomics_bronze_v3",
                "sprint": "86Y.6.3",
                "parser_fix": "series.docs[0].period/value",
                "pit_semantics": "published_at is period end; final available_at is computed frequency-aware in silver",
            }
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append(DBnomicsBronzeResult(str(df["series_spec"].iloc[0]), "ok", str(out_path), str(manifest_path), len(df)))
        except Exception as exc:
            results.append(DBnomicsBronzeResult(str(raw_path), "error", message=f"{type(exc).__name__}: {exc}"))
    return results


def build_dbnomics_silver(
    *,
    bronze_root: str | Path = "data_bronze_dbnomics",
    silver_root: str | Path = "data_silver_dbnomics",
    start: str,
    end: str,
    publication_lag: str = "1D",
    feature_prefix: str = "dbnomics_",
    overwrite: bool = False,
) -> DBnomicsSilverBuildResult:
    files = sorted(Path(bronze_root).rglob("bronze_dbnomics_*.parquet"))
    frames = []
    for p in files:
        df = pd.read_parquet(p)
        if df.empty:
            continue
        frames.append(df)
    out_root = Path(silver_root)
    out_root.mkdir(parents=True, exist_ok=True)
    out_path = out_root / f"silver_dbnomics_factors_{start}_{end}.parquet"
    manifest_path = out_path.with_suffix(".manifest.json")
    if out_path.exists() and not overwrite:
        try:
            old = pd.read_parquet(out_path)
            return DBnomicsSilverBuildResult("ok", str(out_path), str(manifest_path), len(old), len(old.columns), max(0, len(old.columns)-1), "reused_existing")
        except Exception:
            pass
    if not frames:
        return DBnomicsSilverBuildResult("empty", message="no_bronze_dbnomics_files")
    long = pd.concat(frames, ignore_index=True)
    long["timestamp"] = pd.to_datetime(long["timestamp"], utc=True, errors="coerce")
    long = long.dropna(subset=["timestamp", "value", "series_spec"])
    start_ts = pd.to_datetime(start, utc=True)
    end_ts = pd.to_datetime(end, utc=True)
    long = long[(long["timestamp"] >= start_ts - pd.Timedelta(days=730)) & (long["timestamp"] < end_ts)]
    if long.empty:
        return DBnomicsSilverBuildResult("empty", message="no_rows_after_window_filter")
    long["frequency_inferred"] = [
        _normalize_frequency_token(freq, period)
        for freq, period in zip(long.get("frequency", pd.Series([None] * len(long))), long.get("period", pd.Series([None] * len(long))))
    ]
    long["dbnomics_available_at"] = long.apply(
        lambda r: compute_dbnomics_available_at(r["timestamp"], r.get("frequency_inferred"), publication_lag),
        axis=1,
    )
    long = long.dropna(subset=["dbnomics_available_at"])
    long["feature_name"] = long["series_spec"].map(lambda s: feature_prefix + _safe_slug(str(s)).lower())
    wide = long.pivot_table(index="dbnomics_available_at", columns="feature_name", values="value", aggfunc="last").sort_index().reset_index()
    # keep timestamp-style alias for standalone inspection while merge uses dbnomics_available_at
    wide["timestamp"] = wide["dbnomics_available_at"]
    # Sprint 86Y.5A.5: do not include dbnomics_available_at again as a
    # feature column just because it starts with the default prefix "dbnomics_".
    # PyArrow rejects duplicate column names at parquet write time.
    feature_cols = [
        c for c in wide.columns
        if str(c).startswith(feature_prefix) and str(c) != "dbnomics_available_at"
    ]
    cols = ["timestamp", "dbnomics_available_at"] + feature_cols
    # Safety guard against any future duplicate aliases.
    seen = set()
    cols = [c for c in cols if not (c in seen or seen.add(c))]
    wide = wide[cols].drop_duplicates("dbnomics_available_at")
    wide.to_parquet(out_path, index=False)
    manifest = {
        "status": "ok",
        "source": "DBnomics",
        "storage_layer": "silver",
        "row_count": int(len(wide)),
        "column_count": int(len(wide.columns)),
        "series_count": int(len([c for c in wide.columns if str(c).startswith(feature_prefix)])),
        "output_path": str(out_path),
        "publication_lag": publication_lag,
        "schema_version": "dbnomics_silver_factors_v2",
        "sprint": "86Y.6.3",
        "pit_semantics": {
            "available_at": "frequency-aware: D date+lag; M month_end+30D; Q quarter_end+45D; A year_end+90D",
            "scalar_publication_lag": "kept for daily observations only",
            "merge": "backward_asof downstream"
        },
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return DBnomicsSilverBuildResult("ok", str(out_path), str(manifest_path), len(wide), len(wide.columns), manifest["series_count"])


def dbnomics_e2e(**kwargs: Any) -> dict[str, Any]:
    fetch = fetch_dbnomics_series(
        series=kwargs.get("series") or [],
        start=kwargs["start"],
        end=kwargs["end"],
        raw_root=kwargs.get("raw_root", "data_raw_dbnomics"),
        base_url=kwargs.get("base_url", DEFAULT_BASE_URL),
        timeout=float(kwargs.get("timeout", 30.0)),
        sleep_sec=float(kwargs.get("sleep_sec", 0.2)),
        overwrite=bool(kwargs.get("overwrite", False)),
    )
    bronze = dbnomics_raw_to_bronze(
        raw_root=kwargs.get("raw_root", "data_raw_dbnomics"),
        bronze_root=kwargs.get("bronze_root", "data_bronze_dbnomics"),
        start=kwargs["start"],
        end=kwargs["end"],
        overwrite=bool(kwargs.get("overwrite", False)),
    )
    silver = build_dbnomics_silver(
        bronze_root=kwargs.get("bronze_root", "data_bronze_dbnomics"),
        silver_root=kwargs.get("silver_root", "data_silver_dbnomics"),
        start=kwargs["start"],
        end=kwargs["end"],
        publication_lag=kwargs.get("publication_lag", "1D"),
        feature_prefix=kwargs.get("feature_prefix", "dbnomics_"),
        overwrite=bool(kwargs.get("overwrite", False)),
    )
    return {
        "status": "ok" if silver.status == "ok" and not any(x.status == "error" for x in fetch + bronze) else "partial",
        "command": "dbnomics-e2e",
        "fetch": [x.to_dict() for x in fetch],
        "bronze": [x.to_dict() for x in bronze],
        "silver": silver.to_dict(),
        "sprint": "86Y.6.3",
    }

# ---------- Sprint86Y.2.5: semantic ontology inspired by Sprint86A.2 ----------
THEME_KEYWORDS = {
    "liquidity": ["liquidity", "money", "monetary", "m0", "m1", "m2", "m3", "broad money", "central bank assets"],
    "credit": ["credit", "loan", "lending", "debt", "private sector", "household", "corporate"],
    "rates": ["rate", "policy rate", "interest", "yield", "short-term", "long-term"],
    "stress": ["spread", "stress", "risk", "banking", "debt service", "crisis"],
    "inflation": ["inflation", "cpi", "hicp", "consumer price", "prices"],
    "growth": ["gdp", "industrial production", "production", "confidence", "leading indicator"],
    "fx": ["exchange rate", "foreign exchange", "usd", "dollar", "reer"],
}

DEFAULT_THEMES = ["liquidity", "credit", "rates", "stress", "inflation", "growth", "fx"]
DEFAULT_PROVIDERS = ["BIS", "ECB", "IMF", "OECD", "WB", "FRED"]


def _api_base_from_series_base(base_url: str) -> str:
    b = str(base_url).rstrip("/")
    if b.endswith("/series"):
        return b[: -len("/series")]
    return b


def _dbnomics_api_json(path: str, *, base_url: str = DEFAULT_BASE_URL, timeout: float = 30.0, params: dict[str, Any] | None = None) -> dict[str, Any]:
    api_base = _api_base_from_series_base(base_url)
    url = api_base.rstrip("/") + "/" + path.lstrip("/")
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return _fetch_json(url, timeout=timeout)


def _nested_get(obj: Any, path: list[str], default: Any = None) -> Any:
    cur = obj
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def _extract_dataset_rows_from_payload(data: Any) -> list[dict[str, str]]:
    buckets: list[Any] = []
    if isinstance(data, dict):
        for val in (_nested_get(data, ["datasets", "docs"], None), data.get("datasets"), data.get("docs"), data.get("category_tree")):
            if val:
                buckets.append(val)
    elif isinstance(data, list):
        buckets.append(data)
    rows: list[dict[str, str]] = []
    def walk(x: Any) -> None:
        if isinstance(x, list):
            for item in x:
                walk(item)
        elif isinstance(x, dict):
            code = x.get("code") or x.get("dataset_code") or x.get("id")
            name = x.get("name") or x.get("dataset_name") or x.get("label") or ""
            if code:
                rows.append({"code": str(code), "name": str(name)})
            for k in ("children", "datasets", "docs"):
                if k in x:
                    walk(x[k])
    for b in buckets:
        walk(b)
    out, seen = [], set()
    for r in rows:
        if r["code"] not in seen:
            seen.add(r["code"]); out.append(r)
    return out


def _series_docs_from_payload(data: dict[str, Any]) -> list[dict[str, Any]]:
    docs = _nested_get(data, ["series", "docs"], []) or data.get("docs") or []
    return docs if isinstance(docs, list) else []


def _matches_themes(text: str, themes: list[str]) -> tuple[list[str], float]:
    t = str(text).lower()
    matched: list[str] = []
    for theme in themes:
        for kw in THEME_KEYWORDS.get(theme, []):
            if kw.lower() in t:
                matched.append(theme + ":" + kw)
                break
    score = min(1.0, len(set(m.split(":", 1)[0] for m in matched)) / 3.0)
    return sorted(set(matched)), round(score, 4)



def _quote_db_path(value: str) -> str:
    """Quote DBnomics path segments while keeping ':' because many dataset codes use it."""
    return urllib.parse.quote(str(value), safe=":")


def _official_extract_dataset_rows(data: Any) -> list[dict[str, str]]:
    """Official DBnomics v22 dataset parser inspired by Sprint 86A.1b."""
    candidates: list[Any] = []
    if isinstance(data, dict):
        datasets = data.get("datasets")
        if isinstance(datasets, dict):
            if isinstance(datasets.get("docs"), list):
                candidates.extend(datasets.get("docs") or [])
            for key, val in datasets.items():
                if key == "docs":
                    continue
                if isinstance(val, dict):
                    tmp = dict(val)
                    tmp.setdefault("code", str(key).split("/")[-1])
                    candidates.append(tmp)
        elif isinstance(datasets, list):
            candidates.extend(datasets)
        if isinstance(data.get("docs"), list):
            candidates.extend(data.get("docs") or [])
        # fallback category tree
        def walk(node: Any) -> None:
            if isinstance(node, list):
                for item in node:
                    walk(item)
            elif isinstance(node, dict):
                if node.get("code"):
                    candidates.append(node)
                for key in ("children", "children_list", "datasets", "nodes"):
                    if node.get(key):
                        walk(node[key])
        walk(data.get("category_tree") or [])
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for doc in candidates:
        if not isinstance(doc, dict):
            continue
        code = str(doc.get("code") or doc.get("dataset_code") or doc.get("id") or doc.get("slug") or "").strip()
        if "/" in code:
            code = code.split("/")[-1]
        name = str(doc.get("name") or doc.get("dataset_name") or doc.get("label") or doc.get("description") or "").strip()
        if code and code not in seen:
            seen.add(code)
            rows.append({"code": code, "name": name})
    return rows


def _official_series_docs(data: dict[str, Any]) -> list[dict[str, Any]]:
    docs = _nested_get(data, ["series", "docs"], None)
    if docs is None:
        docs = data.get("docs")
    if isinstance(docs, dict):
        return list(docs.values())
    return docs if isinstance(docs, list) else []


def _build_dbnomics_queries(themes: list[str], explicit_queries: str = "") -> list[str]:
    queries: list[str] = []
    for theme in themes:
        queries.extend(THEME_KEYWORDS.get(theme, [theme]))
    if explicit_queries:
        queries.extend([x.strip() for x in explicit_queries.split(",") if x.strip()])
    queries.extend(["M2", "M3", "broad money", "central bank", "balance sheet", "policy rate", "credit", "reserves", "exchange rate", "industrial production", "leading indicator"])
    out: list[str] = []
    for q in queries:
        q = str(q).strip()
        if q and q.lower() not in {x.lower() for x in out}:
            out.append(q)
    return out[:20]


def _infer_dbnomics_tier(score: float, provider: str) -> str:
    if provider.upper() in {"FRED", "ALFRED", "YFINANCE"}:
        return "reject_duplicate_source"
    if score >= 0.66:
        return "gold_candidate"
    if score >= 0.45:
        return "silver_candidate"
    if score >= 0.25:
        return "research_only"
    return "reject"


def discover_dbnomics_series(
    *,
    providers: list[str] | None = None,
    themes: list[str] | None = None,
    max_datasets_per_provider: int = 12,
    max_series_per_dataset: int = 20,
    output_root: str | Path = "dbnomics_discovery",
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 30.0,
    sleep_sec: float = 0.2,
    dataset_keywords: str = "",
    series_queries: str = "",
    exclude_providers: list[str] | None = None,
) -> dict[str, Any]:
    """Official DBnomics API discovery integrated from Sprint 86A.1b.

    Uses official /v22 endpoints:
    - /datasets/{provider}
    - /datasets/{provider}/{dataset}
    - /series/{provider}/{dataset}?q=...&limit=...

    This is discovery/validation only. It does not bulk-ingest and it does not
    auto-promote candidates into production without a controlled whitelist step.
    """
    providers = providers or DEFAULT_PROVIDERS
    themes = themes or DEFAULT_THEMES
    exclude = {p.upper() for p in (exclude_providers or ["FRED", "ALFRED", "YFINANCE"])}
    api_base = _api_base_from_series_base(base_url)
    output_root = Path(output_root)
    reports = output_root / "reports"
    config = output_root / "config"
    reports.mkdir(parents=True, exist_ok=True)
    config.mkdir(parents=True, exist_ok=True)

    keywords = _build_dbnomics_queries(themes, dataset_keywords)
    series_q = _build_dbnomics_queries(themes, series_queries)
    candidates: list[dict[str, Any]] = []
    dataset_rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for provider in providers:
        provider = str(provider).strip()
        if not provider:
            continue
        if provider.upper() in exclude:
            errors.append({"provider": provider, "stage": "provider", "status": "skipped", "reason": "excluded_provider_already_covered"})
            continue
        try:
            payload = _dbnomics_api_json(f"datasets/{_quote_db_path(provider)}", base_url=api_base, timeout=timeout)
            datasets_all = _official_extract_dataset_rows(payload)
            # fallback through provider detail/category tree if needed
            if not datasets_all:
                try:
                    detail = _dbnomics_api_json(f"providers/{_quote_db_path(provider)}", base_url=api_base, timeout=timeout)
                    datasets_all = _official_extract_dataset_rows(detail)
                except Exception:
                    pass
        except Exception as exc:
            errors.append({"provider": provider, "stage": "datasets", "error": f"{type(exc).__name__}: {exc}"})
            continue

        scored_ds: list[dict[str, Any]] = []
        for ds in datasets_all:
            dcode = str(ds.get("code", ""))
            dname = str(ds.get("name", ""))
            matched_ds, score_ds = _matches_themes(f"{provider} {dcode} {dname}", themes)
            # Include relevant datasets first; keep low score only if we still need coverage.
            if score_ds > 0:
                scored_ds.append({"provider": provider, "dataset": dcode, "name": dname, "semantic_score": score_ds, "matched": ",".join(matched_ds)})
        if not scored_ds:
            # conservative fallback: inspect first N datasets to avoid missing providers with sparse names
            for ds in datasets_all[:max_datasets_per_provider]:
                scored_ds.append({"provider": provider, "dataset": str(ds.get("code", "")), "name": str(ds.get("name", "")), "semantic_score": 0.0, "matched": "fallback_sample"})
        scored_ds = sorted(scored_ds, key=lambda x: float(x.get("semantic_score", 0)), reverse=True)[:max_datasets_per_provider]
        dataset_rows.extend(scored_ds)

        for ds in scored_ds:
            dcode = ds.get("dataset", "")
            if not dcode:
                continue
            # collect dimensions metadata if available
            dims_summary: dict[str, Any] = {}
            try:
                detail = _dbnomics_api_json(f"datasets/{_quote_db_path(provider)}/{_quote_db_path(dcode)}", base_url=api_base, timeout=timeout)
                doc = None
                docs = _nested_get(detail, ["datasets", "docs"], None)
                if isinstance(docs, list) and docs:
                    doc = docs[0]
                elif isinstance(docs, dict):
                    doc = docs
                elif isinstance(detail.get("datasets"), dict):
                    doc = next((v for v in detail["datasets"].values() if isinstance(v, dict)), None)
                if isinstance(doc, dict):
                    dims_summary = {
                        "dimensions_codes_order": doc.get("dimensions_codes_order"),
                        "dimensions_labels": doc.get("dimensions_labels"),
                    }
            except Exception as exc:
                errors.append({"provider": provider, "dataset": dcode, "stage": "dimensions", "error": f"{type(exc).__name__}: {exc}"})

            seen_series: set[str] = set()
            query_list = [x for x in (str(ds.get("matched", "")).replace("liquidity:", "").replace("credit:", "").split(",")) if x] + series_q
            for q in query_list[:10]:
                try:
                    params = {"limit": int(max_series_per_dataset), "observations": "false", "format": "json"}
                    if q:
                        params["q"] = q
                    sp = _dbnomics_api_json(f"series/{_quote_db_path(provider)}/{_quote_db_path(dcode)}", base_url=api_base, timeout=timeout, params=params)
                    docs = _official_series_docs(sp)
                except Exception as exc:
                    errors.append({"provider": provider, "dataset": dcode, "query": q, "stage": "series", "error": f"{type(exc).__name__}: {exc}"})
                    continue
                for doc in docs[:max_series_per_dataset]:
                    if not isinstance(doc, dict):
                        continue
                    code = str(doc.get("series_code") or doc.get("code") or doc.get("id") or "").strip()
                    if "/" in code:
                        code = code.split("/")[-1]
                    name = str(doc.get("series_name") or doc.get("name") or doc.get("title") or "").strip()
                    if not code or code in seen_series:
                        continue
                    seen_series.add(code)
                    spec = f"{provider}/{dcode}/{code}"
                    matched, score = _matches_themes(f"{provider} {dcode} {code} {name} {doc}", themes)
                    total = round(max(float(ds.get("semantic_score", 0)) * 0.55, score), 4)
                    tier = _infer_dbnomics_tier(total, provider)
                    candidates.append({
                        "series_spec": spec,
                        "provider": provider,
                        "dataset": dcode,
                        "series_code": code,
                        "series_name": name,
                        "semantic_score": total,
                        "tier": tier,
                        "query": q,
                        "matched_keywords": ",".join(matched),
                        "dimensions_summary": dims_summary,
                        "validated_identifier_format": True,
                        "production_ready": False,
                        "next_action": "run dbnomics-fetch on the candidate, verify non-empty observations and PIT policy before whitelist production",
                    })
                if sleep_sec > 0:
                    time.sleep(sleep_sec)

    candidates = sorted(candidates, key=lambda x: (float(x.get("semantic_score", 0)), x.get("series_spec", "")), reverse=True)
    pd.DataFrame(dataset_rows).to_csv(reports / "dbnomics_dataset_inventory.csv", index=False)
    pd.DataFrame(candidates).to_csv(reports / "dbnomics_official_api_series_candidates.csv", index=False)

    exploratory_whitelist = {
        "schema_version": "dbnomics_official_api_candidate_whitelist_v1",
        "created_at_utc": pd.Timestamp.utcnow().isoformat(),
        "policy": "candidate_only_not_production; promote manually after fetch validation",
        "excluded_providers": sorted(exclude),
        "themes": themes,
        "series": [c for c in candidates if c.get("tier") in {"gold_candidate", "silver_candidate"}][:100],
    }
    (config / "dbnomics_official_api_candidate_whitelist.json").write_text(json.dumps(exploratory_whitelist, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "status": "ok" if candidates else "empty",
        "candidate_count": len(candidates),
        "candidate_whitelist_count": len(exploratory_whitelist["series"]),
        "output_root": str(output_root),
        "api_base": api_base,
        "official_endpoints": ["/v22/datasets/{provider}", "/v22/datasets/{provider}/{dataset}", "/v22/series/{provider}/{dataset}", "/v22/series/{provider}/{dataset}/{series}?observations=true"],
        "reports": {
            "datasets_csv": str(reports / "dbnomics_dataset_inventory.csv"),
            "candidates_csv": str(reports / "dbnomics_official_api_series_candidates.csv"),
            "candidate_whitelist_json": str(config / "dbnomics_official_api_candidate_whitelist.json"),
        },
        "errors": errors[:100],
        "sprint": "86Y.2.7B_official_api_discovery_from_86A1b",
    }
    (output_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest

def load_dbnomics_series_from_whitelist(path: str | Path, tiers: list[str] | None = None, limit: int | None = None) -> list[str]:
    """Load a controlled DBnomics production whitelist.

    Sprint86Y.2.6: production must be driven by an explicit curated whitelist,
    not by semantic discovery. Discovery can still exist as an exploratory tool,
    but global production should pass --dbnomics-whitelist with this controlled
    file format. Rows can be disabled with enabled=false.
    """
    tiers = tiers or ["gold_candidate", "silver_candidate", "production"]
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data.get("series", []) if isinstance(data, dict) else []
    specs: list[str] = []
    for r in rows:
        if not isinstance(r, dict) or r.get("enabled", True) is False:
            continue
        spec = r.get("series_spec")
        tier = str(r.get("tier", "production"))
        if spec and tier in set(tiers):
            # Validate early so user mistakes fail before fetch.
            _parse_series_spec(str(spec))
            specs.append(str(spec))
    return specs[:limit] if limit else specs


def validate_dbnomics_whitelist(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data.get("series", []) if isinstance(data, dict) else []
    errors: list[dict[str, Any]] = []
    active: list[str] = []
    disabled = 0
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            errors.append({"index": i, "error": "row_not_object"})
            continue
        if r.get("enabled", True) is False:
            disabled += 1
            continue
        spec = r.get("series_spec")
        if not spec:
            errors.append({"index": i, "error": "missing_series_spec"})
            continue
        try:
            _parse_series_spec(str(spec))
            active.append(str(spec))
        except Exception as exc:
            errors.append({"index": i, "series_spec": spec, "error": str(exc)})
    return {
        "status": "ok" if not errors else "error",
        "path": str(path),
        "schema_version": data.get("schema_version") if isinstance(data, dict) else None,
        "active_series_count": len(active),
        "disabled_series_count": disabled,
        "active_series": active,
        "errors": errors,
        "policy": "controlled_whitelist_only_for_production; dbnomics-discover is exploratory",
        "sprint": "86Y.2.6",
    }
