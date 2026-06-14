from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable
from datetime import datetime, timezone


def _read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def _safe_int(v: Any, default: int = 0) -> int:
    try:
        if v is None:
            return default
        return int(v)
    except Exception:
        return default


def _date_tokens(start: str, end: str) -> list[str]:
    # monthly YYYY-MM tokens covering [start, end)
    s = datetime.fromisoformat(start[:10])
    e = datetime.fromisoformat(end[:10])
    out: list[str] = []
    y, m = s.year, s.month
    while (y, m) <= (e.year, e.month):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y += 1
            m = 1
    return out


def _manifest_row_count(path: Path) -> int:
    d = _read_json(path)
    for key in ("row_count", "rows", "record_count"):
        if key in d:
            return _safe_int(d.get(key))
    result = d.get("result") if isinstance(d.get("result"), dict) else {}
    for key in ("row_count", "rows", "record_count"):
        if key in result:
            return _safe_int(result.get(key))
    return 0


def _manifest_negative_age(path: Path) -> int | None:
    d = _read_json(path)
    candidates = [
        d.get("negative_age_count"),
        d.get("negative_age"),
        (d.get("qa") or {}).get("negative_age_count"),
        (d.get("coverage_report") or {}).get("negative_age_count"),
    ]
    result = d.get("result") if isinstance(d.get("result"), dict) else {}
    candidates += [result.get("negative_age_count"), result.get("negative_age")]
    vals = [_safe_int(x, -1) for x in candidates if x is not None]
    return vals[0] if vals else None


def _status(raw_count: int, bronze_count: int, silver_count: int, expected_silver: bool = False) -> str:
    if raw_count == bronze_count == silver_count == 0:
        return "ABSENT"
    if expected_silver and silver_count == 0:
        return "PARTIAL"
    if raw_count > 0 and bronze_count > 0 and (silver_count > 0 or not expected_silver):
        return "OK"
    return "PARTIAL"


def _rel(p: Path) -> str:
    return str(p).replace("\\", "/")


@dataclass
class SourceAudit:
    source: str
    status: str
    raw_files: int = 0
    raw_manifests: int = 0
    bronze_files: int = 0
    bronze_manifests: int = 0
    silver_files: int = 0
    silver_manifests: int = 0
    gold_files: int = 0
    gold_manifests: int = 0
    row_count_raw_manifest_sum: int = 0
    row_count_bronze_manifest_sum: int = 0
    row_count_silver_manifest_sum: int = 0
    negative_age_count_sum: int | None = None
    date_tokens_seen: list[str] | None = None
    granularities_seen: list[str] | None = None
    datasets_seen: list[str] | None = None
    sample_paths: list[str] | None = None
    warnings: list[str] | None = None


def _glob_count(root: Path, patterns: Iterable[str]) -> list[Path]:
    files: list[Path] = []
    for pat in patterns:
        files.extend(root.glob(pat))
    return sorted(set(files))


def _tokens_from_paths(paths: Iterable[Path]) -> list[str]:
    toks = set()
    for p in paths:
        name = p.name
        for part in name.replace("_", "-").split("-"):
            pass
        # robust: find YYYY-MM in whole path
        s = str(p)
        import re
        for m in re.finditer(r"(20\d{2})[-\\/](0[1-9]|1[0-2])|(20\d{2})-(0[1-9]|1[0-2])", s):
            if m.group(1):
                toks.add(f"{m.group(1)}-{m.group(2)}")
            else:
                toks.add(f"{m.group(3)}-{m.group(4)}")
    return sorted(toks)


def _granularities_from_paths(paths: Iterable[Path]) -> list[str]:
    known = {"1m","3m","5m","15m","30m","1h","4h","1d","day","hour","60"}
    out = set()
    for p in paths:
        parts = set(p.parts) | set(p.name.split("_"))
        out.update(parts & known)
    return sorted(out)


def _audit_source_generic(source: str, raw_root: Path, bronze_root: Path, silver_root: Path, gold_root: Path, symbol: str, interval: str, expected_silver: bool = False) -> SourceAudit:
    raw_patterns = [f"**/{source}/**/*.json", f"**/{source}/**/*.csv", f"**/{source}/**/*.zip"]
    bronze_patterns = [f"**/{source}/**/*.parquet"]
    raw_manifest_patterns = [f"**/{source}/**/*.manifest.json"]
    bronze_manifest_patterns = [f"**/{source}/**/*.manifest.json"]
    # generic source-specific Silver: by prefix/path/name
    silver_patterns = [f"**/*{source}*.parquet", f"**/{symbol}/{interval}/**/*{source}*.parquet"]
    silver_manifest_patterns = [f"**/*{source}*.manifest.json", f"**/{symbol}/{interval}/**/*{source}*.manifest.json"]
    gold_patterns = [f"**/*{source}*.parquet"]
    gold_manifest_patterns = [f"**/*{source}*.manifest.json"]

    raw_files = _glob_count(raw_root, raw_patterns)
    bronze_files = _glob_count(bronze_root, bronze_patterns)
    raw_m = _glob_count(raw_root, raw_manifest_patterns)
    bronze_m = _glob_count(bronze_root, bronze_manifest_patterns)
    silver_files = _glob_count(silver_root, silver_patterns)
    silver_m = _glob_count(silver_root, silver_manifest_patterns)
    gold_files = _glob_count(gold_root, gold_patterns)
    gold_m = _glob_count(gold_root, gold_manifest_patterns)

    negs = [_manifest_negative_age(p) for p in silver_m]
    negs2 = [n for n in negs if n is not None]
    warnings: list[str] = []
    if expected_silver and not silver_files:
        warnings.append("Silver attendu mais absent pour cette source")
    if bronze_files and not bronze_m:
        warnings.append("Bronze Parquet présent sans manifest détecté")
    if raw_files and not raw_m:
        warnings.append("RAW présent sans manifest détecté")

    all_paths = raw_files + bronze_files + silver_files + gold_files
    return SourceAudit(
        source=source,
        status=_status(len(raw_files), len(bronze_files), len(silver_files), expected_silver=expected_silver),
        raw_files=len(raw_files), raw_manifests=len(raw_m),
        bronze_files=len(bronze_files), bronze_manifests=len(bronze_m),
        silver_files=len(silver_files), silver_manifests=len(silver_m),
        gold_files=len(gold_files), gold_manifests=len(gold_m),
        row_count_raw_manifest_sum=sum(_manifest_row_count(p) for p in raw_m),
        row_count_bronze_manifest_sum=sum(_manifest_row_count(p) for p in bronze_m),
        row_count_silver_manifest_sum=sum(_manifest_row_count(p) for p in silver_m),
        negative_age_count_sum=sum(negs2) if negs2 else None,
        date_tokens_seen=_tokens_from_paths(all_paths),
        granularities_seen=_granularities_from_paths(all_paths),
        datasets_seen=None,
        sample_paths=[_rel(p) for p in (raw_files + bronze_files + silver_files + gold_files)[:8]],
        warnings=warnings,
    )


def _audit_binance(raw_root: Path, bronze_root: Path, silver_root: Path, gold_root: Path, symbol: str, interval: str) -> SourceAudit:
    raw_files = sorted(raw_root.glob(f"**/{symbol}/**/*"))
    raw_files = [p for p in raw_files if p.is_file() and p.suffix.lower() in {".zip", ".csv"}]
    bronze_files = sorted(bronze_root.glob(f"**/{symbol}/**/*.parquet"))
    bronze_m = sorted(bronze_root.glob(f"**/{symbol}/**/*.manifest.json"))
    silver_files = sorted(silver_root.glob(f"**/{symbol}/{interval}/**/silver_merged_{symbol}_{interval}_*.parquet"))
    silver_m = sorted(silver_root.glob(f"**/{symbol}/{interval}/**/silver_merged_{symbol}_{interval}_*.manifest.json"))
    datasets = sorted({p.parts[-5] for p in bronze_files if len(p.parts) >= 5})[:50]
    negs = [_manifest_negative_age(p) for p in silver_m]
    negs2 = [n for n in negs if n is not None]
    warnings = []
    if not silver_files:
        warnings.append("Silver Binance de base absent")
    return SourceAudit(
        source="binance",
        status=_status(len(raw_files), len(bronze_files), len(silver_files), expected_silver=True),
        raw_files=len(raw_files), raw_manifests=len(sorted(raw_root.glob(f"**/{symbol}/**/*.manifest.json"))),
        bronze_files=len(bronze_files), bronze_manifests=len(bronze_m),
        silver_files=len(silver_files), silver_manifests=len(silver_m),
        gold_files=0, gold_manifests=0,
        row_count_bronze_manifest_sum=sum(_manifest_row_count(p) for p in bronze_m),
        row_count_silver_manifest_sum=sum(_manifest_row_count(p) for p in silver_m),
        negative_age_count_sum=sum(negs2) if negs2 else None,
        date_tokens_seen=_tokens_from_paths(raw_files + bronze_files + silver_files),
        granularities_seen=_granularities_from_paths(raw_files + bronze_files + silver_files),
        datasets_seen=datasets,
        sample_paths=[_rel(p) for p in (silver_files + bronze_files + raw_files)[:8]],
        warnings=warnings,
    )


def run_collection_coverage_audit(
    *,
    symbol: str = "BTCUSDT",
    interval: str = "1h",
    start: str,
    end: str,
    raw_root: str | Path = "data_raw",
    bronze_root: str | Path = "data_bronze",
    silver_root: str | Path = "data_silver",
    gold_root: str | Path = "data_gold",
    sources: list[str] | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    raw = Path(raw_root)
    bronze = Path(bronze_root)
    silver = Path(silver_root)
    gold = Path(gold_root)
    wanted = sources or ["binance", "dune", "deribit", "bybit", "okx", "yfinance", "fred", "alfred", "defillama"]
    audits: list[SourceAudit] = []
    for src in wanted:
        if src == "binance":
            audits.append(_audit_binance(raw, bronze, silver, gold, symbol, interval))
        elif src == "dune":
            audits.append(_audit_source_generic("dune", raw, bronze, silver, gold, symbol, interval, expected_silver=True))
        elif src in {"fred", "alfred"}:
            audits.append(_audit_source_generic(src.upper() if src == "alfred" else "fred", raw, bronze, silver, gold, symbol, interval, expected_silver=False))
        else:
            audits.append(_audit_source_generic(src, raw, bronze, silver, gold, symbol, interval, expected_silver=False))

    payload = {
        "status": "ok",
        "audit_version": "collection_coverage_v1_sprint85B",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "symbol": symbol,
        "interval": interval,
        "start": start,
        "end": end,
        "expected_date_tokens": _date_tokens(start, end),
        "roots": {"raw_root": str(raw), "bronze_root": str(bronze), "silver_root": str(silver), "gold_root": str(gold)},
        "sources": [asdict(a) for a in audits],
        "summary": {
            "ok": sum(1 for a in audits if a.status == "OK"),
            "partial": sum(1 for a in audits if a.status == "PARTIAL"),
            "absent": sum(1 for a in audits if a.status == "ABSENT"),
            "source_count": len(audits),
        },
    }
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return payload
