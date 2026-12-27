# Data Quality Report — `input/execution_report.csv`

> - **Scope:** validation of the input file before and during analysis.
> - **Input file:** preserved unchanged, including all of the issues below. No records were corrected, removed, or re-mapped.
> - **Method:** read-only Python script, independently cross-checked with an awk script. The SHA-256 hash of the input file was the same before and after the analysis.

---

## 1. File Structure

| Check | Result |
|---|---|
| Encoding | ASCII |
| Line endings | Windows (CRLF) |
| Physical lines | 22 (1 blank line + 1 header + 20 data rows) |
| Blank line before header | **Yes — line 1 is empty** |
| Header columns | 8 |
| Fields per data row | 8 in every row |
| Data records | 20 |

**Issue:** the blank first line means a CSV reader that treats line 1 as the header would read the columns wrongly. For this analysis the blank line was skipped when reading; the file itself was not changed.

---

## 2. Required Columns

| Column | Present | Notes |
|---|---|---|
| test_case_id | Yes | TC-001 to TC-020, all unique, consistent format |
| test_name | Yes | No empty values |
| requirement_id | Yes | FR-001 to FR-007, NFR-001, NFR-002; consistent format |
| status | Yes | Only `PASS`, `FAIL`, `SKIPPED` |
| duration_seconds | Yes | All numeric; skipped rows are `0` |
| error_message | Yes | Filled for all FAIL rows only |
| environment | Yes | `QA`, `Staging`, and an invalid value `Not Run` |
| execution_date | Yes | All valid ISO dates (2026-12-20, 2026-12-21) |

---

## 3. Field-Level Validation

| Check | Result |
|---|---|
| Duplicate test case IDs | None |
| Unknown status values | None |
| FAIL rows without an error message | None |
| PASS/SKIPPED rows with an error message | None |
| Empty `error_message` | 12 rows (10 PASS, 2 SKIPPED). Expected for non-failures |
| Non-numeric durations | None |
| Invalid dates | None |
| Invalid environment values | **2 rows (TC-009, TC-020): `Not Run`** |

---

## 4. Records With Issues

| Test case | Field | Value | Issue | How it was handled |
|---|---|---|---|---|
| TC-009 | environment | `Not Run` | A status recorded in the environment column | Environment treated as **unknown** |
| TC-020 | environment | `Not Run` | Same as above. The test name says "in staging", but that is not used to infer the environment | Environment treated as **unknown** |
| TC-009, TC-020 | duration_seconds | `0` | Placeholder, not a measurement | Excluded from duration statistics |
| TC-009, TC-020 | (none) | — | No skip reason recorded | Reported as a limitation; NFR-002 is reported as untested |
| TC-013 | requirement_id | FR-005 | "Short password" test is mapped to "valid password" requirement | **Flagged for review only.** It may be correct if FR-005 covers minimum password length. Mapping not changed |
| TC-007, TC-015 | error_message | "Validation message missing" | Generic message; does not say which validation failed | Kept in its own exact-message group; marked as weaker evidence for the broader symptom family |

---

## 5. Effect on the Analysis

| Issue | Effect |
|---|---|
| Blank first line | None on results (skipped when reading), but could break other tools |
| `Not Run` environment | The 2 skipped tests cannot be attributed to an environment |
| No skip reason | It is unknown why NFR-002 (security) was not tested |
| `0` duration for skipped tests | Would distort averages if included; excluded |
| Unclear meaning of `duration_seconds` | TC-016 (3.8 s) cannot be confirmed as the measured response time |
| Generic error messages | Grouping of TC-007 and TC-015 is less certain |
| One run per test case, two dates | No trend or repeatability analysis possible |
| Small Staging sample (3) | Environment comparisons are indicative only |
| No logs, builds, or requirement text | Root causes can only be stated as hypotheses |

---

## 6. Assumptions

1. An empty `error_message` on a PASS or SKIPPED record is expected and not a defect.
2. `duration_seconds` is in seconds, as the column name says.
3. Requirement mappings in the file are used as recorded (TC-013 is flagged but not changed).
4. Each row is a separate test case run once; there are no re-runs.
5. All data is synthetic.

---

## 7. Suggested Improvements to the Report Format

1. Remove the blank line before the header.
2. Always record a valid environment, including for skipped tests.
3. Add a `skip_reason` column.
4. Leave duration empty for tests that did not run, instead of `0`.
5. Document whether `duration_seconds` is test duration or response time.
6. Add `build_version`, `run_id`, and links to logs or screenshots.
7. Use specific error messages that name the failing field or rule.
