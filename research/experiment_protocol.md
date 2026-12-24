# CodePilot first-review experiment protocol

## Research question

Can execution-guided iterative code repair improve the reliability of LLM-generated software fixes compared with one-shot patch generation and patch generation followed by a single test run?

## Experimental conditions

Use the same model, model version, prompt context, temperature, repository snapshot, and test suite for all conditions. Record any unavoidable differences.

| Condition | Workflow | CodePilot endpoint |
|---|---|---|
| A: One-shot | Generate one patch; do not execute tests or provide feedback. | `POST /api/v1/repositories/propose-patch` |
| B: Patch + execution | Generate one patch, then run the existing tests once on a disposable copy. No repair retry. | `propose-patch` then `POST /api/v1/repositories/verify-patch` |
| C: Iterative repair | Generate a patch, execute tests, feed failures back, and retry within the configured attempt limit. | `POST /api/v1/repositories/repair` |

All candidate patches are restricted to existing production Python files. Tests are not patch targets. The original benchmark repository is never modified by these endpoints.

## Current pilot dataset

`sample_repositories/benchmark_suite` contains five seeded semantic defects with explicit expected behavior:
- Percentage discount arithmetic.
- Empty-list average behavior.
- Age-18 boundary condition.
- Input mutation in a sorting helper.
- Celsius-to-Fahrenheit conversion.

`sample_repositories/buggy_discount` is a separate single-bug demonstration fixture.

The pilot dataset is intentionally small. Five seeded defects support a first-review demonstration and pipeline validation, not broad claims about real-world repair performance. Expand the dataset with independently reviewed bugs before drawing general conclusions.

## Procedure

1. Pin the repository commit SHA and record the model/provider/model version.
2. Confirm the baseline test suite fails on the seeded defects before repair.
3. Run each condition against the same clean repository snapshot.
4. Save the complete candidate diff, test stdout/stderr, status, attempt count, and elapsed time.
5. Repeat each condition at least five times per defect if API budget permits; model output can vary between runs.
6. Have a reviewer score whether the patch addresses the seeded root cause and whether its evidence is adequate.
7. Do not count a patch as successful if it changes tests, suppresses failures, or breaks previously passing tests.

## Metrics

- **Bug localization accuracy:** proportion of seeded defects for which the system identifies the correct function/file and relevant behavior.
- **Test reproduction rate:** proportion of seeded defects whose supplied regression test fails before repair.
- **Verified repair rate:** proportion of candidate patches that pass the full benchmark test suite in the isolated sandbox.
- **Regression rate:** proportion of patches that cause previously passing tests to fail.
- **Repair time:** elapsed time from request submission to final candidate result.
- **API cost:** input/output tokens and estimated cost, captured from provider usage metadata or provider dashboard. Do not estimate missing token counts.
- **Evidence quality:** reviewer score (0-2): 0 = unsupported, 1 = plausible but incomplete, 2 = directly supported by source/test evidence.

## Interpretation rules

- Passing tests are evidence, not proof of correctness.
- A model's explanation is not execution evidence.
- A patch that only passes by weakening tests is a failure.
- Report both per-defect outcomes and aggregate results.
- Report failed runs and missing API usage data; do not silently discard them.
- Do not claim statistical significance from this small pilot.

## First-review expected evidence

- Working API routes and interactive OpenAPI docs.
- CI passing for backend unit/integration tests.
- Docker sandbox image build and baseline failure reproduction in CI.
- Five controlled benchmark defects with regression tests.
- A repeatable three-condition comparison protocol.
- At least one end-to-end repair run using a configured API key before presenting any model repair success claim.


## Sandbox control patch

`research/fixtures/discount_fix.patch` is a manually reviewed control patch for the separate single-bug discount fixture. CI applies it to a disposable copy and confirms the regression test passes in Docker. This validates the sandbox's successful-execution path; it is not an LLM-generated result and must not be counted as an experimental repair run.
