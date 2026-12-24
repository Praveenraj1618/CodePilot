import pytest

from app.agents.repair import PatchValidationError, validate_patch


GOOD_PATCH = """diff --git a/discount.py b/discount.py
index 1111111..2222222 100644
--- a/discount.py
+++ b/discount.py
@@ -1 +1 @@
-    return price - discount
+    return price * (1 - discount)
"""


def test_patch_validator_allows_existing_python_source():
    assert validate_patch(GOOD_PATCH, {"discount.py", "tax.py"}) == ["discount.py"]


@pytest.mark.parametrize(
    "patch",
    [
        GOOD_PATCH.replace("+++ b/discount.py", "+++ b/../outside.py"),
        GOOD_PATCH.replace("+++ b/discount.py", "+++ b/test_discount.py"),
        GOOD_PATCH.replace("+++ b/discount.py", "+++ b/README.md"),
        "print('not a diff')",
    ],
)
def test_patch_validator_rejects_unsafe_or_unapproved_targets(patch):
    with pytest.raises(PatchValidationError):
        validate_patch(patch, {"discount.py", "tax.py"})


def test_repair_endpoint_returns_candidate_without_applying_to_source(monkeypatch):
    from app.main import app
    from fastapi.testclient import TestClient

    async def fake_repair(path):
        assert path == "buggy_discount"
        return {
            "status": "verified_candidate",
            "patch": GOOD_PATCH,
            "changed_files": ["discount.py"],
            "attempts": 1,
            "execution": {"status": "passed", "exit_code": 0},
            "note": "Original repository was not modified.",
        }

    monkeypatch.setattr("app.api.repository_routes.generate_and_verify_patch_async", fake_repair)
    response = TestClient(app).post(
        "/api/v1/repositories/repair",
        json={"repository_path": "buggy_discount"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "verified_candidate"
    assert response.json()["execution"]["status"] == "passed"


def test_repair_loop_returns_verified_candidate_without_touching_original(monkeypatch):
    import asyncio

    from app.agents import repair
    from app.services.llm_provider import LLMResponse

    class FakeProvider:
        async def generate(self, messages):
            return LLMResponse(content=GOOD_PATCH, model="fake-model", provider="fake")

    original = (repair._resolve_repository("buggy_discount") / "discount.py").read_text()
    monkeypatch.setattr(repair, "get_llm_provider", lambda: FakeProvider())
    monkeypatch.setattr(repair, "_apply_patch", lambda root, patch: None)
    monkeypatch.setattr(
        repair,
        "run_tests_in_directory",
        lambda root: {
            "status": "passed",
            "exit_code": 0,
            "stdout": "1 passed",
            "stderr": "",
            "timeout_seconds": 60,
            "command": "python -m pytest -q",
        },
    )

    result = asyncio.run(repair.generate_and_verify_patch_async("buggy_discount"))
    assert result["status"] == "verified_candidate"
    assert result["changed_files"] == ["discount.py"]
    assert result["attempts"] == 1
    assert (repair._resolve_repository("buggy_discount") / "discount.py").read_text() == original


def test_single_shot_patch_endpoint_does_not_execute_tests(monkeypatch):
    from app.main import app
    from app.services.llm_provider import LLMResponse
    from fastapi.testclient import TestClient

    class FakeProvider:
        async def generate(self, messages):
            return LLMResponse(content=GOOD_PATCH, model="fake-model", provider="fake")

    monkeypatch.setattr("app.agents.repair.get_llm_provider", lambda: FakeProvider())
    response = TestClient(app).post(
        "/api/v1/repositories/propose-patch",
        json={"repository_path": "buggy_discount"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "patch_proposed"
    assert body["execution"] is None
    assert body["changed_files"] == ["discount.py"]


def test_one_pass_verification_endpoint_reports_test_evidence(monkeypatch):
    from app.main import app
    from fastapi.testclient import TestClient

    monkeypatch.setattr(
        "app.api.repository_routes.verify_patch",
        lambda path, patch: {
            "status": "verified_candidate",
            "changed_files": ["discount.py"],
            "execution": {"status": "passed", "exit_code": 0},
            "note": "Original repository was not modified.",
        },
    )
    response = TestClient(app).post(
        "/api/v1/repositories/verify-patch",
        json={"repository_path": "buggy_discount", "patch": GOOD_PATCH},
    )
    assert response.status_code == 200
    assert response.json()["execution"]["status"] == "passed"


def test_patch_validator_rejects_mismatched_diff_header_and_mode_changes():
    mismatched = GOOD_PATCH.replace(
        "diff --git a/discount.py b/discount.py",
        "diff --git a/test_discount.py b/test_discount.py",
    )
    with pytest.raises(PatchValidationError):
        validate_patch(mismatched, {"discount.py", "tax.py"})

    mode_change = GOOD_PATCH.replace(
        "index 1111111..2222222 100644",
        "old mode 100644\\nnew mode 100755",
    )
    with pytest.raises(PatchValidationError):
        validate_patch(mode_change, {"discount.py", "tax.py"})


def test_repair_allowlist_excludes_test_directories_and_conftest():
    from app.agents.repair import _allowed_source_paths

    inventory = {
        "files": [
            {"path": "src/core.py", "status": "parsed"},
            {"path": "tests/helpers.py", "status": "parsed"},
            {"path": "test_utils.py", "status": "parsed"},
            {"path": "src/util_test.py", "status": "parsed"},
            {"path": "conftest.py", "status": "parsed"},
        ]
    }
    assert _allowed_source_paths(inventory) == {"src/core.py"}
