# CodePilot

**An Agentic AI Framework for Autonomous Software Debugging, Test Generation, and Execution-Guided Code Repair**

CodePilot investigates whether execution feedback and bounded iterative repair can improve the reliability of LLM-generated software fixes.

## Current status

- FastAPI backend, local browser dashboard, and OpenAPI documentation
- Safe Python AST inventory, syntax-error reporting, and static local dependency graph
- Five deterministic static-analysis rules with evidence-backed potential findings
- OpenAI-compatible LLM adapter with token and latency metadata
- LLM-assisted repository analysis and one-shot patch proposal
- One-pass patch verification and bounded execution-guided repair
- Docker pytest sandbox with network disabled, read-only mounts, non-root execution, resource limits, and timeouts
- Five seeded benchmark defects; CI reproduces all five baseline failures and verifies a known-good control patch
- GitHub Actions backend tests and Docker sandbox checks
- Research protocol, results template, and first-review demo documentation

A live model-backed repair result still requires a locally configured API key and must be recorded before it is presented as an experimental result.

## Run locally (Windows PowerShell)
    conda activate ml
    git pull origin main
    pip install -r backend/requirements.txt
    uvicorn app.main:app --reload --app-dir backend

Open http://127.0.0.1:8000/docs for interactive API documentation.


## API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /` | Local dashboard |
| `GET /health` | Health check |
| `GET /docs` | Interactive OpenAPI docs |
| `POST /api/v1/repositories/inspect` | AST inventory, dependency graph, static findings |
| `POST /api/v1/repositories/analyze` | LLM hypotheses and regression-test suggestions |
| `POST /api/v1/repositories/propose-patch` | Single-shot patch proposal |
| `POST /api/v1/repositories/verify-patch` | Test a supplied patch once on a disposable copy |
| `POST /api/v1/repositories/execute-tests` | Run repository pytest suite in the sandbox |
| `POST /api/v1/repositories/repair` | Bounded execution-guided repair loop |

## Inspect the included sample
POST to /api/v1/repositories/inspect with JSON body:
    {"repository_path": "buggy_discount"}

The path is relative to sample_repositories/ by default. The response includes Python files, functions, classes, imports, syntax errors, and scan counts.

PowerShell example:
    Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/repositories/inspect -ContentType "application/json" -Body '{"repository_path":"buggy_discount"}'

## Safety boundaries
- Repository paths are restricted to the configured workspace root.
- The scanner skips common dependency/build/cache directories and symbolic links.
- File count, file size, and directory depth are bounded by configuration.
- Python source is parsed with ast; it is never imported or executed.
- Repository content is untrusted. Test execution happens only in the restricted Docker sandbox. The runner copies the repository, excludes local secret files and symlinks, and enforces copy-size/depth limits.

## Research direction
Compare one-shot LLM patch generation, LLM patch generation with test execution, and bounded iterative repair using execution feedback. Candidate metrics include reproduced-bug rate, verified repair rate, regression rate, repair time, token/API cost, and evidence quality.

Passing tests are evidence, not proof of correctness. Human approval will be required before applying or merging generated patches.


## Repository context analysis

The inspection response also includes a static local-module dependency graph. Imports that resolve to scanned Python files are reported as local dependency edges; unresolved imports are retained as external dependencies. This is static metadata only and does not import modules.


## Static bug detection

Repository inspection now runs deterministic AST rules against every successfully parsed Python file. Findings include a rule ID, severity, confidence, path, line/column, source evidence, and a suggested next step. Initial rules detect mutable default arguments, bare/broad exception handlers, dynamic `eval()`/`exec()` calls, and equality comparisons with `None`.

All results are labelled `potential_issue`, not confirmed bugs. Static rules are heuristics and may produce false positives. CodePilot does not execute inspected code.

Try the dedicated demonstration repository by posting `{"repository_path":"static_findings"}` to `/api/v1/repositories/inspect`. The response includes a top-level `findings` list and severity counts in `summary`.


## LLM-assisted analysis

CodePilot includes an OpenAI-compatible chat-completions adapter. Copy `.env.example` to `.env`, add your API key locally, and keep `.env` out of Git:

    LLM_PROVIDER=openai
    LLM_API_KEY=your-key
    LLM_MODEL=gpt-4o-mini
    LLM_BASE_URL=https://api.openai.com/v1

Never paste API keys into issues, commits, or chat. The key is read from the local environment.

Use `POST /api/v1/repositories/analyze` with `{"repository_path":"static_findings"}`. CodePilot combines deterministic findings with bounded source context and asks the model for prioritized hypotheses and regression-test suggestions. This endpoint is advisory: it does not execute code, generate a patch, or claim a repair was verified. Without a configured API key, the endpoint returns HTTP 503 while static inspection remains available.


## Sandboxed test execution

Build the isolated runner image once:

    docker build -t codepilot-sandbox:py310 -f docker/sandbox/Dockerfile .

Then call `POST /api/v1/repositories/execute-tests` with `{"repository_path":"buggy_discount"}`. CodePilot runs only `python -m pytest -q`; callers cannot submit arbitrary shell commands. The repository is mounted read-only, networking is disabled, and the container has memory, CPU, process-count, filesystem, capability, and wall-clock limits.

The included discount example has an intentionally failing regression test. The endpoint should return `status: failed` with the assertion output. This is the baseline reproduction that a later repair step must turn green. The sandbox image currently includes pytest only; repositories needing third-party dependencies require an explicitly reviewed, pinned sandbox image rather than installing packages from untrusted repository files at runtime.


## Execution-guided repair

Use `POST /api/v1/repositories/repair` with `{"repository_path":"buggy_discount"}`. CodePilot asks the configured model for a unified diff, validates that it only changes already-scanned production Python files, applies it to a disposable copy, and runs the repository's pytest suite in the Docker sandbox. Failed test output is fed back for another bounded attempt (`MAX_REPAIR_ATTEMPTS`, capped at five).

A `verified_candidate` means the candidate passed the available test suite in the disposable sandbox. It is not proof of correctness. The original repository is never modified by this endpoint; inspect and apply the returned patch manually after review. Tests, configuration, docs, and workflows are not valid patch targets.


## Local dashboard

Start the API and open http://127.0.0.1:8000/. The dashboard can inspect a repository, request LLM analysis, generate a one-shot patch, run tests in Docker, verify a patch once, or run the bounded iterative repair loop. The OpenAPI explorer remains available at http://127.0.0.1:8000/docs.

## Research comparison

The three experimental conditions and scoring procedure are documented in [research/experiment_protocol.md](research/experiment_protocol.md). Use [research/results_template.csv](research/results_template.csv) to record runs. The current benchmark has five seeded defects; do not present the pilot as broad evidence of general repair performance.


## First review

- Live demo checklist: [docs/first_review_demo.md](docs/first_review_demo.md)
- Readiness and known gaps: [docs/first_review_status.md](docs/first_review_status.md)
- Experiment methodology: [research/experiment_protocol.md](research/experiment_protocol.md)


On Windows PowerShell, after `conda activate ml`, you can start the local API and build the sandbox with:

    .\scripts\start_codepilot.ps1

The script checks Docker, installs backend requirements, creates `.env` from the example if needed, builds the sandbox image, and starts Uvicorn.
