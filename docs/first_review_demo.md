# First-review demo script

## Before the review

1. Pull the latest `main` branch.
2. Activate the existing Conda environment and install backend requirements.
3. Ensure Docker Desktop is running.
4. Build the sandbox image from the repository root:
   `docker build -t codepilot-sandbox:py310 -f docker/sandbox/Dockerfile .`
5. Copy `.env.example` to `.env` and add a valid OpenAI-compatible API key locally. Never commit the key.
6. Start the API:
   `uvicorn app.main:app --reload --app-dir backend`
7. Open `http://127.0.0.1:8000/`.

## Live demo sequence

Use repository path `benchmark_suite`.

1. **Inspect repository.** Show Python files, dependency graph, and any deterministic static findings.
2. **Run sandbox tests.** Expected result: five seeded regression tests fail. Show the failure evidence.
3. **One-shot proposal.** Generate a unified diff. Explain that it is not yet tested.
4. **One-pass verification.** Verify the proposed diff. The candidate runs on a disposable copy; the original repository remains unchanged.
5. **Iterative repair.** Run the bounded repair loop. Show each test result feeding the next model attempt and the final candidate status.
6. **Research comparison.** Explain the three conditions and record the model, attempts, latency, token usage, patch, and test outcome in the results CSV.
7. **Safety boundary.** Show that test files are excluded from patch targets and the sandbox has no network, a read-only repository mount, and resource limits.

## What counts as a successful demo

- The five baseline failures reproduce.
- A candidate patch modifies production code only.
- The full regression suite passes inside Docker for a candidate marked `verified_candidate`.
- The original benchmark files remain unchanged.
- The presentation reports the actual run output, not a predicted success.

## Known limitations to disclose

- The benchmark currently contains five seeded defects and is a pilot dataset.
- The sandbox image contains pytest only; third-party project dependencies need a separately reviewed image.
- LLM tests use mocked provider responses. A live end-to-end model run must be performed with a configured API key before claiming model repair success.
- The local dashboard has no authentication. Keep the development server on localhost.
- Passing tests do not prove correctness; human patch review remains mandatory.
