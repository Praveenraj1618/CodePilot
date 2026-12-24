# CodePilot architecture

## Implemented system

CodePilot is a Python-first FastAPI application with a local browser dashboard at `/` and OpenAPI documentation at `/docs`. Configuration is loaded through Pydantic Settings and local environment variables. The model integration uses a provider-neutral interface with an OpenAI-compatible chat-completions adapter.

### Repository intelligence

The inspection endpoint accepts a path relative to the configured workspace root. The scanner discovers Python files, excludes common dependency/build/cache directories and symbolic links, and enforces file-count, file-size, and directory-depth limits. Source is parsed with Python's AST module. The response includes functions, async functions, classes, methods, imports, line spans, docstrings, syntax errors, and per-file status.

Static imports are resolved against scanned modules to produce local dependency edges and per-file external dependency lists. No repository code is imported or executed during static inspection.

### Static issue detection

A deterministic AST rule visitor reports potential issues with stable rule IDs, severity, confidence, path, line/column, evidence snippet, and recommendation. The initial rules are:

- PY001: mutable default arguments.
- PY002: bare except clauses.
- PY003: broad exception handlers.
- PY004: dynamic execution through eval/exec.
- PY005: equality comparison with None.

Findings are hypotheses, not confirmed defects. The rule engine receives source text and an already parsed AST; it never imports or executes repository code.

### LLM-assisted analysis and patch generation

The analysis endpoint passes bounded source excerpts, dependency edges, and deterministic findings to the configured model. Repository source and comments are treated as untrusted input. The model is instructed to separate observations from hypotheses and recommend tests rather than invent execution results.

The one-shot patch endpoint requests a unified diff and validates that it changes only existing scanned production Python files. Test files, configuration, workflows, documentation, additions, deletions, renames, file-mode changes, and binary patches are rejected.

### Experimental repair strategies

The API exposes three comparison conditions:

1. `/propose-patch`: generate one candidate without executing tests.
2. `/propose-patch` followed by `/verify-patch`: generate once and execute the candidate once, without model feedback.
3. `/repair`: generate a candidate, execute tests, feed failure output back to the model, and retry within a bounded attempt limit.

The repair workflow applies patches only to disposable copies. It never changes the original repository. A `verified_candidate` has passed the available test suite in the sandbox; it is not proof of correctness. A human must review and manually apply any patch.

### Sandboxed execution and trust boundaries

The runner invokes only a fixed pytest command; callers cannot submit arbitrary shell commands. Before execution, the repository is copied to a temporary workspace. The copy excludes symbolic links, common local secret files, dependency/build caches, and is bounded by file-count, file-size, total-size, and depth limits.

The Docker container uses:
- Networking disabled.
- A read-only repository mount and read-only container root filesystem.
- A non-root user, dropped capabilities, and no-new-privileges.
- Bounded memory, CPU, process count, temporary storage, and host-side timeout.
- A pytest-only image; dependencies are not installed from untrusted repository configuration at runtime.

The original repository is not mounted into the sandbox. The local dashboard has no authentication and must remain bound to localhost. Docker is a defense-in-depth boundary, not a guarantee against every container escape or host misconfiguration.

### Benchmark and evaluation

The pilot benchmark contains five seeded semantic defects and regression tests. GitHub Actions verifies that all five tests fail on the baseline. A separately authored control patch is applied to a disposable single-bug sample and verified to pass in Docker. This control patch validates the sandbox's success path; it is not an LLM-generated experimental result.

The research protocol compares one-shot generation, one-pass execution, and iterative repair. Metrics include bug localization accuracy, test reproduction rate, verified repair rate, regression rate, elapsed time, token usage, model latency, and reviewer-scored evidence quality.

## End-to-end flow

Repository input → safe inventory and dependency graph → deterministic findings → LLM hypotheses and test suggestions → patch proposal → patch validation → disposable copy → sandboxed pytest → feedback and bounded retry → evidence report.

## Current limitations and next work

- Python-first; additional languages are outside the first-review scope.
- The sandbox image contains pytest only; project-specific dependencies need separately reviewed images.
- The benchmark is a five-defect pilot and is not representative of production bugs.
- A live model-backed repair run and repeated experimental comparisons must be recorded before making repair-performance claims.
- Authentication, multi-user access, and deployment hardening are not implemented.
