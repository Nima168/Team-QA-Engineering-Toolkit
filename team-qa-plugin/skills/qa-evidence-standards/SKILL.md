---
name: qa-evidence-standards
description: Shared evidence, traceability and source-protection rules for all QA work. Use when analysing requirements or specifications, designing test scenarios or test cases, analysing test execution results, or writing or reviewing any QA report, so that every statement is traceable to its source and clearly labelled as documented, assumed, observed or hypothesised.
user-invocable: false
---

# QA Evidence Standards

These rules apply to **every** QA workflow in this plugin. Workflow-specific skills add techniques on top of them and never override them.

The goal: a reader can always tell **what the source says**, **what QA assumed or inferred**, and **what is still unknown**.

---

## 1. Inspect and plan before writing

1. Read the source input in full before producing any output.
2. Report back:
   - What data or content is available.
   - What analyses or outputs are possible.
   - Any quality problems found in the input.
   - The proposed structure of each output file.
3. **Wait for explicit approval** before creating or changing output files.

## 2. Protect source inputs

- Never edit, rename, move, reformat, or delete a source input (requirements documents, execution reports, logs, exports).
- Report problems in the input; do not correct them in place.
- Read inputs with read-only operations only.
- When computing results with a script, open input files read-only.
- If an input appears to have changed during the work, stop and report it.

## 3. Do not invent information

- Do not invent requirements, test results, logs, error messages, root causes, metrics, thresholds, dates, environments, or IDs.
- When information is missing, say **"not recorded"** or **"not documented"**, and list it as a limitation or open question.
- Do not fill a missing value by inferring it from another field. For example, do not infer an environment from a test name, or a requirement from a test title.
- Do not execute tests or change the system under test unless the user explicitly asks.

## 4. Preserve traceability

- Copy source IDs **exactly** as written (requirement IDs, test case IDs, defect IDs). Do not renumber, reformat, or normalise them.
- Every finding, test case, gap, or recommendation cites the source IDs it is based on.
- Do not assume any particular ID format; use whatever scheme the source uses.
- If the source has no IDs, assign **provisional** IDs, label them as provisional, and map each one to its source location (section heading, row number, or line).
- If a mapping between items looks questionable, **flag it for review**. Do not change it.

## 5. Label the certainty of every statement

Use the vocabulary that fits the workflow, and never mix certainty levels in one statement.

### 5.1 Requirements and test design

| Label | Meaning |
|---|---|
| **Documented** | Follows directly from the source text, without QA interpretation |
| **Assumption** | A QA interpretation needed to proceed. Give it an ID, state it, and list what depends on it |
| **Needs clarification** | No reliable conclusion is possible until an open question is answered |
| **Gap / open question** | Missing, ambiguous, or conflicting source content, written as a question for the owner |

### 5.2 Results and execution analysis

| Label | Meaning |
|---|---|
| **Observation** | Directly visible in the data. Cite the record IDs |
| **Hypothesis** | A possible explanation. State its basis, mark it unconfirmed, and say what evidence would confirm or weaken it |
| **Recommendation** | A next action. Cite the IDs it relates to and what it would establish |

Rules:
- Never present a hypothesis as a fact. Use wording such as "may", "possibly", "is consistent with".
- Keep observations, hypotheses, and recommendations in **separate sections** of a report.

## 6. Counting and interpreting results

- Count every status category separately. **Skipped, not run, blocked, or similar statuses are neither passed nor failed.**
- Every percentage states its denominator (for example, "of all 40 test cases" or "of 36 executed"). The main figure uses all records; any other denominator is labelled as a supplementary view.
- A **repeated symptom** (such as the same error message) is evidence of a repeated symptom. It is **not** proof of a common root cause.
- Group exact matches first. Broader groupings must state how strong the evidence is for each member.
- Differences between environments, builds, or dates are **observations**, qualified by sample size.
- **Do not claim a trend** unless the data has enough comparable points (for example, the same tests repeated over several runs). Otherwise say that no trend can be determined, and why.
- Treat placeholder values (such as a duration of `0` for a test that did not run) as missing, not as measurements.

## 7. Report input quality problems

For each problem in the input, record:
1. Where it is (record ID, row, section).
2. What the problem is.
3. How it was handled in the analysis (excluded, treated as unknown, flagged).
4. How it affects the conclusions.

## 8. Verify numbers

- Calculate counts and percentages with a read-only script, not by hand.
- Cross-check the key figures with an independent method.
- Make sure the same figure is stated identically in every report.

## 9. Required elements in every QA report

1. **Source:** which input file(s) the report is based on.
2. **Method:** how results were produced and verified.
3. **Status:** for example "no tests executed" or "based on recorded results only".
4. **Limitations:** what the data cannot support.

## 10. Wording guide

| Avoid | Use instead |
|---|---|
| "The root cause is…" / "caused by…" | "A possible explanation is…" (in a Hypotheses section) |
| "Fully tested" / "100% covered" without qualification | State what was measured and what it does not show |
| "Trend shows…" (with few data points) | "No trend can be determined from N dates" |
| "Failed" for a skipped test | "Skipped — no execution evidence" |
| Silent correction of input data | "Recorded as X; treated as unknown" |

## 11. Self-check before finishing

- [ ] No source input was modified.
- [ ] Every finding cites source IDs, copied exactly.
- [ ] Nothing is invented; missing information is called "not recorded".
- [ ] Documented content, assumptions, and open questions are kept apart.
- [ ] Observations, hypotheses, and recommendations are kept apart.
- [ ] Skipped or not-run items are not counted as passed or failed.
- [ ] Percentages state their denominator; figures match across reports.
- [ ] No trend or root cause is claimed without sufficient evidence.
- [ ] Every report has Source, Method, Status, and Limitations.
