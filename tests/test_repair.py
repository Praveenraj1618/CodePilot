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
