"""Safe, static inventory of Python repositories. Never imports or executes code."""
from __future__ import annotations
import ast
import os
from pathlib import Path
from typing import Any
from app.core.config import get_settings
from app.repository.context import build_repository_context
from app.repository.rules import analyze_python_source

IGNORED_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__", "node_modules", "dist", "build", ".mypy_cache", ".pytest_cache", ".tox", ".idea", ".vscode"}

class RepositoryScanError(ValueError):
    """Invalid or inaccessible repository path."""

def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]

def _resolve_repository(repository_path: str) -> Path:
    raw = Path(repository_path)
    if not repository_path.strip() or raw.is_absolute() or ".." in raw.parts:
        raise RepositoryScanError("repository_path must be a non-empty relative path without '..'.")
    settings = get_settings()
    workspace = Path(settings.workspace_root)
    if not workspace.is_absolute():
        workspace = _project_root() / workspace
    if workspace.is_symlink():
        raise RepositoryScanError("Workspace root must not be a symbolic link.")
    workspace = workspace.resolve()
    candidate = workspace / raw
    try:
        resolved = candidate.resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise RepositoryScanError("Repository path does not exist or cannot be accessed.") from exc
    try:
        resolved.relative_to(workspace)
    except ValueError as exc:
        raise RepositoryScanError("Repository path must remain inside the configured workspace.") from exc
    if candidate.is_symlink() or not resolved.is_dir():
        raise RepositoryScanError("Repository path must be a real directory inside the workspace.")
    return resolved

def _parse_python_file(path: Path, relative_path: str, max_bytes: int, include_source: bool = False) -> dict[str, Any]:
    try:
        size = path.stat().st_size
        if size > max_bytes:
            return {"path": relative_path, "status": "skipped", "reason": f"File exceeds the {max_bytes}-byte scan limit.", "size_bytes": size, "functions": [], "classes": [], "imports": [], "findings": []}
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return {"path": relative_path, "status": "error", "reason": str(exc), "functions": [], "classes": [], "imports": []}
    try:
        tree = ast.parse(source, filename=relative_path)
    except SyntaxError as exc:
        return {"path": relative_path, "status": "syntax_error", "syntax_error": {"message": exc.msg, "line": exc.lineno, "offset": exc.offset}, "functions": [], "classes": [], "imports": []}
    functions, classes, imports = [], [], []
    class Visitor(ast.NodeVisitor):
        def visit_FunctionDef(self, node):
            functions.append({"name": node.name, "kind": "function", "line": node.lineno, "end_line": getattr(node, "end_lineno", node.lineno), "docstring": ast.get_docstring(node)})
            self.generic_visit(node)
        def visit_AsyncFunctionDef(self, node):
            functions.append({"name": node.name, "kind": "async_function", "line": node.lineno, "end_line": getattr(node, "end_lineno", node.lineno), "docstring": ast.get_docstring(node)})
            self.generic_visit(node)
        def visit_ClassDef(self, node):
            classes.append({"name": node.name, "line": node.lineno, "end_line": getattr(node, "end_lineno", node.lineno), "docstring": ast.get_docstring(node), "methods": [item.name for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))]})
            self.generic_visit(node)
        def visit_Import(self, node):
            imports.extend(alias.name for alias in node.names)
        def visit_ImportFrom(self, node):
            imports.append("." * node.level + (node.module or ""))
    Visitor().visit(tree)
    findings = analyze_python_source(source, tree, relative_path)
    result = {"path": relative_path, "status": "parsed", "size_bytes": size, "functions": functions, "classes": classes, "imports": sorted(set(imports)), "findings": findings}
    if include_source:
        result["source_excerpt"] = source[:8000]
    return result

def inspect_repository(repository_path: str, include_source: bool = False) -> dict[str, Any]:
    """Inventory Python files beneath the configured workspace directory."""
    settings = get_settings()
    root = _resolve_repository(repository_path)
    files, visited, truncated = [], 0, False
    for current, dirs, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        depth = len(current_path.relative_to(root).parts)
        dirs[:] = sorted(name for name in dirs if name not in IGNORED_DIRS and not (current_path / name).is_symlink() and depth < settings.max_scan_depth)
        for filename in sorted(filenames):
            file_path = current_path / filename
            if file_path.suffix != ".py" or file_path.is_symlink():
                continue
            if visited >= settings.max_scan_files:
                truncated = True
                break
            visited += 1
            files.append(_parse_python_file(file_path, file_path.relative_to(root).as_posix(), settings.max_scan_file_bytes, include_source=include_source))
        if truncated:
            break
    counts = {"parsed": sum(x["status"] == "parsed" for x in files), "syntax_errors": sum(x["status"] == "syntax_error" for x in files), "skipped": sum(x["status"] == "skipped" for x in files), "errors": sum(x["status"] == "error" for x in files)}
    context = build_repository_context(files)
    findings = [finding for item in context["files"] for finding in item.get("findings", [])]
    findings.sort(key=lambda item: (item["path"], item["line"], item["column"], item["rule_id"]))
    counts["findings"] = len(findings)
    counts["high_severity_findings"] = sum(item["severity"] == "high" for item in findings)
    counts["medium_severity_findings"] = sum(item["severity"] == "medium" for item in findings)
    counts["low_severity_findings"] = sum(item["severity"] == "low" for item in findings)
    return {"repository": root.name, "repository_path": repository_path.replace("\\\\", "/"), "file_count": len(files), "truncated": truncated, "summary": counts, "context": {key: value for key, value in context.items() if key != "files"}, "findings": findings, "files": context["files"]}
