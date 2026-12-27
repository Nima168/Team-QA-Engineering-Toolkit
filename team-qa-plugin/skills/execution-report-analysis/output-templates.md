# Output Templates — Test Execution Analysis

Skeletons for the four output files. Text in `{braces}` is a placeholder. Fill it from the script output and the source file only.

Every file starts with the required report elements (standards §9): Source, Method, Status, and Limitations or a pointer to them. Header metadata is written as a bulleted list so that it renders as separate lines.

---

## 1. `execution_summary.md`

```markdown
# Execution Summary: {report title}

> - **Data source:** `{path}` ({n} records)
> - **Execution dates:** {dates, or "not recorded"}
> - **Recorded environments:** {values; note any recorded as unknown}
> - **Method:** metrics from a read-only script, independently cross-checked. No tests were executed and the input file was not modified.

## 1. Key Findings

| Result | Count | % of {n} |
|---|---:|---:|
| {category} | {n} | {%} |

1. {Most important observation, with IDs}
2. {...}

See failure_analysis.md, recommendations.md and data_quality_report.md.

## 2. Overall Metrics
{Table of all categories, % of all records.}
{Counting basis: records are counted by row (`metrics.counting_basis`). If duplicate IDs exist, state `metrics.distinct_nonempty_id_values` (includes placeholder IDs) and `metrics.duplicate_ids`, and explain their impact (SKILL.md §5.2).}
**Supplementary view (executed only, {n}):** Pass {%} · Fail {%}. Not the overall pass rate.

## 3. Results by Environment
| Environment | Records | {categories...} |
|---|---:|---:|
{Label flagged values as "Unknown — recorded as `{value}`". Qualify by sample size.}

## 4. Results by Date
| Date | Records | {categories...} |
|---|---:|---:|
{The table counts all records per date.}
**Trend:** {QA judgement per SKILL.md §8: state the convention (at least one same test ID executed on 3 or more distinct dates; executed records only), `trend_facts.executed_ids_on_3_or_more_dates`, and the reason}

## 5. Requirement Execution Results
Based only on the requirement IDs recorded in the execution report. This does not show whether every requirement in the requirements document was tested.

| Requirement | Test IDs | {categories...} | Status |
|---|---|---:|---|
{Requirements with no executed records: "Untested — no execution evidence".}

## 6. Execution Duration Overview
| Scope | Tests | Min | Max | Mean | Median |
|---|---:|---:|---:|---:|---:|
{Outliers (`durations.outliers`) are a screening aid, not confirmed anomalies. State the unit and what is measured, or that they are not documented.}

## 7. Limitations
```

---

## 2. `failure_analysis.md`

```markdown
# Failure Analysis: {report title}

> - **Data source:** `{path}`
> - **Failures analysed:** {n} of {total} records ({%})
> - **Important:** a repeated error message is evidence of a repeated symptom, not proof of a common root cause. All root-cause statements are hypotheses.
> - **Outside this analysis:** {n} skipped records ({IDs}) and {n} unmapped records ({IDs}; recorded status {values}). They are neither failures nor passes, have no failure evidence, and are not analysed here. See data_quality_report.md.

## 1. All Failures
| Test ID | Name | Requirement | Environment | Date | Duration | Error message |
|---|---|---|---|---|---:|---|

## 2. Exact Error-Message Groups
| Group | Error message (exact) | Count | Test IDs | Requirement(s) | Environment(s) |
|---|---|---:|---|---|---|
{Near-identical messages: listed, not merged.}

## 3. Broader Symptom Families (judgement)
| Family | Member test IDs | Evidence strength | Reason |
|---|---|---|---|
{State that a family is a shared symptom, not a shared cause.}

## 4. Affected Requirements
| Requirement | Failed / total | Failed IDs | Passed IDs | Notes |
|---|---|---|---|---|
{Untested requirements are listed separately and not as failures.}

## 5. Environment-Specific Observations
| Requirement | {Env A} result | {Env B} result | Observation |
|---|---|---|---|
{Sample sizes; different test IDs are not identical re-runs.}

## 6. Direct Observations
## 7. Hypotheses (unconfirmed)
| # | Hypothesis | Based on | Evidence that would weaken it |
|---|---|---|---|
## 8. Evidence Needed to Confirm or Rule Out
## 9. Limitations
```

---

## 3. `recommendations.md`

```markdown
# Recommendations: {report title}

> - **Based on:** execution_summary.md, failure_analysis.md, data_quality_report.md
> - These are investigation and follow-up actions. They do not assume any root cause is confirmed.

## 1. How Priorities and Evidence Strength Were Assigned
| Priority | Criteria |
|---|---|

| Evidence strength | Meaning (SKILL.md §10) |
|---|---|
| Strong | A repeated exact failure group, or at least two executions of a requirement with every execution failing |
| Moderate | A single specific failure, or an environment difference supported by a small sample |
| Limited | Generic messages, judgement-based groupings, or duration outliers |
| No execution evidence | Untested requirements, skipped or unmapped records |

Evidence strength rates the observation, never the likelihood of a hypothesis.

Recommendations about the input data rather than test execution evidence (missing or incomplete data, CSV structure or formatting, missing execution details, report schema) are classified **Not applicable — data-quality action** in place of an evidence-strength level. This is not a fifth level (SKILL.md §10).

## 2. P1 — High Priority
### R1. {Action title}
- **Test IDs:** {IDs}
- **Evidence:** {observation}
- **Evidence strength:** {Strong / Moderate / Limited / No execution evidence}, {one-line reason}; or **Not applicable — data-quality action** for a recommendation about the input data
- **Actions:**
  1. {step}
- **Would establish:** {what this answers}

## 3. P2 — Medium Priority
## 4. P3 — Data Quality and Traceability

## 5. Summary Table
| ID | Priority | Area | Evidence strength | Test IDs |
|---|---|---|---|---|
{Evidence strength column: one of the four levels, or "Not applicable — data-quality action".}
```

---

## 4. `data_quality_report.md`

```markdown
# Data Quality Report: `{path}`

> - **Scope:** validation of the input file before and during analysis.
> - **Input file:** preserved unchanged, including all issues below.
> - **Method:** read-only script, independently cross-checked. SHA-256 `{hash}` unchanged before and after.

## 1. Validation Summary
From `validation.counts_by_type`, ordered by severity. Counts are complete even when example lists are shortened.

| Severity | Finding type | Count |
|---|---|---:|
| {error / warning / info} | {type} | {n} |

## 2. File Structure
| Check | Result |
|---|---|
| Encoding / BOM | |
| Line endings | |
| Delimiter | |
| Physical lines / header line / data records | |
| Blank lines | |

## 3. Column Mapping
| Role | Column | Method | Required |
|---|---|---|---|
{Unmapped columns and missing optional roles, with the analyses they prevent.}

## 4. Status Mapping
| Recorded value | Category | Count |
|---|---|---:|

## 5. Field-Level Validation
| Check | Result |
|---|---|

## 6. Records With Issues
| Test ID / line | Field | Value | Issue | How it was handled |
|---|---|---|---|---|

## 7. Duplicate IDs
{None, or each duplicate with lines, statuses, dates and `conflicting_statuses`. Records are counted by row, so state `metrics.total_records` vs `metrics.distinct_nonempty_id_values` and the impact on percentages.}

## 8. Effect on the Analysis
| Issue | Effect |
|---|---|

## 9. Assumptions
## 10. Suggested Improvements to the Report Format
```
