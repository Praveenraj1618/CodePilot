import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.repository.scanner import RepositoryScanError, inspect_repository

client = TestClient(app)

def test_inspects_sample_repository_and_extracts_symbols():
    result = inspect_repository("buggy_discount")
    assert result["repository"] == "buggy_discount"
    assert result["file_count"] == 3
    assert result["summary"]["parsed"] == 2
    assert result["summary"]["syntax_errors"] == 1
    parsed = next(item for item in result["files"] if item["path"] == "discount.py")
    assert "DiscountCalculator" in [item["name"] for item in parsed["classes"]]
    assert "format_price" in [item["name"] for item in parsed["functions"]]

def test_reports_syntax_error_without_crashing():
    result = inspect_repository("buggy_discount")
    broken = next(item for item in result["files"] if item["path"] == "broken_example.py")
    assert broken["status"] == "syntax_error"
    assert broken["syntax_error"]["line"] == 1

@pytest.mark.parametrize("path", ["", "../", "../CodePilot", "/etc"])
def test_rejects_invalid_repository_paths(path):
    with pytest.raises(RepositoryScanError):
        inspect_repository(path)

def test_inspection_endpoint_returns_inventory():
    response = client.post("/api/v1/repositories/inspect", json={"repository_path": "buggy_discount"})
    assert response.status_code == 200
    assert response.json()["summary"]["parsed"] == 1

def test_inspection_endpoint_rejects_missing_repository():
    response = client.post("/api/v1/repositories/inspect", json={"repository_path": "does-not-exist"})
    assert response.status_code == 400

def test_builds_local_module_dependency_graph():
    result = inspect_repository("buggy_discount")
    assert result["context"]["module_count"] == 2
    assert result["context"]["dependency_edge_count"] == 1
    discount = next(item for item in result["files"] if item["path"] == "discount.py")
    assert discount["local_dependencies"] == ["tax.py"]
    assert discount["external_dependencies"] == []
