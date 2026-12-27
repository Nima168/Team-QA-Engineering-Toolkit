# Recommendations — User Registration Test Run

> - **Based on:** `execution_summary.md`, `failure_analysis.md`, `data_quality_report.md`
> - These are **investigation and follow-up actions**. They do not assume any root cause is confirmed.

---

## 1. How Priorities Were Assigned

| Priority | Criteria |
|---|---|
| **P1 — High** | Requirement failed in all executed tests, a repeated failure, or a security requirement with no execution evidence |
| **P2 — Medium** | Partial or environment-specific failures, or a single non-functional failure |
| **P3 — Low** | Data-quality, traceability, and reporting improvements that make future analysis more reliable |

---

## 2. P1 — High Priority

### R1. Investigate FR-002 name-field validation failures
- **Test cases:** TC-002, TC-010 (QA, 2026-12-20)
- **Evidence:** 2/2 failures, same exact message: "Name field validation message missing".
- **Actions:**
  1. Reproduce manually in QA with missing and whitespace-only names.
  2. Collect logs and screenshots to confirm whether the message is missing or simply not detected by the test.
  3. Check whether the two failures share a cause; do not assume they do.

### R2. Investigate FR-007 generic validation failures
- **Test cases:** TC-007, TC-015 (QA)
- **Evidence:** 2/2 failures with a generic message: "Validation message missing".
- **Actions:**
  1. Get more detailed error output to identify which field or rule failed.
  2. Improve the test's error reporting so it names the specific validation.
  3. Only after that, judge whether these failures relate to the other missing-message failures.

### R3. Investigate FR-004 duplicate-email failures in QA
- **Test cases:** TC-004, TC-012 (QA, failed); TC-019 (Staging, passed)
- **Evidence:** 2/2 QA failures with the same message; the Staging test passed.
- **Actions:**
  1. Compare build, configuration, and test data between QA and Staging.
  2. Check that the "existing email" record actually exists in the QA test data.
  3. Run the same duplicate-email input in both environments.

### R4. Execute the NFR-002 password-storage security tests
- **Test cases:** TC-009, TC-020 — both **skipped**, environment recorded as `Not Run` (invalid value)
- **Status:** NFR-002 is **untested**. It is **not** a confirmed failure.
- **Actions:**
  1. Find out and record why both tests were skipped.
  2. Execute the password-storage security tests in a documented environment.
  3. Record a valid environment value for each run.

---

## 3. P2 — Medium Priority

### R5. Investigate the FR-003 email-validation failure in Staging
- **Test cases:** TC-018 (Staging, failed); TC-003, TC-011 (QA, passed)
- **Evidence:** a single failure, seen only in Staging.
- **Actions:**
  1. Compare TC-018's input with the QA test inputs.
  2. Run TC-018's input in QA, and the QA inputs in Staging.
  3. Compare Staging and QA builds and configuration.

### R6. Investigate the NFR-001 performance failure
- **Test cases:** TC-016 (failed, 3.8 s); TC-008 (passed, 2.4 s)
- **Evidence:** one failure against a 3 s threshold stated in the error message.
- **Actions:**
  1. Confirm the threshold against the NFR-001 requirement text.
  2. Confirm whether `duration_seconds` is the measured response time or the total test duration.
  3. Repeat the test several times and record the load conditions, to tell a one-off from a consistent problem.

### R7. Check whether the missing-message failures are related
- **Test cases:** TC-002, TC-004, TC-007, TC-010, TC-012, TC-015, TC-018
- **Evidence:** 7 failures across 4 requirements show the same kind of symptom. TC-007 and TC-015 are weaker evidence because their message is generic.
- **Actions:**
  1. Check whether these validations share a component or a test helper (for example, how the test locates the message on screen).
  2. Treat a shared cause as a hypothesis until evidence confirms it.

---

## 4. P3 — Data Quality and Traceability

### R8. Review the TC-013 requirement mapping
- **Test case:** TC-013 "Registration with short password", mapped to FR-005 "valid password".
- **Note:** this mapping may be correct if FR-005 includes a minimum password length rule. The mapping has **not** been changed.
- **Action:** confirm it against the FR-005 requirement text.

### R9. Correct environment values for skipped tests
- TC-009 and TC-020 have `Not Run` (a status, not an environment) in the `environment` column.
- **Action:** record the intended environment, and record "not run" through the status field (`SKIPPED`) instead.

### R10. Improve the execution report format
- Remove the blank line before the CSV header.
- Add: skip reason, build/version, run ID, and links to logs or screenshots.
- Use specific error messages (avoid generic text such as "Validation message missing").
- Document what `duration_seconds` measures, and leave it empty (not `0`) for skipped tests.

### R11. Build more evidence before drawing trends
- Re-run the same test cases across several dates and in both environments.
- Only then compare results over time.

---

## 5. Summary Table

| ID | Priority | Area | Test cases |
|---|---|---|---|
| R1 | P1 | FR-002 name validation | TC-002, TC-010 |
| R2 | P1 | FR-007 generic validation | TC-007, TC-015 |
| R3 | P1 | FR-004 duplicate email (QA) | TC-004, TC-012, TC-019 |
| R4 | P1 | NFR-002 untested security requirement | TC-009, TC-020 |
| R5 | P2 | FR-003 email validation (Staging) | TC-018, TC-003, TC-011 |
| R6 | P2 | NFR-001 performance | TC-016, TC-008 |
| R7 | P2 | Missing-message symptom family | TC-002, TC-004, TC-007, TC-010, TC-012, TC-015, TC-018 |
| R8 | P3 | TC-013 mapping review | TC-013 |
| R9 | P3 | Invalid environment values | TC-009, TC-020 |
| R10 | P3 | Report format improvements | All |
| R11 | P3 | Trend readiness | All |
