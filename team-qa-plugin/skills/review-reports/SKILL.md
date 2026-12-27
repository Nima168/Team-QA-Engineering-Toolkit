---
name: review-reports
description: Runs an independent, read-only team-qa review of finished QA reports in one folder, optionally against their source file. Returns findings ranked by severity and changes no files. Fixes are applied only if the user approves them.
argument-hint: "[output-dir] [source-file]"
arguments: [output_dir, source_file]
disable-model-invocation: true
---

# Review Reports

You coordinate a read-only review in the main conversation. `team-qa:qa-report-reviewer` does the review, because the QA rules are loaded into it.

## Inputs

- Report folder: `$output_dir`
- Source file (optional): `$source_file`

## Rules

1. **This review changes no files.** Do not write, edit, move or delete anything yourself.
2. Never run tests. Never modify the source file.
3. Relay the reviewer's findings faithfully. If you add a remark of your own, label it as yours.
4. **Approval of fixes must be explicit.** Silence or a question is not approval.

## Step 1: Check the inputs

1. If the report folder above is empty, stop. Show the usage `/team-qa:review-reports [output-dir] [source-file]` and ask for the folder.
2. Use Glob to list the Markdown reports in the folder. If there are none, stop and say so.
3. If a source file is given, check that it exists. If it does not, stop and say so.
4. If no source file is given, tell the user that traceability against the source cannot be checked, only internal consistency. Then continue.

## Step 2: Review

Delegate to `team-qa:qa-report-reviewer` with the report folder, the list of reports, and the source file, or the words "no source file given".

## Step 3: Present the findings

Show the user the reviewer's answer in full: scope, findings, checks passed, items not checked and status. Then ask whether any findings should be fixed, and stop.

## Step 4: Fixes (only after explicit approval)

Fixes are made by the agent that writes that kind of report:
- `test_scenarios.md`, `test_cases.md` or `coverage_report.md`: `team-qa:test-case-designer`.
- `execution_summary.md`, `failure_analysis.md`, `recommendations.md` or `data_quality_report.md`: `team-qa:execution-analyst`.

If the report type is unclear, or no source file was given, ask the user before delegating.

Delegate with:
- **APPROVED PLAN:** "Apply only these approved fixes to the existing files", followed by the approved findings;
- **USER DECISIONS:** the user's message, quoted word for word;
- **SOURCE FILE**, **OUTPUT FOLDER**, and **OVERWRITE:** "yes" for the files being fixed.

Then offer one more review and stop.
