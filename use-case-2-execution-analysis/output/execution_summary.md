# Execution Summary — User Registration Test Run

> - **Data source:** `input/execution_report.csv` (synthetic data, 20 records)
> - **Execution dates:** 2026-12-20 and 2026-12-21
> - **Recorded environments:** QA, Staging, plus 2 records with an invalid environment value (`Not Run`)
> - **Method:** Metrics calculated with a read-only script and independently cross-checked with a second tool. No tests were executed and the input file was not modified.

---

## 1. Key Findings

| Result | Count | % of 20 |
|---|---:|---:|
| Passed | 10 | 50.0% |
| Failed | 8 | 40.0% |
| Skipped | 2 | 10.0% |

1. **Half of all test cases passed** (10/20), 40% failed (8/20), and 10% were skipped (2/20).
2. **FR-002 and FR-007 failed in every executed test** (2/2 each).
3. **Seven of the eight failures report a missing validation message.** Two of those (TC-007, TC-015) use a generic message, so the evidence for grouping them is weaker. A shared symptom does not prove a shared root cause.
4. **Environment-specific observations:** FR-004 failed in QA but passed in Staging; FR-003 passed in QA but failed in Staging. These are based on very small samples.
5. **One performance failure:** NFR-001, TC-016, recorded duration 3.8 s, with the error message "Response time exceeded 3 seconds".
6. **NFR-002 (password storage, a security requirement) is untested.** Both of its tests were skipped, so there is no evidence either way.

See `failure_analysis.md` for details, `recommendations.md` for prioritized next steps, and `data_quality_report.md` for input issues.

---

## 2. Overall Metrics

| Metric | Count | % of all test cases (20) |
|---|---:|---:|
| Total test cases | 20 | 100.0% |
| Passed | 10 | 50.0% |
| Failed | 8 | 40.0% |
| Skipped | 2 | 10.0% |

Skipped tests are reported separately and are **not** counted as passed or failed.

**Supplementary view (executed tests only, 18):** Pass 10 (55.6%) · Fail 8 (44.4%).
This view excludes the 2 skipped tests and should not be read as the overall pass rate.

---

## 3. Results by Environment

| Environment | Records | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| QA | 15 | 8 | 7 | 0 |
| Staging | 3 | 2 | 1 | 0 |
| Unknown — recorded as `Not Run` (invalid value) | 2 | 0 | 0 | 2 |

- TC-009 and TC-020 have `Not Run` in the `environment` column. Their environment is treated as **unknown**. TC-020's test name mentions "staging", but the environment is not inferred from the name.
- Staging has only 3 records, so QA-vs-Staging comparisons are indicative only.

---

## 4. Results by Execution Date

| Date | Records | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| 2026-12-20 | 10 | 5 | 4 | 1 |
| 2026-12-21 | 10 | 5 | 4 | 1 |

**No trend is claimed.** The data covers only two dates, the counts are identical on both days, and each record is a different test case (no test was re-run across dates). The two days are therefore not directly comparable.

---

## 5. Requirement Coverage

| Requirement | Test cases | Passed | Failed | Skipped | Status |
|---|---|---:|---:|---:|---|
| FR-001 | TC-001, TC-017 | 2 | 0 | 0 | All executed tests passed |
| FR-002 | TC-002, TC-010 | 0 | 2 | 0 | All executed tests failed |
| FR-003 | TC-003, TC-011, TC-018 | 2 | 1 | 0 | Partially failing (failure in Staging only) |
| FR-004 | TC-004, TC-012, TC-019 | 1 | 2 | 0 | Partially failing (failures in QA only) |
| FR-005 | TC-005, TC-013 | 2 | 0 | 0 | All executed tests passed (TC-013 mapping flagged for review) |
| FR-006 | TC-006, TC-014 | 2 | 0 | 0 | All executed tests passed |
| FR-007 | TC-007, TC-015 | 0 | 2 | 0 | All executed tests failed |
| NFR-001 | TC-008, TC-016 | 1 | 1 | 0 | Partially failing (performance) |
| NFR-002 | TC-009, TC-020 | 0 | 0 | 2 | **Untested** — no execution evidence |

- **9 requirements** are referenced in total.
- **5 requirements** have at least one failure: FR-002, FR-003, FR-004, FR-007, NFR-001.
- **3 requirements** passed every executed test: FR-001, FR-005, FR-006.
- **1 requirement** is untested: NFR-002 (password storage). This is not a confirmed failure; it has no evidence either way.

---

## 6. Execution Duration Overview

| Scope | Tests | Min (s) | Max (s) | Mean (s) | Median (s) |
|---|---:|---:|---:|---:|---:|
| All executed tests | 18 | 0.7 | 3.8 | 1.31 | 1.15 |
| Functional tests (FR-*) | 16 | 0.7 | 1.5 | 1.09 | 1.10 |

- The two performance tests (NFR-001) took the longest: TC-008 at 2.4 s (passed) and TC-016 at 3.8 s (failed with "Response time exceeded 3 seconds").
- No functional test stands out; all fall between 0.7 s and 1.5 s.
- Skipped tests are recorded with 0 s duration and are excluded, because 0 is a placeholder rather than a measurement.
- It is not documented whether `duration_seconds` is total test duration or the measured system response time (see `data_quality_report.md`).

---

## 7. Limitations

- Small dataset: 20 records, 2 dates, only 3 Staging records.
- Each test case was run once, so failures cannot be checked for being intermittent or consistent.
- No logs, stack traces, build versions, run IDs, screenshots, or requirement descriptions are available.
- Skip reasons are not recorded.
- Two records have an invalid environment value (`Not Run`).
- All data is synthetic.
