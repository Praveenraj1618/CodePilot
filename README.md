# CodePilot

**An Agentic AI Framework for Autonomous Software Debugging, Test Generation, and Execution-Guided Code Repair**

CodePilot investigates whether execution feedback and bounded iterative repair can improve the reliability of LLM-generated software fixes.

## Current status
- FastAPI application and environment-based configuration
- Health and project-info endpoints
- Provider-independent LLM service interface (vendor adapter not connected yet)
- GitHub Actions CI and pytest suite
- Repository Intelligence v1: safe Python discovery, AST parsing, symbol/import inventory, and syntax-error reporting

## Run locally (Windows PowerShell)
    conda activate ml
    git pull origin main
    pip install -r backend/requirements.txt
    uvicorn app.main:app --reload --app-dir backend

Open http://127.0.0.1:8000/docs for interactive API documentation.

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
- Repository content is untrusted. Future execution must happen in a restricted sandbox/container with network disabled by default.

## Research direction
Compare one-shot LLM patch generation, LLM patch generation with test execution, and bounded iterative repair using execution feedback. Candidate metrics include reproduced-bug rate, verified repair rate, regression rate, repair time, token/API cost, and evidence quality.

Passing tests are evidence, not proof of correctness. Human approval will be required before applying or merging generated patches.


## Repository context analysis

The inspection response also includes a static local-module dependency graph. Imports that resolve to scanned Python files are reported as local dependency edges; unresolved imports are retained as external dependencies. This is static metadata only and does not import modules.
