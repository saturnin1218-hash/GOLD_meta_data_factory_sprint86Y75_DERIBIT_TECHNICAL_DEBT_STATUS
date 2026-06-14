from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


DEFAULT_CAPABILITY_PATH = Path("config/source_capabilities.yml")
RESERVED_CAPABILITY_KEYS = {"gold_profiles", "taxonomy", "metadata", "policies"}


@dataclass
class CapabilityAuditResult:
    status: str
    config_path: str
    source: Optional[str]
    dataset: Optional[str]
    dataset_count: int
    warning_count: int
    warnings: list[dict[str, Any]]
    capabilities: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "config_path": self.config_path,
            "source": self.source,
            "dataset": self.dataset,
            "dataset_count": self.dataset_count,
            "warning_count": self.warning_count,
            "warnings": self.warnings,
            "capabilities": self.capabilities,
        }


def _load_yaml_or_json(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        data = yaml.safe_load(text) or {}
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"Capability registry invalide: {path}")
    return data


def load_source_capabilities(config_path: str | Path = DEFAULT_CAPABILITY_PATH) -> dict[str, Any]:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Capability registry introuvable: {path}")
    return _load_yaml_or_json(path)


def get_dataset_capability(source: str, dataset: str, config_path: str | Path = DEFAULT_CAPABILITY_PATH) -> dict[str, Any]:
    registry = load_source_capabilities(config_path)
    return dict(registry.get(source, {}).get(dataset, {}))


def _is_bad_for_ml(cap: dict[str, Any]) -> bool:
    historical_depth = str(cap.get("historical_depth", "unknown")).lower()
    pit_safe = cap.get("pit_safe", "partial")
    snapshot_only = bool(cap.get("snapshot_only", False))
    recommended_for_ml = cap.get("recommended_for_ml", False)
    return (
        snapshot_only
        or historical_depth in {"none", "snapshot_only", "unknown"}
        or pit_safe is False
        or str(pit_safe).lower() == "false"
        or recommended_for_ml is False
        or str(recommended_for_ml).lower() == "false"
    )


def _is_snapshot_only(cap: dict[str, Any]) -> bool:
    return bool(cap.get("snapshot_only", False)) or str(cap.get("historical_depth", "")).lower() == "snapshot_only"


def _is_non_pit_safe(cap: dict[str, Any]) -> bool:
    pit_safe = cap.get("pit_safe", "partial")
    return pit_safe is False or str(pit_safe).lower() in {"false", "no", "0", "none"}


def _capability_matches_filters(
    cap: dict[str, Any],
    *,
    only_non_ml_safe: bool = False,
    only_snapshot: bool = False,
    only_non_pit: bool = False,
) -> bool:
    filters_enabled = only_non_ml_safe or only_snapshot or only_non_pit
    if not filters_enabled:
        return True
    return (
        (only_non_ml_safe and _is_bad_for_ml(cap))
        or (only_snapshot and _is_snapshot_only(cap))
        or (only_non_pit and _is_non_pit_safe(cap))
    )


def build_capability_audit(
    *,
    source: str | None = None,
    dataset: str | None = None,
    config_path: str | Path = DEFAULT_CAPABILITY_PATH,
    only_non_ml_safe: bool = False,
    only_snapshot: bool = False,
    only_non_pit: bool = False,
) -> CapabilityAuditResult:
    registry = load_source_capabilities(config_path)

    if source:
        selected: dict[str, Any] = {source: registry.get(source, {})}
        if not selected[source]:
            return CapabilityAuditResult(
                status="error",
                config_path=str(config_path),
                source=source,
                dataset=dataset,
                dataset_count=0,
                warning_count=1,
                warnings=[{"type": "UNKNOWN_SOURCE", "source": source}],
                capabilities=selected,
            )
    else:
        selected = {k: v for k, v in registry.items() if k not in RESERVED_CAPABILITY_KEYS}

    if source and dataset:
        selected = {source: {dataset: registry.get(source, {}).get(dataset, {})}}
        if not selected[source][dataset]:
            return CapabilityAuditResult(
                status="error",
                config_path=str(config_path),
                source=source,
                dataset=dataset,
                dataset_count=0,
                warning_count=1,
                warnings=[{"type": "UNKNOWN_DATASET", "source": source, "dataset": dataset}],
                capabilities=selected,
            )

    warnings: list[dict[str, Any]] = []
    dataset_count = 0
    filtered_selected: dict[str, Any] = {}
    for src, datasets in selected.items():
        if src in RESERVED_CAPABILITY_KEYS:
            continue
        if not isinstance(datasets, dict):
            continue
        filtered_selected[src] = {}
        for ds, cap in datasets.items():
            if not isinstance(cap, dict):
                continue
            if not _capability_matches_filters(
                cap,
                only_non_ml_safe=only_non_ml_safe,
                only_snapshot=only_snapshot,
                only_non_pit=only_non_pit,
            ):
                continue
            filtered_selected[src][ds] = cap
            dataset_count += 1
            if _is_bad_for_ml(cap):
                warnings.append(
                    {
                        "type": "DATASET_CAPABILITY_WARNING",
                        "source": src,
                        "dataset": ds,
                        "historical_depth": cap.get("historical_depth"),
                        "snapshot_only": cap.get("snapshot_only"),
                        "pit_safe": cap.get("pit_safe"),
                        "recommended_for_ml": cap.get("recommended_for_ml"),
                        "notes": cap.get("notes"),
                    }
                )
        if not filtered_selected[src]:
            filtered_selected.pop(src, None)

    return CapabilityAuditResult(
        status="ok",
        config_path=str(config_path),
        source=source,
        dataset=dataset,
        dataset_count=dataset_count,
        warning_count=len(warnings),
        warnings=warnings,
        capabilities=filtered_selected,
    )


def write_capability_audit(result: CapabilityAuditResult, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return path


def build_capability_manifest_block(
    source: str,
    datasets: list[str] | tuple[str, ...] | set[str],
    config_path: str | Path = DEFAULT_CAPABILITY_PATH,
) -> dict[str, Any]:
    """Return a manifest-friendly capability block for a source/dataset list.

    This is intentionally non-fatal: unknown datasets are recorded as warnings so
    data writes are not blocked, but downstream Gold/ML governance can filter them.
    """
    registry = load_source_capabilities(config_path)
    source_caps = registry.get(source, {}) if isinstance(registry.get(source, {}), dict) else {}
    by_dataset: dict[str, Any] = {}
    warnings: list[dict[str, Any]] = []
    for ds in sorted({str(d) for d in datasets if d is not None}):
        cap = source_caps.get(ds)
        if isinstance(cap, dict) and cap:
            by_dataset[ds] = dict(cap)
            if _is_bad_for_ml(cap):
                warnings.append(
                    {
                        "type": "DATASET_CAPABILITY_WARNING",
                        "source": source,
                        "dataset": ds,
                        "historical_depth": cap.get("historical_depth"),
                        "snapshot_only": cap.get("snapshot_only"),
                        "pit_safe": cap.get("pit_safe"),
                        "recommended_for_ml": cap.get("recommended_for_ml"),
                        "notes": cap.get("notes"),
                    }
                )
        else:
            by_dataset[ds] = {
                "historical_depth": "unknown",
                "snapshot_only": False,
                "pit_safe": "partial",
                "recommended_for_ml": "research_only",
                "notes": "Dataset absent du capability registry au moment du manifest.",
            }
            warnings.append({"type": "UNKNOWN_DATASET_CAPABILITY", "source": source, "dataset": ds})
    return {
        "source": source,
        "registry_path": str(config_path),
        "dataset_count": len(by_dataset),
        "warning_count": len(warnings),
        "warnings": warnings,
        "by_dataset": by_dataset,
    }
