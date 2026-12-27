---
name: requirements-test-design
description: Turns a requirements or specification document into traceable test scenarios, test cases and a coverage report, with gaps, assumptions and open questions kept separate. Use when given a requirements, user-story, acceptance-criteria or specification document and asked for test scenarios, test cases, test design, requirement traceability or test coverage.
user-invocable: false
---

# Requirements to Test Design

## 0. Relationship to the shared standards

Apply **`team-qa:qa-evidence-standards`** first. This skill adds test-design techniques and never overrides those rules. Section references such as "standards §5.1" point to that skill.

No tests are executed in this workflow. Every test case has Execution Status **Not Executed**.

---

## 1. Inputs and IDs

- **Input:** one requirements document (Markdown or plain text). Treat it as read-only (standards §2).
- **Requirement IDs:** use the IDs in the source exactly as written (standards §4).
- **No IDs in the source:** assign provisional IDs (for example `PREQ-01`), label them **provisional**, and record each one's source location (section heading or line).
- **Output IDs** (defaults; use the project's own convention if it has one):

| Item | Default pattern | Example shape |
|---|---|---|
| Scenario | `TS-{req}-{nn}` | `TS-{req}-01` |
| Test case | `TC-{req}-{nn}` | `TC-{req}-01` |
| Gap | `GAP-{nn}` | `GAP-01` |
| Assumption | `ASM-{nn}` | `ASM-01` |

`{req}` is derived from the source requirement ID (punctuation may be removed for readability). The **exact** source ID is always kept in the Requirement ID field, so traceability never depends on the derived form.

---

## 2. Phase 1 — Inspect and plan (approval gate)

Before writing any output file, report:

1. **Requirements inventory:** count, IDs, titles, and any sections without IDs.
2. **Context sections** (overview, scope, glossary) and whether they conflict with any requirement.
3. **Gap preview:** the main conflicts, missing details, and ambiguities found.
4. **Proposed ID scheme** and output file names.
5. **Proposed structure** of each output file (see [output-templates.md](output-templates.md)).

Then **stop and wait for explicit approval** (standards §1).

---

## 3. Requirement analysis

For each requirement record:

- ID (exact), title, source location.
- **Testable statements:** split compound requirements into separate, checkable statements. Each statement must be traceable to the source wording.
- Any **limits, values, or rules** the source states explicitly. Only these count as documented limits.
- Related requirements that the source links or that clearly overlap. Treat overlaps as possible gaps, not settled facts.

Do not classify, prioritise, or extend a requirement beyond what the source says.

---

## 4. Gap identification

Every gap is written as a **question for the requirement owner**.

| Type | Use when |
|---|---|
| **Conflict** | Two parts of the source contradict each other |
| **Missing** | A detail needed to design or judge a test is absent (limits, formats, messages, behaviour after an action) |
| **Ambiguous** | The wording allows more than one reasonable interpretation |
| **Possible omission** | Something commonly expected is not mentioned, and it is unclear whether that is intentional |

Each gap records: ID, affected requirement(s), type, description, question, status (**Open** until answered), and the scenarios or test cases it affects.

---

## 5. Assumption register

An assumption is a QA interpretation needed to proceed (standards §5.1).

- Each `ASM` records: ID, the assumption, related gap (if any), and the **exact list** of test cases it applies to.
- A test case lists **only** the assumptions it actually uses, each with a short reason.
- **Priority** is a QA-assigned assumption unless the source defines priorities. It never affects an expected result.
- If an assumption is rejected, every case that lists it must be reviewed. The register makes this possible.
- An assumption is never restated later as documented behaviour.

---

## 6. Scenario design

For each requirement, design scenarios by type:

| Type | Purpose |
|---|---|
| **Positive** | Valid input or condition produces the documented outcome |
| **Negative** | Invalid input or condition is handled as documented |
| **Boundary** | Values at, just below, and just above a **documented** limit |

Rules:
- Design boundary scenarios only from **documented** limits. If a limit is not documented, record the scenario as **Blocked** with its gap ID. Do not invent a limit.
- Do not repeat a scenario that another requirement already covers; reference it instead.

### Scenario readiness

| Readiness | Meaning |
|---|---|
| **Ready (documented)** | Has test cases, and every expected result is Documented |
| **Ready (uses assumptions)** | Has test cases, every expected result is judgeable, and at least one relies on an assumption |
| **Outcome pending** | Has test cases, but at least one expected result is Needs clarification |
| **Blocked** | No test case can be written yet; cite the gap |

---

## 7. Test case design

Each test case uses the fields in [output-templates.md](output-templates.md). Key rules:

1. **One primary requirement** (the Requirement ID it is counted against). Other requirements it touches are listed as **Related requirements** and are not counted.
2. **Test steps** are concrete and repeatable. Do not assume an interface or tool the source does not describe; if one is needed, record it as an assumption.
3. **Test data:** each value states its basis (documented rule or `ASM` ID). Each case has its own data; do not rely on hidden shared data.
4. **Expected result** follows from the requirement text. Label its basis (standards §5.1):
   - **Documented:** follows from the source without QA interpretation. A Documented case can still use assumptions for its setup or test data.
   - **Assumption:** also relies on a QA assumption.
   - **Needs clarification:** no pass/fail verdict is possible. Write "Record the actual behaviour" and cite the gap.
5. **Open gaps** lists every gap that affects the case.
6. **Execution Status:** Not Executed.

---

## 8. Coverage reporting

### 8.1 Metrics

Report each metric with its numerator, denominator, and percentage (standards §6).

| Metric | Definition |
|---|---|
| Requirement coverage | Requirements with at least one test case ÷ all requirements |
| Requirements with a usable expected result | Requirements with at least one judgeable test case ÷ all requirements |
| Scenario coverage | Scenarios with at least one test case ÷ **identified** scenarios |
| Scenarios ready to judge | Ready scenarios (see 8.3) ÷ identified scenarios |
| — Documented only | Scenarios that are Ready (documented) ÷ identified scenarios |
| — Using assumptions | Scenarios that are Ready (uses assumptions) ÷ identified scenarios |

A test case is **judgeable** when its expected result basis is Documented or Assumption, not Needs clarification.

### 8.2 Required statements

Every coverage report states, in plain words:
- Requirement coverage does **not** mean the requirements are fully tested.
- Scenario coverage is measured against the scenarios QA identified, not every possible scenario.
- How many scenarios have no test case, and how many have an outcome pending.

### 8.3 Scenarios ready to judge — readiness rule

The report must state the rule it used:

> A scenario is **ready to judge** only when it has at least one test case **and all** of its associated test cases have a judgeable expected result. One Needs-clarification case makes the whole scenario Outcome pending. A scenario with no test case is Blocked, not ready.

- Report **Documented only** and **Using assumptions** as **separate lines**, never merged into one figure without the breakdown.
- Explain that "using assumptions" readiness may change if an assumption is rejected.

### 8.4 Other required sections

1. Scenarios with no test case, with reasons (gap IDs).
2. Scenarios with an outcome pending, with gap IDs.
3. Requirement-to-test-case traceability matrix (counts by Positive / Negative / Boundary). Explain any type with 0 cases.
4. Test case breakdown: expected result basis, priority (marked QA-assigned if so), execution status.
5. Gap register (section 4) and assumption register (section 5).
6. What is **not** covered or claimed.

---

## 9. Verification before finishing

Use a read-only script to parse the output files. Do not count by hand (standards §8).

### 9.1 Counts
- Totals of test cases, scenarios, and requirements match across all three files.
- Matrix row totals and column totals add up.
- Each metric's numerator and denominator can be reproduced from the files.

### 9.2 ID verification
1. **Every referenced ID is defined.** Every requirement, scenario, test case, `GAP`, and `ASM` ID mentioned anywhere is defined exactly once. Any undefined reference is an error to fix.
2. **Every source requirement appears** in the traceability matrix, even if it has no test case.
3. **Identify unused GAP and ASM entries.** List any gap or assumption that no scenario or test case references, and **explain why**. For example:
   - The gap concerns a detail (such as message wording) that affects how results are judged, but no current case depends on it.
   - The gap blocks a scenario that is listed under "no test case" and so has no case to reference it.
   - The assumption applies to a requirement-level decision rather than to individual cases.
4. **Do not create artificial references** to make an entry look used. If an entry is unused and has no reason to exist, remove it from the register, or keep it and say it is currently unlinked.
5. Each case's **Assumptions** list matches the register's **Applies to** list for every `ASM`.

### 9.3 Final check
Run the self-check in standards §11.

---

## 10. Outputs

Default file names (can be changed by the user):

| File | Content |
|---|---|
| `test_scenarios.md` | Scenarios per requirement, with type, linked test cases, and readiness |
| `test_cases.md` | Full test cases, grouped by requirement |
| `coverage_report.md` | Metrics, limitations, traceability matrix, breakdowns, gap and assumption registers |

Skeletons for each file are in [output-templates.md](output-templates.md).
