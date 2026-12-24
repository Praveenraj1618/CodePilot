# Controlled repair benchmark

This fixture contains five seeded semantic defects with explicit expected behavior:
1. Fractional discount rate is subtracted as an absolute amount.
2. Empty-list average raises instead of returning the documented zero.
3. Adult boundary excludes age 18.
4. Sorting mutates the caller's input list.
5. Celsius-to-Fahrenheit conversion uses the wrong offset.

The tests are intentionally failing before repair. Do not modify tests to obtain a passing result. CodePilot's patch validator permits edits to existing production Python files only.

This is a small controlled pilot benchmark, not a representative sample of all software defects. Record each experiment's model/provider, configuration, attempt count, wall-clock time, patch, test output, and whether the patch passed the full suite.
