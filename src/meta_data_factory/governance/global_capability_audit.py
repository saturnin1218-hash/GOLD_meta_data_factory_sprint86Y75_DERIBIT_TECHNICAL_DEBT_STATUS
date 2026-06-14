from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from meta_data_factory.governance.source_capabilities import (
    DEFAULT_CAPABILITY_PATH,
    RESERVED_CAPABILITY_KEYS,
    _is_bad_for_ml,
    _is_non_pit_safe,
    _is_snapshot_only,
    load_source_capabilities,
)


@dataclass
class GlobalCapabilityAuditResult:
    status: str
    config_path: str
    source_count: int
    dataset_count: int
    warning_count: int
    governance_score: float
    summary: dict[str, Any]
    sources: dict[str, Any]
    warnings: list[dict[str, Any]]
    non_ml_safe: list[str]
    snapshot_only: list[str]
    non_pit_safe: list[str]
    historical_limited: list[str]
    high_operational_cost: list[str]
    specialized_datasets: list[str]
    realtime_only: list[str]
    microstructure_datasets: list[str]
    score_breakdown: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "config_path": self.config_path,
            "source_count": self.source_count,
            "dataset_count": self.dataset_count,
            "warning_count": self.warning_count,
            "governance_score": self.governance_score,
            "summary": self.summary,
            "sources": self.sources,
            "warnings": self.warnings,
            # Canonical global lists (legacy/public keys kept stable)
            "non_ml_safe": self.non_ml_safe,
            "snapshot_only": self.snapshot_only,
            "non_pit_safe": self.non_pit_safe,
            "historical_limited": self.historical_limited,
            "high_operational_cost": self.high_operational_cost,
            "specialized_datasets": self.specialized_datasets,
            "realtime_only": self.realtime_only,
            "microstructure_datasets": self.microstructure_datasets,
            # Sprint 85E.3: explicit JSON aliases aligned with Markdown wording
            # and source-level field names. These aliases avoid KeyError in
            # downstream checks while preserving backward compatibility.
            "excluded_from_gold": self.non_ml_safe,
            "excluded_from_ml": self.non_ml_safe,
            "snapshot_only_datasets": self.snapshot_only,
            "non_pit_safe_datasets": self.non_pit_safe,
            "historical_limited_or_unknown_datasets": self.historical_limited,
            "historical_limited_datasets": self.historical_limited,
            "high_operational_cost_datasets": self.high_operational_cost,
            "realtime_only_datasets": self.realtime_only,
            "score_breakdown": self.score_breakdown,
        }


def _truthy_true(value: Any) -> bool:
    return value is True or str(value).lower() == "true"


def _legacy_historical_depth(cap: dict[str, Any]) -> str:
    return str(cap.get("historical_depth", cap.get("historical_integrity", "unknown"))).lower()


def _historical_integrity(cap: dict[str, Any]) -> str:
    return str(cap.get("historical_integrity", cap.get("historical_depth", "unknown"))).lower()


def _pit_integrity(cap: dict[str, Any]) -> Any:
    return cap.get("pit_integrity", cap.get("pit_safe", "partial"))


def _gold_policy(cap: dict[str, Any]) -> str:
    return str(cap.get("gold_policy", "optional")).lower()


def _ml_scope(cap: dict[str, Any]) -> str:
    return str(cap.get("ml_scope", "research")).lower()


def _data_quality(cap: dict[str, Any]) -> str:
    return str(cap.get("data_quality", "unknown")).lower()


def _operational_cost(cap: dict[str, Any]) -> str:
    return str(cap.get("operational_cost", "unknown")).lower()


def _is_limited_history(cap: dict[str, Any]) -> bool:
    hist = _historical_integrity(cap)
    if hist in {"full", "good"}:
        return False
    return _legacy_historical_depth(cap) not in {"full", "good"}


def _is_ml_safe_refined(cap: dict[str, Any]) -> bool:
    if _gold_policy(cap) in {"excluded"}:
        return False
    # Specialized microstructure is ML-safe in a specialized profile, not Gold-core default.
    if _gold_policy(cap) in {"specialized", "core_default", "optional"}:
        if _is_snapshot_only(cap) or _is_non_pit_safe(cap):
            return False
        if _historical_integrity(cap) in {"none", "snapshot_only", "unknown"}:
            return False
        if str(cap.get("recommended_for_ml", "true")).lower() in {"false", "0", "no"}:
            return False
        return True
    return not _is_bad_for_ml(cap)


def _is_high_cost(cap: dict[str, Any]) -> bool:
    return _operational_cost(cap) in {"high", "very_high", "extreme"}


def _warning_for(source: str, dataset: str, cap: dict[str, Any]) -> dict[str, Any] | None:
    # Warnings are reserved for datasets excluded/unsafe/unknown, not for high-quality specialized microstructure.
    if _gold_policy(cap) == "specialized" and _data_quality(cap) in {"excellent", "good"}:
        return None
    if _is_ml_safe_refined(cap) and _gold_policy(cap) != "research":
        return None
    if _gold_policy(cap) == "research" or _ml_scope(cap) == "research":
        return {
            "type": "DATASET_CAPABILITY_WARNING",
            "source": source,
            "dataset": dataset,
            "data_quality": cap.get("data_quality"),
            "historical_integrity": cap.get("historical_integrity"),
            "pit_integrity": cap.get("pit_integrity"),
            "operational_cost": cap.get("operational_cost"),
            "ml_scope": cap.get("ml_scope"),
            "gold_policy": cap.get("gold_policy"),
            "recommended_for_ml": cap.get("recommended_for_ml"),
            "notes": cap.get("notes"),
        }
    if _is_bad_for_ml(cap) or _gold_policy(cap) == "excluded":
        return {
            "type": "DATASET_CAPABILITY_WARNING",
            "source": source,
            "dataset": dataset,
            "data_quality": cap.get("data_quality"),
            "historical_integrity": cap.get("historical_integrity"),
            "pit_integrity": cap.get("pit_integrity"),
            "operational_cost": cap.get("operational_cost"),
            "ml_scope": cap.get("ml_scope"),
            "gold_policy": cap.get("gold_policy"),
            "historical_depth": cap.get("historical_depth"),
            "snapshot_only": cap.get("snapshot_only"),
            "pit_safe": cap.get("pit_safe"),
            "recommended_for_ml": cap.get("recommended_for_ml"),
            "recommended_for_regimes": cap.get("recommended_for_regimes"),
            "notes": cap.get("notes"),
        }
    return None


def _score_breakdown(totals: dict[str, int], dataset_count: int) -> tuple[float, dict[str, Any]]:
    if not dataset_count:
        return 0.0, {}
    quality_ratio = totals["quality_good_or_excellent"] / dataset_count
    ml_core_ratio = totals["ml_core_or_optional"] / dataset_count
    pit_ratio = 1 - (totals["non_pit_safe"] / dataset_count)
    historical_ratio = 1 - (totals["historical_limited_or_unknown"] / dataset_count)
    # high cost is not a quality penalty, but an infra-complexity score.
    infra_complexity_score = round(100 * (1 - min(1.0, totals["high_operational_cost"] / dataset_count)), 2)
    microstructure_score = round(100 * (totals["microstructure"] / dataset_count), 2)
    realtime_score = round(100 * (totals["realtime_safe"] / dataset_count), 2)
    quality_score = round(100 * quality_ratio, 2)
    ml_core_score = round(100 * ml_core_ratio, 2)
    pit_score = round(100 * pit_ratio, 2)
    historical_score = round(100 * historical_ratio, 2)
    warning_penalty = min(15.0, totals["warning_count"] * 1.5)
    score = (0.30 * quality_score + 0.25 * ml_core_score + 0.25 * pit_score + 0.20 * historical_score) - warning_penalty
    score = round(max(0.0, min(100.0, score)), 2)
    return score, {
        "quality_score": quality_score,
        "ml_core_score": ml_core_score,
        "pit_score": pit_score,
        "historical_score": historical_score,
        "infra_complexity_score": infra_complexity_score,
        "microstructure_score": microstructure_score,
        "realtime_score": realtime_score,
        "warning_penalty": warning_penalty,
        "formula": "0.30*quality + 0.25*ml_core + 0.25*pit + 0.20*historical - warning_penalty",
    }


def build_global_capability_audit(
    *,
    config_path: str | Path = DEFAULT_CAPABILITY_PATH,
    sources: list[str] | None = None,
    reserved_capability_keys: set[str] | None = None,
) -> GlobalCapabilityAuditResult:
    registry = load_source_capabilities(config_path)
    reserved = set(reserved_capability_keys or RESERVED_CAPABILITY_KEYS)
    selected_names = [s for s in sources if s in registry and s not in reserved] if sources else [s for s in registry.keys() if s not in reserved]

    source_reports: dict[str, Any] = {}
    warnings: list[dict[str, Any]] = []
    global_lists = {
        "non_ml_safe": [],
        "snapshot_only": [],
        "non_pit_safe": [],
        "historical_limited": [],
        "high_operational_cost": [],
        "specialized_datasets": [],
        "realtime_only": [],
        "microstructure_datasets": [],
    }
    totals = {
        "ml_safe": 0,
        "regime_safe": 0,
        "realtime_safe": 0,
        "snapshot_only": 0,
        "non_pit_safe": 0,
        "historical_limited_or_unknown": 0,
        "research_only": 0,
        "high_operational_cost": 0,
        "specialized": 0,
        "microstructure": 0,
        "realtime_only": 0,
        "quality_good_or_excellent": 0,
        "ml_core_or_optional": 0,
        "warning_count": 0,
    }
    dataset_count = 0

    for source in selected_names:
        datasets = registry.get(source, {})
        if not isinstance(datasets, dict):
            continue
        report = {
            "dataset_count": 0,
            "ml_safe_count": 0,
            "regime_safe_count": 0,
            "realtime_safe_count": 0,
            "snapshot_only_count": 0,
            "non_pit_safe_count": 0,
            "historical_limited_or_unknown_count": 0,
            "research_only_count": 0,
            "high_operational_cost_count": 0,
            "specialized_count": 0,
            "microstructure_count": 0,
            "realtime_only_count": 0,
            "warning_count": 0,
            "ml_safe_datasets": [],
            "excluded_from_ml": [],
            "snapshot_only_datasets": [],
            "non_pit_safe_datasets": [],
            "historical_limited_or_unknown_datasets": [],
            "research_only_datasets": [],
            "high_operational_cost_datasets": [],
            "specialized_datasets": [],
            "microstructure_datasets": [],
            "realtime_only_datasets": [],
            "datasets": {},
        }
        for dataset, cap_raw in datasets.items():
            if not isinstance(cap_raw, dict):
                continue
            cap = dict(cap_raw)
            fq = f"{source}.{dataset}"
            dataset_count += 1
            report["dataset_count"] += 1
            report["datasets"][dataset] = cap

            if _data_quality(cap) in {"excellent", "good"}:
                totals["quality_good_or_excellent"] += 1
            if _ml_scope(cap) == "microstructure":
                report["microstructure_count"] += 1
                report["microstructure_datasets"].append(dataset)
                totals["microstructure"] += 1
                global_lists["microstructure_datasets"].append(fq)
            if _ml_scope(cap) == "realtime_only":
                report["realtime_only_count"] += 1
                report["realtime_only_datasets"].append(dataset)
                totals["realtime_only"] += 1
                global_lists["realtime_only"].append(fq)
            if _gold_policy(cap) == "specialized":
                report["specialized_count"] += 1
                report["specialized_datasets"].append(dataset)
                totals["specialized"] += 1
                global_lists["specialized_datasets"].append(fq)
            if _gold_policy(cap) in {"core_default", "optional", "specialized"} and _is_ml_safe_refined(cap):
                totals["ml_core_or_optional"] += 1

            if _is_ml_safe_refined(cap):
                report["ml_safe_count"] += 1
                report["ml_safe_datasets"].append(dataset)
                totals["ml_safe"] += 1
            else:
                report["excluded_from_ml"].append(dataset)
                global_lists["non_ml_safe"].append(fq)

            if _truthy_true(cap.get("recommended_for_regimes")) or _gold_policy(cap) in {"core_default", "optional", "specialized"}:
                if _gold_policy(cap) != "excluded" and _ml_scope(cap) != "realtime_only":
                    report["regime_safe_count"] += 1
                    totals["regime_safe"] += 1
            if _truthy_true(cap.get("recommended_for_realtime")):
                report["realtime_safe_count"] += 1
                totals["realtime_safe"] += 1
            if _is_snapshot_only(cap):
                report["snapshot_only_count"] += 1
                report["snapshot_only_datasets"].append(dataset)
                totals["snapshot_only"] += 1
                global_lists["snapshot_only"].append(fq)
            if _is_non_pit_safe(cap):
                report["non_pit_safe_count"] += 1
                report["non_pit_safe_datasets"].append(dataset)
                totals["non_pit_safe"] += 1
                global_lists["non_pit_safe"].append(fq)
            if _is_limited_history(cap):
                report["historical_limited_or_unknown_count"] += 1
                report["historical_limited_or_unknown_datasets"].append(dataset)
                totals["historical_limited_or_unknown"] += 1
                global_lists["historical_limited"].append(fq)
            if _gold_policy(cap) == "research" or _ml_scope(cap) == "research" or "research_only" in {str(cap.get("recommended_for_ml", "")).lower(), str(cap.get("recommended_for_regimes", "")).lower()}:
                report["research_only_count"] += 1
                report["research_only_datasets"].append(dataset)
                totals["research_only"] += 1
            if _is_high_cost(cap):
                report["high_operational_cost_count"] += 1
                report["high_operational_cost_datasets"].append(dataset)
                totals["high_operational_cost"] += 1
                global_lists["high_operational_cost"].append(fq)

            warning = _warning_for(source, dataset, cap)
            if warning:
                report["warning_count"] += 1
                warnings.append(warning)

        source_reports[source] = report

    warning_count = len(warnings)
    totals["warning_count"] = warning_count
    governance_score, score_breakdown = _score_breakdown(totals, dataset_count)
    summary = {
        "source_count": len(source_reports),
        "dataset_count": dataset_count,
        "warning_count": warning_count,
        **totals,
        "ml_safe_ratio": round(totals["ml_safe"] / dataset_count, 4) if dataset_count else 0.0,
        "snapshot_only_ratio": round(totals["snapshot_only"] / dataset_count, 4) if dataset_count else 0.0,
        "non_pit_safe_ratio": round(totals["non_pit_safe"] / dataset_count, 4) if dataset_count else 0.0,
    }
    status = "ok" if warning_count == 0 else "warning"
    return GlobalCapabilityAuditResult(
        status=status,
        config_path=str(config_path),
        source_count=len(source_reports),
        dataset_count=dataset_count,
        warning_count=warning_count,
        governance_score=governance_score,
        summary=summary,
        sources=source_reports,
        warnings=warnings,
        non_ml_safe=global_lists["non_ml_safe"],
        snapshot_only=global_lists["snapshot_only"],
        non_pit_safe=global_lists["non_pit_safe"],
        historical_limited=global_lists["historical_limited"],
        high_operational_cost=global_lists["high_operational_cost"],
        specialized_datasets=global_lists["specialized_datasets"],
        realtime_only=global_lists["realtime_only"],
        microstructure_datasets=global_lists["microstructure_datasets"],
        score_breakdown=score_breakdown,
    )


def write_global_capability_audit_json(result: GlobalCapabilityAuditResult, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return path


def render_global_capability_audit_markdown(result: GlobalCapabilityAuditResult) -> str:
    lines = [
        "# Global Capability Governance Audit",
        "",
        f"Status: **{result.status}**",
        f"Governance score: **{result.governance_score}/100**",
        f"Sources: **{result.source_count}**",
        f"Datasets: **{result.dataset_count}**",
        f"Warnings: **{result.warning_count}**",
        "",
        "## Score breakdown",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ]
    for key, value in result.score_breakdown.items():
        lines.append(f"| {key} | {value} |")
    lines.extend(["", "## Global summary", "", "| Metric | Value |", "|---|---:|"])
    for key, value in result.summary.items():
        lines.append(f"| {key} | {value} |")
    sections = [
        ("Datasets excluded from ML/Gold core", result.non_ml_safe),
        ("Snapshot-only datasets", result.snapshot_only),
        ("Non PIT-safe datasets", result.non_pit_safe),
        ("Historical limited/unknown datasets", result.historical_limited),
        ("High operational cost datasets", result.high_operational_cost),
        ("Specialized datasets", result.specialized_datasets),
        ("Microstructure datasets", result.microstructure_datasets),
        ("Realtime-only datasets", result.realtime_only),
    ]
    for title, items in sections:
        lines.extend(["", f"## {title}", ""])
        if not items:
            lines.append("None")
        else:
            for item in items:
                lines.append(f"- `{item}`")
    lines.extend(["", "## Sources", ""])
    for source, rep in result.sources.items():
        lines.append(f"### {source}")
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|---|---:|")
        for key in [
            "dataset_count", "ml_safe_count", "warning_count", "snapshot_only_count", "non_pit_safe_count",
            "historical_limited_or_unknown_count", "research_only_count", "high_operational_cost_count",
            "specialized_count", "microstructure_count", "realtime_only_count",
        ]:
            lines.append(f"| {key} | {rep.get(key, 0)} |")
        if rep.get("excluded_from_ml"):
            lines.append("")
            lines.append("Excluded from ML/Gold core:")
            for ds in rep["excluded_from_ml"]:
                lines.append(f"- `{ds}`")
        if rep.get("specialized_datasets"):
            lines.append("")
            lines.append("Specialized datasets:")
            for ds in rep["specialized_datasets"]:
                lines.append(f"- `{ds}`")
        lines.append("")
    if result.warnings:
        lines.extend(["## Capability warnings", ""])
        for w in result.warnings:
            lines.append(
                f"- `{w.get('source')}.{w.get('dataset')}`: data_quality={w.get('data_quality')}, "
                f"historical_integrity={w.get('historical_integrity')}, pit_integrity={w.get('pit_integrity')}, "
                f"ml_scope={w.get('ml_scope')}, gold_policy={w.get('gold_policy')}"
            )
    lines.append("")
    return "\n".join(lines)


def write_global_capability_audit_markdown(result: GlobalCapabilityAuditResult, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_global_capability_audit_markdown(result), encoding="utf-8")
    return path
