"""Execute repository pytest suites inside a constrained Docker container."""
from __future__ import annotations

import subprocess
import time
from typing import Any

from app.core.config import get_settings
from app.repository.scanner import RepositoryScanError, _resolve_repository


class SandboxExecutionError(RuntimeError):
    """Raised when the Docker sandbox cannot be started."""


def run_tests_in_directory(root_path: str) -> dict[str, Any]:
    """Run pytest in a trusted, internally-created directory inside Docker."""
    from pathlib import Path

    started = time.perf_counter()
    root = Path(root_path).resolve(strict=True)
    if not root.is_dir():
        raise SandboxExecutionError("Sandbox test target must be a directory.")
    settings = get_settings()
    command = [
        "docker", "run", "--rm",
        "--network", "none",
        "--memory", "256m",
        "--cpus", "1.0",
        "--pids-limit", "64",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "65534:65534",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--mount", f"type=bind,source={root},target=/workspace,readonly",
        "--workdir", "/workspace",
        settings.sandbox_image,
        "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=settings.sandbox_timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return {
            "status": "timed_out",
            "exit_code": None,
            "stdout": stdout[-20000:],
            "stderr": stderr[-20000:],
            "timeout_seconds": settings.sandbox_timeout_seconds,
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
            "command": "python -m pytest -q",
        }
    except FileNotFoundError as exc:
        raise SandboxExecutionError("Docker CLI was not found. Install and start Docker Desktop.") from exc
    except OSError as exc:
        raise SandboxExecutionError("Docker sandbox could not be started.") from exc

    if result.returncode == 125:
        raise SandboxExecutionError(
            "Docker could not start the sandbox. Build the image with: "
            "docker build -t codepilot-sandbox:py310 -f docker/sandbox/Dockerfile ."
        )
    return {
        "status": "passed" if result.returncode == 0 else "failed",
        "exit_code": result.returncode,
        "stdout": (result.stdout or "")[-20000:],
        "stderr": (result.stderr or "")[-20000:],
        "timeout_seconds": settings.sandbox_timeout_seconds,
        "elapsed_ms": round((time.perf_counter() - started) * 1000),
        "command": "python -m pytest -q",
    }


def run_repository_tests(repository_path: str) -> dict[str, Any]:
    """Resolve a workspace repository and execute its pytest suite in Docker."""
    root = _resolve_repository(repository_path)
    return run_tests_in_directory(str(root))
