# First-review status

Last updated: 2026-12-24

## Implemented

- FastAPI service, environment configuration, health and project metadata.
- Local browser dashboard and OpenAPI docs.
- Safe Python repository scanner with AST inventory and syntax-error reporting.
- Static dependency graph and five deterministic AST rules.
- OpenAI-compatible provider adapter with token and latency metadata.
- LLM-assisted repository analysis and one-shot patch proposal.
- Single-pass patch verification and bounded execution-guided iterative repair.
- Unified diff validation restricts edits to existing production Python files and rejects test/config/docs/workflow changes, file additions/deletions/renames, and mode changes.
- Docker test runner with network disabled, read-only mount/root filesystem, non-root user, dropped capabilities, resource limits, and timeout.
- Five seeded semantic bugs plus a separate single-bug demo fixture.
- GitHub Actions backend tests and Docker baseline-reproduction job.
- Research protocol and experiment results template.

## Latest automated validation

- GitHub Actions run #126 passed both jobs.
- Backend suite: 37 passed, 2 dependency deprecation warnings.
- Docker CI reproduced the single-bug baseline failure and all five benchmark failures.
- Docker CI applied the manually reviewed control patch to a disposable copy and confirmed its regression test passed.
- The control patch is a sandbox check, not an LLM-generated experimental result.

## Not yet evidenced

- A live LLM call with a real API key.
- A successful live model-generated repair on the five-case benchmark.
- Repeated experiment runs sufficient for generalizable research claims.
- Support for arbitrary project dependencies in the sandbox image.
- Authentication or multi-user deployment hardening.

## First-review acceptance criteria

1. Latest GitHub Actions run is green for both backend tests and Docker baseline reproduction.
2. Local dashboard starts and all API routes respond.
3. Five seeded benchmark failures reproduce inside Docker.
4. At least one live model-generated candidate is reviewed and verified against the full test suite, or the live-run blocker is clearly disclosed.
5. Research comparisons are reported from actual recorded runs only.
6. Slides and documentation clearly separate implemented functionality, measured evidence, and planned work.

## Immediate setup dependency

A valid API key for an OpenAI-compatible provider is required for live analysis, patch proposal, and repair. The repository default is OpenAI-compatible; the model and base URL can be changed in the local `.env`. Keep secrets out of Git and chat.
