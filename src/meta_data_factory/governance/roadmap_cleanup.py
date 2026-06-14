from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


DEFAULT_ACTIVE_ROADMAP_PATH = Path("config/roadmap/active_roadmap.yml")
DEFAULT_BACKLOG_ARCHIVE_PATH = Path("config/roadmap/backlog_archive.yml")


@dataclass(frozen=True)
class RoadmapCleanupAuditResult:
    status: str
    active_roadmap_path: str
    backlog_archive_path: str
    archived_item: str
    active_reference_count: int
    archive_reference_count: int
    active_references: list[dict[str, Any]]
    archive_references: list[dict[str, Any]]
    decision: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _load_mapping(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Fichier roadmap introuvable: {path}")
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        data = yaml.safe_load(text) or {}
    else:
        data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError(f"Fichier roadmap invalide: {path}")
    return data


def _contains_item(value: Any, needle: str) -> bool:
    needle_l = needle.lower()
    if isinstance(value, str):
        return needle_l in value.lower()
    if isinstance(value, dict):
        return any(_contains_item(k, needle) or _contains_item(v, needle) for k, v in value.items())
    if isinstance(value, (list, tuple, set)):
        return any(_contains_item(v, needle) for v in value)
    return False


def _find_refs(value: Any, needle: str, path: str = "$") -> list[dict[str, Any]]:
    refs: list[dict[str, Any]] = []
    if isinstance(value, str):
        if needle.lower() in value.lower():
            refs.append({"path": path, "value": value})
    elif isinstance(value, dict):
        for k, v in value.items():
            child_path = f"{path}.{k}"
            if isinstance(k, str) and needle.lower() in k.lower():
                refs.append({"path": child_path, "value": k})
            refs.extend(_find_refs(v, needle, child_path))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            refs.extend(_find_refs(v, needle, f"{path}[{i}]"))
    return refs


def build_roadmap_cleanup_audit(
    *,
    active_roadmap_path: str | Path = DEFAULT_ACTIVE_ROADMAP_PATH,
    backlog_archive_path: str | Path = DEFAULT_BACKLOG_ARCHIVE_PATH,
    archived_item: str = "Deribit Settlements",
) -> RoadmapCleanupAuditResult:
    active_path = Path(active_roadmap_path)
    archive_path = Path(backlog_archive_path)
    active = _load_mapping(active_path)
    archive = _load_mapping(archive_path)

    active_priorities = active.get("active_priorities", [])
    explicit_not_active = active.get("explicitly_not_active", [])
    archived_items = archive.get("archived_items", [])

    active_refs = _find_refs(active_priorities, archived_item)
    archive_refs = _find_refs(archived_items, archived_item)
    explicitly_excluded = _contains_item(explicit_not_active, archived_item)
    archived_present = bool(archive_refs)

    ok = not active_refs and explicitly_excluded and archived_present
    decision = "archived_not_active" if ok else "cleanup_incomplete"
    return RoadmapCleanupAuditResult(
        status="ok" if ok else "warning",
        active_roadmap_path=str(active_path),
        backlog_archive_path=str(archive_path),
        archived_item=archived_item,
        active_reference_count=len(active_refs),
        archive_reference_count=len(archive_refs),
        active_references=active_refs,
        archive_references=archive_refs,
        decision=decision,
    )


def write_roadmap_cleanup_audit(result: RoadmapCleanupAuditResult, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return path
