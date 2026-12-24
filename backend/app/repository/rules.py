"""Deterministic AST rules for explainable potential-issue detection.

This module only inspects syntax trees. It never imports or executes repository code.
"""
from __future__ import annotations

import ast
from typing import Any


def analyze_python_source(source: str, tree: ast.AST, path: str) -> list[dict[str, Any]]:
    """Return deterministic, evidence-backed static findings for one parsed file."""
    lines = source.splitlines()
    findings: list[dict[str, Any]] = []

    def add(node: ast.AST, rule_id: str, title: str, severity: str,
            confidence: str, message: str, recommendation: str) -> None:
        line = getattr(node, "lineno", 1)
        snippet = lines[line - 1].strip() if 0 < line <= len(lines) else ""
        findings.append({
            "rule_id": rule_id,
            "title": title,
            "severity": severity,
            "confidence": confidence,
            "path": path,
            "line": line,
            "column": getattr(node, "col_offset", 0) + 1,
            "message": message,
            "recommendation": recommendation,
            "evidence": snippet,
            "status": "potential_issue",
        })

    class RuleVisitor(ast.NodeVisitor):
        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._check_defaults(node)
            self.generic_visit(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._check_defaults(node)
            self.generic_visit(node)

        def _check_defaults(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
            positional = list(node.args.posonlyargs) + list(node.args.args)
            defaults = list(zip(positional[-len(node.args.defaults):], node.args.defaults)) if node.args.defaults else []
            defaults += list(zip(node.args.kwonlyargs, node.args.kw_defaults))
            for argument, default in defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    add(
                        default, "PY001", "Mutable default argument", "medium", "high",
                        f"Parameter '{argument.arg}' uses a mutable object as its default; that object is shared between calls.",
                        "Use None as the default and create a new mutable object inside the function.",
                    )

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            if node.type is None:
                add(node, "PY002", "Bare except clause", "medium", "high",
                    "A bare except catches nearly every exception, including process-control exceptions.",
                    "Catch the specific exception types the code can handle.")
            elif isinstance(node.type, ast.Name) and node.type.id in {"Exception", "BaseException"}:
                add(node, "PY003", "Broad exception handler", "low", "medium",
                    f"The handler catches {node.type.id}, which may hide unexpected failures.",
                    "Prefer specific exception types and re-raise errors that cannot be handled.")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                add(node, "PY004", f"Dynamic code execution via {node.func.id}()", "high", "high",
                    f"{node.func.id}() evaluates dynamically supplied code and can execute untrusted input.",
                    "Avoid dynamic code execution; use a safe parser or an explicit allowlist.")
            self.generic_visit(node)

        def visit_Compare(self, node: ast.Compare) -> None:
            comparators = [node.left, *node.comparators]
            if any(isinstance(item, ast.Constant) and item.value is None for item in comparators):
                if any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
                    add(node, "PY005", "Equality comparison with None", "low", "high",
                        "None is a singleton; equality comparisons can invoke custom equality behavior.",
                        "Use 'is None' or 'is not None'.")
            self.generic_visit(node)

    RuleVisitor().visit(tree)
    return sorted(findings, key=lambda item: (item["line"], item["column"], item["rule_id"]))
