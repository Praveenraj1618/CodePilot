"""Build static module relationships from repository inventory data."""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any


def _module_name(path: str) -> str:
    pure = PurePosixPath(path)
    parts = list(pure.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _resolve_relative_import(import_name: str, source_path: str) -> str:
    if not import_name.startswith("."):
        return import_name
    dots = len(import_name) - len(import_name.lstrip("."))
    suffix = import_name[dots:]
    source = PurePosixPath(source_path)
    package_parts = list(source.parent.parts)
    if source.name == "__init__.py":
        package_parts = list(source.parent.parts)
    else:
        package_parts = list(source.parent.parts)
    keep = max(0, len(package_parts) - (dots - 1))
    return ".".join(package_parts[:keep] + ([suffix] if suffix else []))


def build_repository_context(files: list[dict[str, Any]]) -> dict[str, Any]:
    """Resolve imports to scanned local modules; all other imports remain external."""
    module_to_path = {
        _module_name(item["path"]): item["path"]
        for item in files
        if item.get("status") == "parsed" and _module_name(item["path"])
    }
    dependencies: list[dict[str, str]] = []
    enriched: list[dict[str, Any]] = []
    for item in files:
        if item.get("status") != "parsed":
            enriched.append(item)
            continue
        local: set[str] = set()
        external: set[str] = set()
        source_module = _module_name(item["path"])
        for raw_import in item.get("imports", []):
            imported = _resolve_relative_import(raw_import, item["path"])
            candidates = [imported]
            if imported:
                candidates.extend(imported.rsplit(".", index)[0] for index in range(1, len(imported.split("."))))
            resolved_path = next((module_to_path[name] for name in candidates if name in module_to_path and name != source_module), None)
            if resolved_path:
                local.add(resolved_path)
                dependencies.append({"source": item["path"], "target": resolved_path, "kind": "imports"})
            elif imported:
                external.add(imported)
        enriched.append({
            **item,
            "module": source_module,
            "local_dependencies": sorted(local),
            "external_dependencies": sorted(external),
        })
    unique_edges = {(edge["source"], edge["target"], edge["kind"]): edge for edge in dependencies}
    edges = sorted(unique_edges.values(), key=lambda edge: (edge["source"], edge["target"]))
    return {
        "module_count": len(module_to_path),
        "dependency_edge_count": len(edges),
        "modules": [{"module": name, "path": path} for name, path in sorted(module_to_path.items())],
        "dependency_edges": edges,
        "files": enriched,
    }
