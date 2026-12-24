import ast

from app.repository.rules import analyze_python_source


def test_detects_mutable_defaults_broad_handlers_dynamic_execution_and_none_equality():
    source = """def collect(items=[]):
    try:
        value = eval("1 + 1")
    except Exception:
        return items == None
"""
    findings = analyze_python_source(source, ast.parse(source), "example.py")
    by_rule = {item["rule_id"]: item for item in findings}

    assert set(by_rule) == {"PY001", "PY003", "PY004", "PY005"}
    assert by_rule["PY001"]["line"] == 1
    assert by_rule["PY003"]["severity"] == "low"
    assert by_rule["PY004"]["severity"] == "high"
    assert by_rule["PY005"]["line"] == 5
    assert all(item["status"] == "potential_issue" for item in findings)
    assert all(item["evidence"] for item in findings)


def test_detects_bare_except_and_async_function_mutable_default():
    source = """async def load(cache={}):
    try:
        return cache
    except:
        return None
"""
    findings = analyze_python_source(source, ast.parse(source), "async_example.py")
    assert [item["rule_id"] for item in findings] == ["PY001", "PY002"]


def test_clean_source_has_no_static_findings():
    source = """def add(left, right):
    return left + right
"""
    assert analyze_python_source(source, ast.parse(source), "clean.py") == []
