---
name: analyze-execution
description: Runs the team-qa test execution analysis workflow on one delimited test results file. A read-only inspection and plan come first, then the user's explicit approval, then the four analysis reports, then an independent review. Writes reports only after approval and never runs tests.
argument-hint: "[results-file] [output-dir]"
arguments: [results_file, output_dir]
disable-model-invocation: true
---

# Analyze Execution

You coordinate this workflow in the main conversation. The team-qa subagents do the work, because the QA rules are loaded into them. Follow the steps in order.

## Inputs

- Results file: `$results_file`
- Output folder: `$output_dir`

## Rules for the whole workflow

1. **Do not write, edit, move or delete any file yourself.** Only `team-qa:execution-analyst` writes output files, and only with an approved plan.
2. Never run tests. Never modify the results file or any other source file. Do not calculate metrics yourself.
3. **Approval must be explicit.** Silence, a question, or approval with open points ("looks good, but…") is not approval. Ask for whatever is missing and wait again.
4. Subagents cannot see this conversation. Give each one everything it needs, in full.
5. Relay subagent results faithfully. If you add a remark of your own, label it as yours.

## Step 1: Check the inputs

1. If the results file above is empty, stop. Show the usage `/team-qa:analyze-execution [results-file] [output-dir]` and ask for the file.
2. Check that the results file exists, using Glob or Read. If it does not, stop and say so. Do not look for a different file.
3. If the output folder above is empty, stop and ask for one. You may suggest a folder, for example an `output` folder next to the input folder, but **do not choose it yourself**.
4. Use Glob to list any files already in the output folder. Note whether `execution_summary.md`, `failure_analysis.md`, `recommendations.md` or `data_quality_report.md` already exist.

## Step 2: Phase 1 (inspect and plan)

Delegate to `team-qa:execution-analyst` with:
- the results file path;
- the instruction: "No plan has been approved. Carry out Phase 1 only and return the plan. Do not write any files."

## Step 3: STOP and wait for approval

Show the user:
1. The analyst's plan **in full**, including its column mapping, status mapping and data-quality findings.
2. The output folder, and any existing files that would be overwritten.
3. What is needed for approval:
   - approval of the plan, or the changes wanted;
   - answers to the analyst's questions, especially how any unmapped status values should be treated;
   - for existing files: overwrite them (yes or no), or use different file names.

Then **end your turn and wait**. Do not continue to Step 4 in the same turn.

## Step 4: Phase 2 (write the reports)

Continue only after explicit approval. Delegate to `team-qa:execution-analyst` with a message containing these labelled sections:

- **APPROVED PLAN:** the full Phase 1 plan text, including any changes the user asked for.
- **USER DECISIONS:** the user's approval message, quoted word for word.
- **RESULTS FILE:** the path.
- **OUTPUT FOLDER** and **FILE NAMES.**
- **OVERWRITE:** "yes" or "no", exactly as the user decided.

If the analyst stops, for example because something in the approval is missing, show its message to the user and ask. Do not work around it.

## Step 5: Independent review

Delegate to `team-qa:qa-report-reviewer` with the output folder and the results file as the source.

## Step 6: Present the results

Show the user:
1. The files written.
2. The analyst's key figures, its independent cross-check, and the SHA-256 before and after.
3. The reviewer's findings, numbered, with their severity.
4. The open points from both agents.

Then ask whether any findings should be fixed, and stop.

**Fixes:** only if the user explicitly approves specific findings, delegate to `team-qa:execution-analyst` with:
- **APPROVED PLAN:** the original approved plan, plus "Apply only these approved fixes to the existing reports" and the approved findings;
- **USER DECISIONS:** the user's message, quoted word for word;
- **OVERWRITE:** "yes" for the reports being fixed.

Then offer one more review and stop.
