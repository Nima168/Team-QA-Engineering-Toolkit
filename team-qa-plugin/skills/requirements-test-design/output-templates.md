# Output Templates — Requirements to Test Design

Skeletons for the three output files. Text in `{braces}` is a placeholder. Replace it with content from the source document; never with invented details.

Every file starts with the required report elements (standards §9): Source, Method, Status, and Limitations or a pointer to them.

---

## 1. `test_scenarios.md`

```markdown
# Test Scenarios: {document title}

**Source:** `{path to requirements document}`
**Execution status:** no tests have been executed.

This document lists {n} scenarios for {n} requirements. {n} have test cases; {n} have none.

Readiness levels:
- **Ready (documented):** every expected result follows from the requirement text.
- **Ready (uses assumptions):** every expected result is judgeable; at least one relies on an assumption.
- **Outcome pending:** a test case exists, but at least one expected result needs clarification.
- **Blocked:** no test case can be written yet.

`GAP` and `ASM` IDs are explained in coverage_report.md.

## {Requirement ID}: {Requirement title}

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| {TS-id} | Positive / Negative / Boundary | {short description} | {TC-ids or None} | {readiness, with GAP IDs where relevant} |

{Optional note: conflicts or cross-references that affect this requirement.}
```

---

## 2. `test_cases.md`

```markdown
# Test Cases: {document title}

**Source:** `{path to requirements document}`
**Total:** {n} test cases
**Execution status:** every test case is Not Executed.

## How to read this document
{Explain: primary vs related requirements, QA-assigned priority, expected result basis values, per-case assumptions, and any data-reset rule between cases.}

## {Requirement ID}: {Requirement title}

### {TC-id}: {short title}

| Field | Details |
|---|---|
| Test Case ID | {TC-id} |
| Requirement ID | {exact source requirement ID} |
| Related requirements | {IDs or None} |
| Test Scenario | {TS-id}: {scenario description} |
| Preconditions | {state required before the steps} |
| Test Steps | 1. {step}<br>2. {step} |
| Test Data | {field}: `{value}` ({documented rule or ASM-id}) |
| Expected Result | {outcome from the requirement text, or "Needs clarification. Record the actual behaviour." with GAP ID} |
| Expected result basis | Documented / Assumption / Needs clarification |
| Assumptions | {ASM-id (reason); ... or None} |
| Open gaps | {GAP-ids or None} |
| Priority | {High / Medium / Low} (QA-assigned, {ASM-id}) |
| Test Type | {Functional / Non-functional} / {Positive / Negative / Boundary} |
| Execution Status | Not Executed |
```

---

## 3. `coverage_report.md`

```markdown
# Coverage Report: {document title}

**Source:** `{path to requirements document}`
**Execution status:** no tests have been executed. This report measures test design, not product quality.

## 1. Summary

| Measure | Result | Meaning |
|---|---|---|
| Requirement coverage | {x} of {y} ({%}) | Requirements with at least one test case |
| Requirements with a usable expected result | {x} of {y} ({%}) | Requirements with at least one judgeable case |
| Scenario coverage | {x} of {y} ({%}) | Identified scenarios with at least one test case |
| Scenarios ready to judge | {x} of {y} ({%}) | Scenarios with at least one test case, all of them judgeable |
| - Documented only | {x} of {y} ({%}) | Every expected result follows from the requirement text |
| - Using assumptions | {x} of {y} ({%}) | At least one expected result relies on a QA assumption; may change if it is rejected |

**Readiness rule:** a scenario is ready to judge only when it has at least one test case and all of its associated test cases have a judgeable expected result (Documented or Assumption). One Needs-clarification case makes the scenario Outcome pending.

**Requirement coverage does not mean the requirements are fully tested.** {n} scenarios have no confirmed expected result, and {n} have no test case. Scenario coverage is measured against the scenarios QA identified, not every possible scenario.

## 2. Coverage limitations
### Scenarios with no test case
| Scenario | Requirement | Description | Reason |
|---|---|---|---|

### Scenarios with an outcome pending
| Scenario | Requirement | Test Cases | Gaps |
|---|---|---|---|

{Notes on conflicts, QA-proposed values, and what is not claimed.}

## 3. Requirement-to-test-case traceability matrix

Each test case is counted once, against its primary requirement.

| Requirement | Name | Test Cases | Positive | Negative | Boundary | Total | Scenarios with cases |
|---|---|---|---|---|---|---|---|
| **Total** | | | {n} | {n} | {n} | {n} | {x} of {y} |

{Explain every type that shows 0.}

## 4. Test case breakdown
| Group | Value | Count |
|---|---|---|
| Expected result basis | Documented / Assumption / Needs clarification | {n} |
| Priority (QA-assigned) | High / Medium / Low | {n} |
| Execution status | Not Executed | {n} |

## 5. Gaps and open questions
| ID | Requirement | Type | Gap | Question | Status |
|---|---|---|---|---|---|

## 6. Assumptions
These are QA interpretations, **not documented requirements**.

| ID | Assumption | Related gap | Applies to |
|---|---|---|---|

## 7. ID verification
- Undefined references: {None, or list}
- Requirements missing from the matrix: {None, or list}
- Unused GAP or ASM entries, with the reason each is not linked to a scenario or test case: {None, or list}

## 8. Limitations
{What this design cannot show: no execution, open gaps, assumption dependence, scenario set limited to those identified.}
```
