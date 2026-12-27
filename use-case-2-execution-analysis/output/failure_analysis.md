# Failure Analysis — User Registration Test Run

> - **Data source:** `input/execution_report.csv` (synthetic data)
> - **Failures analysed:** 8 of 20 test cases (40.0%)
> - **Important:** A repeated error message is evidence of a repeated **symptom**, not proof of a common **root cause**. All root-cause statements below are hypotheses.

---

## 1. All Failures

| Test case | Test name | Requirement | Environment | Date | Duration (s) | Error message |
|---|---|---|---|---|---:|---|
| TC-002 | Registration with missing name | FR-002 | QA | 2026-12-20 | 0.8 | Name field validation message missing |
| TC-004 | Registration with duplicate email | FR-004 | QA | 2026-12-20 | 1.1 | Duplicate email validation message missing |
| TC-007 | Registration with invalid details | FR-007 | QA | 2026-12-20 | 0.7 | Validation message missing |
| TC-010 | Registration with whitespace-only name | FR-002 | QA | 2026-12-20 | 0.9 | Name field validation message missing |
| TC-012 | Registration with existing email | FR-004 | QA | 2026-12-21 | 1.2 | Duplicate email validation message missing |
| TC-015 | Registration with missing required fields | FR-007 | QA | 2026-12-21 | 0.8 | Validation message missing |
| TC-016 | Registration performance under normal load | NFR-001 | QA | 2026-12-21 | 3.8 | Response time exceeded 3 seconds |
| TC-018 | Registration with invalid email in staging | FR-003 | Staging | 2026-12-21 | 1.0 | Email validation message missing |

Every failed record has an error message, and no passed or skipped record has one.

---

## 2. Exact Error-Message Groups

Each exact message is kept as its own group.

| Group | Error message (exact) | Count | Test cases | Requirement | Environment |
|---|---|---:|---|---|---|
| A | Name field validation message missing | 2 | TC-002, TC-010 | FR-002 | QA |
| B | Duplicate email validation message missing | 2 | TC-004, TC-012 | FR-004 | QA |
| C | Validation message missing | 2 | TC-007, TC-015 | FR-007 | QA |
| D | Email validation message missing | 1 | TC-018 | FR-003 | Staging |
| E | Response time exceeded 3 seconds | 1 | TC-016 | NFR-001 | QA |

- **Three repeated groups (A, B, C)**, each with exactly two failures (6 failures in total).
- **Two single occurrences (D, E).**
- Within each repeated group, both failures map to the same requirement.

---

## 3. Broader Symptom Family: Missing Validation Message

Seven of the eight failures (groups A–D) describe a validation message that was expected but not shown.

| Strength of evidence | Test cases | Reason |
|---|---|---|
| **Stronger** — message names the specific field or check | TC-002, TC-010 (name), TC-004, TC-012 (duplicate email), TC-018 (email) | The message says which validation is missing |
| **Weaker** — generic message | **TC-007, TC-015** | "Validation message missing" does not say which field or rule failed, so it is less certain that these belong to the same family |

**Interpretation limits:**
- This family describes a **shared kind of symptom** only.
- It does **not** show that the seven failures share a cause. They involve four different requirements (FR-002, FR-003, FR-004, FR-007) and two environments.
- TC-016 (performance) is a different kind of failure and is not part of this family.

---

## 4. Affected Requirements

| Requirement | Failed / total | Failed test cases | Passed test cases | Notes |
|---|---|---|---|---|
| FR-002 | 2 / 2 | TC-002, TC-010 | — | Both failures share message A |
| FR-007 | 2 / 2 | TC-007, TC-015 | — | Both share generic message C |
| FR-004 | 2 / 3 | TC-004, TC-012 | TC-019 (Staging) | Failed in QA, passed in Staging |
| FR-003 | 1 / 3 | TC-018 (Staging) | TC-003, TC-011 (QA) | Passed in QA, failed in Staging |
| NFR-001 | 1 / 2 | TC-016 | TC-008 | Performance threshold exceeded |

**Not failing, but not covered either:** NFR-002 (TC-009, TC-020) is **untested**. Both of its tests were skipped. It is **not** a confirmed failure.

---

## 5. Environment-Specific Observations

| Requirement | QA result | Staging result | Observation |
|---|---|---|---|
| FR-004 (duplicate email) | TC-004 FAIL, TC-012 FAIL | TC-019 PASS | Fails in QA only |
| FR-003 (invalid email) | TC-003 PASS, TC-011 PASS | TC-018 FAIL | Fails in Staging only |
| FR-001 (valid registration) | TC-001 PASS | TC-017 PASS | Consistent |

- Staging has only 3 records and covers only FR-001, FR-003 and FR-004, so these observations are indicative, not conclusive.
- The tests run in each environment are different test cases (different IDs and names), so they are not identical re-runs. The actual test inputs are not recorded in the report.
- TC-009 and TC-020 (skipped) have an invalid environment value (`Not Run`) and are left out of the environment comparison. TC-020's environment is not inferred from its name.

---

## 6. Performance Failure (NFR-001)

| Test case | Test name | Duration (s) | Result |
|---|---|---:|---|
| TC-008 | Registration performance check | 2.4 | PASS |
| TC-016 | Registration performance under normal load | 3.8 | FAIL — "Response time exceeded 3 seconds" |

- The 3 s threshold comes from the error message. No requirement text is available to confirm it.
- It is unknown whether `duration_seconds` (3.8) is the measured response time or the total test duration.
- The two tests have different IDs, names and dates, so TC-016 cannot be treated as a repeat of TC-008.

---

## 7. Direct Observations (from the report)

1. 8 of 20 test cases failed. All failures were in QA except TC-018 (Staging).
2. Three exact error messages each appear twice (groups A, B, C); two appear once (D, E).
3. Seven failures report a missing validation message; TC-007 and TC-015 use a generic wording.
4. FR-002 and FR-007 failed in all executed tests.
5. FR-004 failed in QA (2/2) and passed in Staging (1/1).
6. FR-003 passed in QA (2/2) and failed in Staging (1/1).
7. TC-016 failed with the longest duration in the dataset (3.8 s).

## 8. Hypotheses (unconfirmed — need further evidence)

| # | Hypothesis | Based on | Evidence that would weaken it |
|---|---|---|---|
| H1 | Name-field validation messages (FR-002) may not be implemented or shown in QA | Group A, 2/2 failures | Logs or screenshots showing the message was shown but not detected by the test |
| H2 | Duplicate-email handling (FR-004) may differ between QA and Staging (for example in build, configuration, or test data) | Group B fails in QA; TC-019 passes in Staging | Same build and configuration confirmed in both environments |
| H3 | Email-format validation (FR-003) may differ between Staging and QA, or TC-018 used input that the QA tests did not cover | TC-018 fails; TC-003, TC-011 pass | Re-running TC-018's input in QA with the same result |
| H4 | FR-007 failures may be related to the field-specific failures, or may be independent | Generic message C | More detailed error output for TC-007, TC-015 |
| H5 | The missing-message symptoms may come from separate defects, a shared validation/messaging component, or a test-script problem (for example how messages are located on screen) | Symptom family across 4 requirements | Code or component ownership details; manual reproduction |
| H6 | The TC-016 performance failure may reflect environment load, data volume, or a real regression | One failure at 3.8 s | Repeat runs; server-side timing; load conditions |

None of these hypotheses is confirmed by the available data.

## 9. Evidence Needed to Confirm or Rule Out

- Application and test logs, stack traces, and screenshots for each failed test.
- Build/version and configuration for QA and Staging at the time of execution.
- Exact test inputs and expected messages for each test case.
- Requirement descriptions for FR-002, FR-003, FR-004, FR-007 and NFR-001.
- Re-runs of failed tests, to tell consistent failures from intermittent ones.
- Detailed error output for TC-007 and TC-015 to identify which validation failed.
- A definition of what `duration_seconds` measures.

---

## 10. Limitations

- One run per test case; repeatability is unknown.
- Small Staging sample (3 records).
- Error messages are short summaries with no supporting detail.
- No requirement text is available to confirm expected behaviour or thresholds.
- Data is synthetic.
