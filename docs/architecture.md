# CodePilot architecture

## Implemented
The FastAPI layer exposes health, project metadata, and repository inspection endpoints. Configuration is loaded using Pydantic Settings. The LLM service defines a provider-neutral interface; no vendor SDK is called yet.

### Repository Intelligence v1
The inspection endpoint accepts a path relative to a configured workspace root. The scanner discovers Python files while excluding common generated/dependency directories, skips symbolic links, and enforces file-count, file-size, and depth limits. Each source file is parsed with Python's AST module. The result includes functions, async functions, classes, methods, imports, line spans, docstrings, and syntax errors.

No repository code is imported or executed during inspection.

## Intended flow
Repository input -> repository inventory and parsing -> bug hypotheses -> test generation -> candidate patch -> sandboxed test execution -> execution-feedback repair loop -> evidence report.

## Trust boundaries
Repository content and generated code are untrusted. Future execution must use an isolated container with resource limits, restricted filesystem access, no host credentials, and network disabled by default. No patch should be merged automatically.

## Next milestone
Add richer structural analysis and repository context retrieval, then connect LLM analysis and test generation.


## Repository context analysis

Static imports are resolved against the scanned Python modules to produce local dependency edges and per-file external dependency lists. This graph supports later bug localization and retrieval of relevant code context. It does not execute or import project code.


## Static analysis rules

After AST parsing, a deterministic rule visitor reports potential issues with stable rule IDs, severity, confidence, source location, evidence snippet, and recommendation. Initial rules cover mutable default arguments (PY001), bare except (PY002), broad exception handlers (PY003), eval/exec (PY004), and equality comparison with None (PY005). Findings are explicitly hypotheses, not confirmed defects. The inspection response aggregates findings and severity counts while preserving per-file findings.

The static rule engine is isolated in `app.repository.rules`; it receives source text and an already parsed AST and never imports or executes repository code.


## LLM-assisted analysis

A provider-neutral interface is implemented with an OpenAI-compatible chat-completions adapter and a small provider factory. The analysis endpoint passes a bounded source excerpt, dependency edges, and deterministic findings to the model. Repository content is explicitly treated as untrusted input in the system prompt. The model is asked to separate observations from hypotheses and suggest regression tests; it is not allowed to claim test execution or confirmed repair. The API key remains in local environment configuration and is never stored in the repository.


## Sandboxed execution

The test runner invokes a fixed pytest command in a Docker container. It does not accept arbitrary commands. The repository is mounted read-only; the container has no network, a read-only root filesystem, dropped Linux capabilities, no-new-privileges, a non-root user, bounded memory/CPU/PIDs, a temporary filesystem, and a host-side timeout. Docker must be installed and the configured sandbox image must be built before the endpoint can run. The initial image contains pytest only; project-specific dependencies must be supplied through a reviewed image, not fetched at execution time from untrusted project configuration.

The sample discount repository includes a regression test that currently fails because the implementation subtracts the rate as an absolute amount. This is an intentional reproduction fixture, not a passing product test.


## Execution-guided repair loop

The repair endpoint requests a unified diff from the LLM, restricts targets to existing scanned production Python files, rejects additions/deletions/renames and test edits, and applies the candidate only to a disposable copy. The fixed pytest command runs against that copy in the Docker sandbox. Failed test output is returned to the model for a bounded retry. The original repository is never modified by the repair endpoint. A passing candidate is labelled verified against the available tests, not proven correct; a human must review and apply it.


## Local dashboard

A lightweight local browser dashboard is served at `/`. It invokes the same documented API endpoints as the OpenAPI explorer and does not introduce a separate execution path. Keep the development server bound to localhost; the prototype does not include authentication or multi-user access controls.
