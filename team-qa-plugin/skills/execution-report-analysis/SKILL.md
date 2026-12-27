---
name: execution-report-analysis
description: Analyses a test execution results file (CSV or other delimited export) into a validated execution summary, failure analysis, prioritised recommendations and data-quality report, keeping observations separate from hypotheses. Use when given test results, a test run export or an execution report and asked for pass/fail metrics, failure analysis, flaky or repeated failures, environment comparisons, execution trends or test run quality.
user-invocable: false
---

# Test Execution Analysis

## 0. Relationship to the shared standards

Apply **`team-qa:qa-evidence-standards`** first. This skill adds execution-analysis techniques and never overrides those rules. Section references such as "standards §6" point to that skill.

Division of work:
- **`scripts/compute_metrics.py`** produces **facts**: validation findings, counts, percentages, exact failure groups, duration statistics, and date facts.
- **This skill** produces **judgement**: symptom families, evidence strength, hypotheses, trend decisions, priorities, and wording. Every judgement is labelled as such.

Never execute tests in this workflow (standards §3).

---

## 1. Supported inputs

- **Supported:** one delimited text file (comma, semicolon, tab, or pipe) with a header row.
- **Not supported:** JUnit XML, JSON, Excel, or other formats. Ask the user for a delimited export. Do not convert the source file yourself.
- The input is read-only (standards §2). The script opens it in binary read-only mode and writes nothing.

---

## 2. Running the script

```bash
python "${CLAUDE_PLUGIN_ROOT}/skills/execution-report-analysis/scripts/compute_metrics.py" "{report file}"
```

If `python` is not found, try `python3`. Useful options:

| Option | Purpose |
|---|---|
| `--map ROLE=COLUMN` | Set a column mapping explicitly. `ROLE=` disables a role |
| `--status-map VALUE=CATEGORY` | Map an extra status value, for example `Blocked=blocked` or `Error=fail` |
| `--delimiter` | `auto` (default), `,`, `;`, `\|`, or `tab` |
| `--date-format` | Date format if not ISO `%Y-%m-%d` |
| `--format markdown` | Human-readable summary instead of JSON |
| `--max-examples N` | Example findings listed per type (default 20); counts are always complete |

### Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | Analysed. Findings are in `validation` | Continue |
| 2 | Usage or input error (file missing, no header, required column missing, ambiguous mapping, invalid option) | Report the message to the user. Fix the options, not the file |
| 3 | **Header-only file:** valid header, no data rows | Report that there is nothing to analyse. Show the header and mapping. Do not produce metrics or 0% figures |
| 1 | Internal error | Report it; do not estimate results by hand |

An **empty file** or a file with **only blank lines** has no header, so it returns exit code 2, not 3.

---

## 3. Phase 1 — Inspect and plan (approval gate)

Run the script, then present:

1. **Column mapping:** each role, its column, and whether it was detected automatically or set explicitly. Roles `id` and `status` are required. Missing optional roles mean the related analysis is skipped and listed as a limitation.
2. **Status mapping:** which recorded values map to pass, fail, skip, or another category, and any **unmapped** values with their counts. Ask the user how unmapped values should be treated. Do not decide for them.
3. **Data-quality findings** from `validation`, grouped by severity.
4. **Analyses possible** with the mapped columns, and those that are not.
5. **Proposed structure** of the four output files (see [output-templates.md](output-templates.md)).

Then **stop and wait for explicit approval** (standards §1). If the mapping changes, re-run the script with the approved options.

---

## 4. Column roles

| Role | Required | Used for |
|---|---|---|
| `id` | Yes | Traceability of every finding |
| `status` | Yes | All metrics |
| `requirement` | No | Requirement impact and untested requirements |
| `name` | No | Readability only. Never used to infer other values |
| `duration` | No | Duration statistics |
| `error` | No | Failure grouping |
| `environment` | No | Environment observations |
| `date` | No | Date facts and trend judgement |

Column names vary between projects. Automatic detection is a convenience; the mapping is only final after the user approves it in Phase 1.

---

## 5. Handling data-quality findings

For each finding, report where it is, how it was handled, and its effect (standards §7).

### 5.1 Placeholder and status-like values (checked per column)

| Column role | Value such as `N/A`, `-`, `none`, `unknown` | Status word such as `Not Run`, `Skipped` |
|---|---|---|
| `id` | Error: no usable test ID | — |
| `requirement`, `environment` | Warning: treated as **unknown** | Warning: treated as **unknown** |
| `error` on a **failed** record | Counts as **no error message** | — |
| `error` on a **non-failed** record | Not flagged (normal) | — |
| `duration` | Missing; flagged only on executed records | — |
| `date` | Warning: not interpreted | — |
| `name` | Not checked (free text) | — |

Do not replace an unknown value with one inferred from another field (standards §3).

### 5.2 Duplicate IDs

- **Records are counted by row.** Every data row is one execution record, even when its ID repeats.
- The script reports `distinct_nonempty_id_values`, `duplicate_ids`, and each duplicate's lines, statuses, dates, and `conflicting_statuses`.
- `distinct_nonempty_id_values` counts every distinct non-empty ID value **as recorded**, including placeholder values such as `N/A`. Empty and placeholder IDs are still flagged separately (`missing_id`, `placeholder_id`), so do not present this figure as the number of valid tests.
- In the report, explain the impact:
  - Percentages describe **execution records**, not distinct tests.
  - Duplicates may be re-runs, data-entry errors, or separate tests sharing an ID. The data alone does not show which; say so.
  - When statuses conflict, do not pick a "latest" or "final" result unless the data has a documented ordering and the user agrees.

### 5.3 Other findings

| Finding | Handling |
|---|---|
| Blank lines before the header | Report; note that other tools may misread the header |
| Rows with the wrong number of fields | Report as errors; values in those rows may be misaligned |
| Empty rows (all fields empty) | Excluded from counts; report their lines |
| Unmapped status | Counted as a separate category, never as pass, fail, or skip |
| Zero duration on a non-executed record | Placeholder; excluded from statistics |
| Non-numeric or negative duration | Excluded; report |
| Unparseable date | Not interpreted; report |

---

## 6. Metrics

Take every figure from the script output. Do not recalculate by hand (standards §8).

- **Main figures:** count and % of **all records** for each category.
- **Supplementary view:** % of executed records (pass + fail only), always labelled as supplementary.
- Skipped, unmapped, and other categories are reported separately (standards §6).
- Breakdowns by environment, date, and requirement come from `breakdowns`. Values flagged as placeholder or status-like are labelled "unknown — recorded as `{value}`".
- `requirements_without_executed_records` are **untested**: no execution evidence either way. Never call them failed.

---

## 7. Failure analysis

Work in this order and keep each level separate:

1. **Exact message groups** from `failures.groups`. Report each group with count, IDs, requirements, environments, and dates.
2. **Near-identical messages** (`near_identical_messages`) are listed for review. Do not merge them into one group.
3. **Broader symptom families** (judgement). Group messages that describe the same kind of symptom. For each member, rate the evidence:
   - **Stronger:** the message names the specific check, field, or behaviour.
   - **Weaker:** the message is generic, or the link is indirect.
   A symptom family is **not** a common root cause (standards §6).
4. **Affected requirements:** failed / total per requirement, with IDs.
5. **Environment observations:** results for the same requirement in different environments, qualified by sample size. Note that different test IDs are not identical re-runs.
6. **Report sections:** Direct observations; Hypotheses (each with its basis and the evidence that would weaken it); Evidence needed (standards §5.2).

---

## 8. Trend judgement (QA judgement, not a script output)

The script provides only `trend_facts`. Deciding whether a trend exists is a **QA judgement** made here.

| Fact | Basis |
|---|---|
| `distinct_dates`, `records_per_date` | **All** records, including skipped and unmapped |
| `executed_ids_on_multiple_dates`, `executed_ids_on_3_or_more_dates`, `max_executed_dates_for_any_id` | **Executed records only** (pass + fail). Skipped, unmapped and other categories are excluded, because a test that did not run gives no result to compare |

Status mapping affects these facts: a value mapped to `fail` with `--status-map` counts as executed.

**Convention:** a trend may be described only when **at least one same test ID was executed on 3 or more distinct dates** (`executed_ids_on_3_or_more_dates` ≥ 1), and the dates and statuses can be interpreted. This is a QA convention, not a statistical test. State it in the report, and describe any trend only for the IDs that meet it.

When the rule is not met:
- Report the per-date counts as observations.
- State "No trend can be determined", with the reason (for example, "2 dates; no test was executed on more than one date").

Even when the rule is met, describe the trend as an observation of the recorded data and qualify it by sample size.

---

## 9. Durations

- Statistics include **executed records only**, with valid numbers.
- The 1.5 × IQR outliers are a **screening aid**. Interpret them within comparable test types; for example, a performance test is expected to take longer than a functional test.
- With fewer than 4 values the script does not compute outliers; say so.
- Unless the source documents it, state that the unit and what the value measures (test duration or system response time) are not confirmed.

---

## 10. Recommendations

Priorities are QA-assigned. State the criteria in the report.

| Priority | Default criteria |
|---|---|
| **P1** | A requirement failed in all its executed records; a repeated exact failure group; or a requirement with no execution evidence that the source marks as important (for example security) |
| **P2** | Partial or environment-specific failures; single failures; performance findings |
| **P3** | Data-quality, traceability, and report-format improvements; gathering evidence for future trend analysis |

Every recommendation cites the test IDs and requirements it concerns, the action, what it would establish, and its **evidence strength** (or, for data-quality actions, the classification below):

| Evidence strength | Use when |
|---|---|
| **Strong** | A repeated exact failure group, or at least two executions of a requirement with every execution failing |
| **Moderate** | A single specific failure, or an environment difference supported by a small sample |
| **Limited** | Generic messages, judgement-based groupings, or duration outliers |
| **No execution evidence** | Untested requirements, skipped or unmapped records |

Evidence strength rates the **observation**, never the likelihood of a hypothesis. Recommend investigation, not fixes based on unconfirmed causes.

### Data-quality actions

A recommendation about the **input data** rather than test execution evidence gets the classification **Not applicable — data-quality action** in place of an evidence-strength level. Use it when the recommendation concerns:

- missing or incomplete input data;
- CSV structure or formatting;
- missing execution details;
- report schema or data-quality improvements.

Rules:
- This is **not a fifth evidence-strength level**. The four levels above are unchanged, and it never appears in the evidence-strength table.
- Never use it for a recommendation based on test execution evidence. For example, executing skipped tests for an untested requirement is rated **No execution evidence**. Correcting a status word recorded in the environment column is a data-quality action.
- If a recommendation mixes both, split it into two recommendations.

---

## 11. Verification before finishing

1. **Script figures:** every number in the reports comes from the script output.
2. **Independent cross-check:** recount totals and per-category counts with a different method (a different tool, or separately written code that does not reuse the script). Report that both agree, or explain any difference.
3. **Consistency:** each figure is stated identically in all four reports.
4. **Traceability:** every test and requirement ID cited exists in the input exactly as written.
5. **Input unchanged:** the SHA-256 from the script matches the file's hash at the end of the work.
6. Run the self-check in standards §11.

---

## 12. Outputs

| File | Content |
|---|---|
| `execution_summary.md` | Key findings first, then metrics, breakdowns, requirement execution results (from recorded requirement IDs only, not coverage of the requirements document), durations, limitations |
| `failure_analysis.md` | A note on skipped and unmapped records outside the analysis, then all failures, exact groups, symptom families, affected requirements, environment observations, observations / hypotheses / evidence needed |
| `recommendations.md` | Priority and evidence-strength criteria, P1–P3 actions with IDs, summary table with evidence strength or the data-quality classification |
| `data_quality_report.md` | Validation summary (severity, finding type, count), file structure, column mapping, field validation, records with issues, effect on analysis, assumptions, improvements |

Skeletons are in [output-templates.md](output-templates.md).
