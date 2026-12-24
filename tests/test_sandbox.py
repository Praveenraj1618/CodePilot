import subprocess

import pytest

from app.services import sandbox


def test_runner_uses_restricted_docker_flags_and_returns_failure_evidence(monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 1, stdout="1 failed", stderr="assertion failed")

    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)
    result = sandbox.run_repository_tests("buggy_discount")

    assert result["status"] == "failed"
    assert result["exit_code"] == 1
    assert "assertion failed" in result["stderr"]
    command = captured["command"]
    assert "--network" in command and command[command.index("--network") + 1] == "none"
    assert "--read-only" in command
    assert "--cap-drop" in command and command[command.index("--cap-drop") + 1] == "ALL"
    assert "--memory" in command and command[command.index("--memory") + 1] == "256m"
    assert "--pids-limit" in command
    assert captured["kwargs"]["timeout"] > 0


def test_runner_reports_timeout(monkeypatch):
    def fake_run(command, **kwargs):
        raise subprocess.TimeoutExpired(command, timeout=1, output="started")

    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)
    result = sandbox.run_repository_tests("buggy_discount")
    assert result["status"] == "timed_out"
    assert result["exit_code"] is None
    assert result["stdout"] == "started"


def test_runner_reports_missing_docker(monkeypatch):
    def fake_run(command, **kwargs):
        raise FileNotFoundError("docker")

    monkeypatch.setattr(sandbox.subprocess, "run", fake_run)
    with pytest.raises(sandbox.SandboxExecutionError, match="Docker CLI"):
        sandbox.run_repository_tests("buggy_discount")


def test_execute_tests_endpoint_returns_sandbox_evidence(monkeypatch):
    from app.main import app
    from fastapi.testclient import TestClient

    monkeypatch.setattr(
        "app.api.repository_routes.run_repository_tests",
        lambda path: {
            "status": "failed",
            "exit_code": 1,
            "stdout": "1 failed",
            "stderr": "",
            "timeout_seconds": 60,
            "command": "python -m pytest -q",
        },
    )
    response = TestClient(app).post(
        "/api/v1/repositories/execute-tests",
        json={"repository_path": "buggy_discount"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "failed"
    assert body["network"] == "disabled"
    assert body["repository_mount"] == "read-only"
