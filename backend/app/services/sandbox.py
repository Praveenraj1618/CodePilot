"""Execute repository pytest suites inside a constrained Docker container."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.repository.scanner import RepositoryScanError, _resolve_repository


IGNORED_COPY_ITEMS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    "node_modules", ".pytest_cache", ".mypy_cache", ".tox", "dist", "build",
}


def copy_repository_for_sandbox(source: Path, destination: Path) -> None:
    """Create a bounded, secret-filtered copy for untrusted test execution."""
    copied_files = 0
    copied_bytes = 0
    max_files = 500
    max_total_bytes = 50_000_000
    max_file_bytes = 10_000_000
    max_depth = 16

    def ignore(directory: str, names: list[str]) -> set[str]:
        ignored = set()
        current = Path(directory)
        depth = len(current.relative_to(source).parts)
        for name in names:
            candidate = current / name
            sensitive = (
                name == ".env"
                or (name.startswith(".env.") and name != ".env.example")
                or name in {".netrc", ".npmrc", ".pypirc", "credentials.json", "id_rsa", "id_ed25519"}
                or candidate.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}
            )
            too_deep = candidate.is_dir() and depth >= max_depth
            if name in IGNORED_COPY_ITEMS or candidate.is_symlink() or sensitive or too_deep:
                ignored.add(name)
        return ignored

    def copy_file(src: str, dst: str, *, follow_symlinks: bool = True):
        nonlocal copied_files, copied_bytes
        size = Path(src).stat().st_size
        copied_files += 1
        copied_bytes += size
        if size > max_file_bytes or copied_files > max_files or copied_bytes > max_total_bytes:
            raise SandboxExecutionError("Repository exceeds the sandbox copy limits (500 files / 50 MB total / 10 MB per file).")
        return shutil.copy2(src, dst, follow_symlinks=False)

    shutil.copytree(source, destination, ignore=ignore, symlinks=False, copy_function=copy_file)
    for current, directories, filenames in os.walk(destination):
        os.chmod(current, 0o755)
        for filename in filenames:
            candidate = Path(current) / filename
            if not candidate.is_symlink():
                os.chmod(candidate, 0o644)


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
    """Resolve, sanitize-copy, and execute a repository's pytest suite in Docker."""
    root = _resolve_repository(repository_path)
    with tempfile.TemporaryDirectory(prefix="codepilot-tests-") as temporary:
        os.chmod(temporary, 0o755)
        candidate = Path(temporary) / "repository"
        copy_repository_for_sandbox(root, candidate)
        return run_tests_in_directory(str(candidate))
