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
