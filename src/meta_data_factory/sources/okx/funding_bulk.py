from __future__ import annotations

import calendar
import hashlib
import json
import os
import re
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
import requests

from meta_data_factory.governance.source_capabilities import build_capability_manifest_block
from meta_data_factory.sources.okx.adapter import OKX_BASE_URL, OKXError

ENDPOINT = "/api/v5/public/market-data-history"
FUNDING_MODULE = 3
FUNDING_MODULE_NAME = "FundingRate"


@dataclass(frozen=True)
class OKXFundingBulkFile:
    inst_family: str
    inst_type: str
    month: str
    filename: str | None
    url: str | None
    size_mb: float | None
    status: str
    raw_response_path: str
    zip_path: str | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


@dataclass(frozen=True)
class OKXFundingBulkBronzeResult:
    output_path: str
    manifest_path: str
    row_count: int
    column_count: int
    timestamp_min: str | None
    timestamp_max: str | None
    qa_status: str
    reused: bool = False

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True, default=str)
    os.replace(tmp, path)


def _atomic_write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp.parquet")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def _sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def month_to_range(month: str) -> tuple[str, str, int, int]:
    token = str(month).replace("-", "")[:6]
    if not re.fullmatch(r"\d{6}", token):
        raise OKXError(f"Mois OKX invalide: {month}. Format attendu YYYYMM ou YYYY-MM.")
    year = int(token[:4])
    mon = int(token[4:6])
    start = pd.Timestamp(year=year, month=mon, day=1, tz="UTC")
    if mon == 12:
        end = pd.Timestamp(year=year + 1, month=1, day=1, tz="UTC")
    else:
        end = pd.Timestamp(year=year, month=mon + 1, day=1, tz="UTC")
    return start.date().isoformat(), end.date().isoformat(), int(start.timestamp() * 1000), int(end.timestamp() * 1000)


def _safe_float(x: Any) -> float | None:
    try:
        if x is None or x == "":
            return None
        return float(x)
    except Exception:
        return None


def _raw_dir(raw_root: str | Path, inst_type: str, inst_family: str, month: str) -> Path:
    token = str(month).replace("-", "")[:6]
    return Path(raw_root) / "okx" / "funding_bulk_zip" / inst_type.upper() / inst_family.upper() / token


def _portal_get(
    session: requests.Session,
    *,
    inst_family: str,
    inst_type: str,
    month: str,
    date_aggr_type: str,
    timeout: float,
) -> tuple[dict[str, Any], Path | None]:
    _, _, begin, end = month_to_range(month)
    params = {
        "module": str(FUNDING_MODULE),
        "instType": inst_type.upper(),
        "instFamilyList": inst_family.upper(),
        "dateAggrType": date_aggr_type,
        "begin": str(begin),
        "end": str(end),
    }
    response = session.get(f"{OKX_BASE_URL}{ENDPOINT}", params=params, timeout=timeout, headers={"User-Agent": "meta-data-factory/okx-funding-bulk-75B"})
    final_url = response.url
    try:
        payload = response.json()
    except Exception as exc:
        raise OKXError(f"OKX market-data-history non JSON status={response.status_code} text={response.text[:300]}") from exc
    raw = {
        "source": "okx",
        "dataset": "funding_bulk_zip",
        "endpoint": ENDPOINT,
        "params": params,
        "status_code": response.status_code,
        "final_url": final_url,
        "response": payload,
        "fetched_at": _utc_now_iso(),
        "sprint": "75B.0_okx_funding_bulk_collector",
    }
    if response.status_code != 200:
        raise OKXError(f"OKX market-data-history HTTP {response.status_code}: {payload}")
    return raw, None


def _extract_file_records(raw_payload: dict[str, Any]) -> list[dict[str, Any]]:
    js = raw_payload.get("response", {})
    if str(js.get("code")) != "0":
        return []
    records: list[dict[str, Any]] = []
    for data_item in js.get("data", []) or []:
        for detail in data_item.get("details", []) or []:
            for file_info in detail.get("groupDetails", []) or []:
                records.append(file_info)
    return records


def fetch_okx_funding_bulk(
    *,
    inst_families: list[str],
    months: list[str],
    inst_type: str = "SWAP",
    date_aggr_type: str = "monthly",
    raw_root: str | Path = "data_raw",
    download: bool = True,
    overwrite: bool = False,
    timeout: float = 60.0,
    sleep_sec: float = 0.25,
    max_downloads: int | None = None,
) -> list[OKXFundingBulkFile]:
    """Discover and optionally download official OKX funding ZIP archives.

    The endpoint is the public OKX historical market-data portal:
    /api/v5/public/market-data-history, module=3.
    """
    results: list[OKXFundingBulkFile] = []
    downloads_done = 0
    with requests.Session() as session:
        for inst_family in inst_families:
            fam = inst_family.upper()
            for month in months:
                token = str(month).replace("-", "")[:6]
                out_dir = _raw_dir(raw_root, inst_type, fam, token)
                raw_path = out_dir / "response.json"
                if raw_path.exists() and not overwrite:
                    raw_payload = json.loads(raw_path.read_text(encoding="utf-8"))
                else:
                    raw_payload, _ = _portal_get(session, inst_family=fam, inst_type=inst_type, month=token, date_aggr_type=date_aggr_type, timeout=timeout)
                    _atomic_write_json(raw_path, raw_payload)

                file_records = _extract_file_records(raw_payload)
                if not file_records:
                    results.append(OKXFundingBulkFile(fam, inst_type.upper(), token, None, None, None, "empty", str(raw_path), None, None))
                    continue

                for file_info in file_records:
                    filename = file_info.get("filename")
                    url = file_info.get("url")
                    size_mb = _safe_float(file_info.get("sizeMB"))
                    zip_path: Path | None = out_dir / (filename or f"{fam}-fundingrates-{token}.zip")
                    status = "discovered"
                    error = None
                    if download and url:
                        if max_downloads is not None and downloads_done >= int(max_downloads):
                            status = "skipped_max_downloads"
                        elif zip_path.exists() and zip_path.stat().st_size > 0 and not overwrite:
                            status = "reused"
                        else:
                            try:
                                out_dir.mkdir(parents=True, exist_ok=True)
                                with session.get(url, stream=True, timeout=max(timeout, 180.0), headers={"User-Agent": "meta-data-factory/okx-funding-bulk-75B"}) as r:
                                    r.raise_for_status()
                                    tmp = zip_path.with_suffix(zip_path.suffix + ".tmp")
                                    with tmp.open("wb") as f:
                                        for chunk in r.iter_content(chunk_size=1024 * 512):
                                            if chunk:
                                                f.write(chunk)
                                    os.replace(tmp, zip_path)
                                status = "downloaded"
                                downloads_done += 1
                            except Exception as exc:
                                status = "download_error"
                                error = str(exc)
                    results.append(OKXFundingBulkFile(fam, inst_type.upper(), token, filename, url, size_mb, status, str(raw_path), str(zip_path) if zip_path else None, error))
                if sleep_sec > 0:
                    time.sleep(float(sleep_sec))
    return results


def _normalize_column_name(col: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(col).strip().lower())


def _find_col(columns: Iterable[Any], candidates: list[str]) -> Any | None:
    norm = {_normalize_column_name(c): c for c in columns}
    for c in candidates:
        key = _normalize_column_name(c)
        if key in norm:
            return norm[key]
    return None


def _read_csv_from_zip(zip_path: Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if not n.endswith("/") and not n.startswith("__MACOSX")]
        for name in names:
            if not name.lower().endswith((".csv", ".txt")):
                continue
            with z.open(name) as f:
                try:
                    df = pd.read_csv(f)
                except Exception:
                    f.seek(0)
                    df = pd.read_csv(f, header=None)
            if not df.empty:
                df["okx_bulk_member_name"] = name
                frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _infer_inst_from_zip(zip_path: Path) -> tuple[str, str]:
    # Example: BTC-USDT-SWAP-fundingrates-2024-05.zip
    name = zip_path.name.upper()
    m = re.match(r"([A-Z0-9]+-[A-Z0-9]+)-([A-Z]+)-", name)
    if m:
        inst_family = m.group(1)
        inst_id = f"{inst_family}-{m.group(2)}"
        return inst_family, inst_id
    parts = name.split("-")
    if len(parts) >= 2:
        return f"{parts[0]}-{parts[1]}", f"{parts[0]}-{parts[1]}-SWAP"
    return "UNKNOWN-USDT", "UNKNOWN-USDT-SWAP"


def _standardize_funding_df(raw_df: pd.DataFrame, *, zip_path: Path, settlement_lag: str) -> pd.DataFrame:
    if raw_df.empty:
        return pd.DataFrame()

    df = raw_df.copy()
    ts_col = _find_col(df.columns, ["fundingTime", "funding_time", "timestamp", "time", "ts", "date", "datetime"])
    rate_col = _find_col(df.columns, ["fundingRate", "funding_rate", "rate"])
    realized_col = _find_col(df.columns, ["realizedRate", "realized_rate"])
    inst_col = _find_col(df.columns, ["instId", "instrument", "instrument_id", "symbol"])
    inst_type_col = _find_col(df.columns, ["instType", "instrument_type"])

    # Headerless fallback: OKX funding files observed by the audit are CSV-like.
    # If no named timestamp/rate columns exist, assume first two columns are
    # timestamp and funding rate, then keep the manifest explicit.
    if ts_col is None and len(df.columns) >= 1:
        ts_col = df.columns[0]
    if rate_col is None and len(df.columns) >= 2:
        rate_col = df.columns[1]

    inst_family, inferred_inst_id = _infer_inst_from_zip(zip_path)

    out = pd.DataFrame()
    if ts_col is not None:
        ts_raw = df[ts_col]
        ts_num = pd.to_numeric(ts_raw, errors="coerce")
        if ts_num.notna().mean() > 0.5:
            # ms timestamps are expected; seconds fallback if values are small.
            unit = "s" if ts_num.dropna().median() < 10_000_000_000 else "ms"
            out["okx_source_timestamp"] = pd.to_datetime(ts_num, unit=unit, utc=True, errors="coerce")
            out["fundingTime"] = (out["okx_source_timestamp"].astype("int64") // 1_000_000).where(out["okx_source_timestamp"].notna(), pd.NA).astype("Int64")
        else:
            out["okx_source_timestamp"] = pd.to_datetime(ts_raw, utc=True, errors="coerce")
            out["fundingTime"] = (out["okx_source_timestamp"].astype("int64") // 1_000_000).where(out["okx_source_timestamp"].notna(), pd.NA).astype("Int64")
    else:
        out["okx_source_timestamp"] = pd.NaT
        out["fundingTime"] = pd.Series(dtype="Int64")

    out["fundingRate"] = pd.to_numeric(df[rate_col], errors="coerce") if rate_col is not None else pd.NA
    out["realizedRate"] = pd.to_numeric(df[realized_col], errors="coerce") if realized_col is not None else out["fundingRate"]
    out["instId"] = df[inst_col].astype(str) if inst_col is not None else inferred_inst_id
    out["instType"] = df[inst_type_col].astype(str) if inst_type_col is not None else "SWAP"
    out["formulaType"] = None
    out["method"] = "bulk_market_data_history"
    out["okx_source_timestamp"] = pd.to_datetime(out["okx_source_timestamp"], utc=True, errors="coerce")
    out["okx_available_at"] = out["okx_source_timestamp"] + pd.Timedelta(settlement_lag)
    out["okx_fetched_at"] = pd.Timestamp.now(tz="UTC")
    out["okx_period"] = None
    out["okx_dataset"] = "funding_rate_history"
    out["okx_key_type"] = "instId"
    out["okx_key_value"] = inferred_inst_id
    out["okx_mode"] = "bulk_zip"
    out["okx_source"] = "okx"
    out["okx_bulk_zip_path"] = str(zip_path)
    if "okx_bulk_member_name" in df.columns:
        out["okx_bulk_member_name"] = df["okx_bulk_member_name"].astype(str)
    out = out.dropna(subset=["okx_source_timestamp", "fundingRate"]).drop_duplicates(subset=["okx_source_timestamp", "instId"], keep="last")
    return out.sort_values("okx_source_timestamp").reset_index(drop=True)


def _bronze_path(bronze_root: str | Path, inst_id: str, start: str, end: str) -> Path:
    safe = inst_id.replace("/", "_").replace("\\", "_")
    return (
        Path(bronze_root)
        / "okx"
        / "funding_rate_history"
        / "instId"
        / safe
        / "none"
        / f"okx_funding_rate_history_instId_{safe}_none_bulk_zip_{start}_{end}.parquet"
    )


def write_okx_funding_bulk_bronze(
    zip_paths: list[str | Path],
    *,
    bronze_root: str | Path = "data_bronze",
    overwrite: bool = False,
    settlement_lag: str = "1h",
    fail_on_qa_error: bool = True,
) -> list[OKXFundingBulkBronzeResult]:
    results: list[OKXFundingBulkBronzeResult] = []
    for zp in zip_paths:
        zip_path = Path(zp)
        if not zip_path.exists():
            raise FileNotFoundError(zip_path)
        raw_df = _read_csv_from_zip(zip_path)
        df = _standardize_funding_df(raw_df, zip_path=zip_path, settlement_lag=settlement_lag)
        _, inferred_inst_id = _infer_inst_from_zip(zip_path)
        inst_id = str(df["instId"].dropna().iloc[0]) if not df.empty and "instId" in df.columns and df["instId"].notna().any() else inferred_inst_id
        if not df.empty:
            start = pd.to_datetime(df["okx_source_timestamp"], utc=True).min().date().isoformat()
            end = (pd.to_datetime(df["okx_source_timestamp"], utc=True).max() + pd.Timedelta(days=1)).date().isoformat()
        else:
            m = re.search(r"(\d{4})[-_]?(\d{2})", zip_path.name)
            token = f"{m.group(1)}{m.group(2)}" if m else "197001"
            start, end, _, _ = month_to_range(token)
        out = _bronze_path(bronze_root, inst_id, start, end)
        manifest = out.with_suffix(".manifest.json")
        if out.exists() and manifest.exists() and not overwrite:
            man = json.loads(manifest.read_text(encoding="utf-8"))
            results.append(OKXFundingBulkBronzeResult(str(out), str(manifest), int(man.get("row_count", 0)), int(man.get("column_count", 0)), man.get("timestamp_min"), man.get("timestamp_max"), man.get("qa_status", "unknown"), True))
            continue

        qa = "passed"
        if df.empty or pd.to_datetime(df["okx_source_timestamp"], utc=True, errors="coerce").isna().all():
            qa = "empty" if df.empty else "failed"
        if qa == "failed" and fail_on_qa_error:
            raise OKXError(f"QA failed for OKX funding bulk zip: {zip_path}")

        _atomic_write_parquet(df, out)
        ts = pd.to_datetime(df["okx_source_timestamp"], utc=True, errors="coerce") if not df.empty else pd.Series(dtype="datetime64[ns, UTC]")
        manifest_payload = {
            "source": "okx",
            "dataset": "funding_rate_history",
            "raw_dataset": "funding_bulk_zip",
            "endpoint": ENDPOINT,
            "module": FUNDING_MODULE,
            "module_name": FUNDING_MODULE_NAME,
            "storage_layer": "bronze",
            "schema_version": "okx_funding_bulk_bronze_v1",
            "sprint": "75B.0_okx_funding_bulk_collector",
            "zip_path": str(zip_path),
            "zip_sha256": _sha256_file(zip_path),
            "output_path": str(out),
            "row_count": int(len(df)),
            "column_count": int(len(df.columns)),
            "columns": list(df.columns),
            "timestamp_min": str(ts.min()) if not ts.empty else None,
            "timestamp_max": str(ts.max()) if not ts.empty else None,
            "qa_status": qa,
            "pit_semantics": {
                "source_timestamp": "fundingTime",
                "available_at": f"fundingTime + settlement_lag({settlement_lag})",
                "merge_policy": "backward_asof_only_in_okx_silver_merge",
                "safe_for_historical_backfill": True,
            },
            "history_governance": {
                "source_family": "okx_public_market_data_history",
                "history_mode": "official_bulk_zip",
                "endpoint": ENDPOINT,
                "module": FUNDING_MODULE,
                "supports_true_range": True,
                "supports_incremental_append": True,
                "data_quality_tier": "tier_1_public_official_bulk",
                "expected_frequency": "8h",
            },
            "capability": build_capability_manifest_block("okx", ["funding_rate_history"]),
            "created_at": _utc_now_iso(),
        }
        _atomic_write_json(manifest, manifest_payload)
        results.append(OKXFundingBulkBronzeResult(str(out), str(manifest), int(len(df)), int(len(df.columns)), manifest_payload["timestamp_min"], manifest_payload["timestamp_max"], qa, False))
    return results


def run_okx_funding_bulk_e2e(
    *,
    inst_families: list[str],
    months: list[str],
    inst_type: str = "SWAP",
    raw_root: str | Path = "data_raw",
    bronze_root: str | Path = "data_bronze",
    overwrite: bool = False,
    timeout: float = 60.0,
    sleep_sec: float = 0.25,
    settlement_lag: str = "1h",
    max_downloads: int | None = None,
) -> dict[str, Any]:
    fetched = fetch_okx_funding_bulk(
        inst_families=inst_families,
        months=months,
        inst_type=inst_type,
        raw_root=raw_root,
        download=True,
        overwrite=overwrite,
        timeout=timeout,
        sleep_sec=sleep_sec,
        max_downloads=max_downloads,
    )
    zip_paths = [r.zip_path for r in fetched if r.zip_path and Path(r.zip_path).exists()]
    bronze = write_okx_funding_bulk_bronze(zip_paths, bronze_root=bronze_root, overwrite=overwrite, settlement_lag=settlement_lag) if zip_paths else []
    status = "ok" if bronze else "ok_no_bronze"
    return {
        "status": status,
        "source": "okx",
        "sprint": "75B.0_okx_funding_bulk_collector",
        "inst_families": [x.upper() for x in inst_families],
        "months": [str(m).replace("-", "")[:6] for m in months],
        "fetched": [r.to_dict() for r in fetched],
        "bronze": [r.to_dict() for r in bronze],
    }
