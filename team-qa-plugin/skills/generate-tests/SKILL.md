---
name: generate-tests
description: Runs the team-qa requirements-to-test-design workflow on one requirements document. A plan comes first, then the user's explicit approval, then test design, then an independent review. Writes test_scenarios.md, test_cases.md and coverage_report.md only after approval.
argument-hint: "[requirements-file] [output-dir]"
arguments: [requirements_file, output_dir]
disable-model-invocation: true
---

# Generate Tests

You coordinate this workflow in the main conversation. The team-qa subagents do the work, because the QA rules are loaded into them. Follow the steps in order.

## Inputs

- Requirements file: `$requirements_file`
- Output folder: `$output_dir`

## Rules for the whole workflow

1. **Do not write, edit, move or delete any file yourself.** Only `team-qa:test-case-designer` writes output files, and only with an approved plan.
2. Never run tests. Never modify the requirements file or any other source file.
3. **Approval must be explicit.** Silence, a question, or approval with open points ("looks good, but…") is not approval. Ask for whatever is missing and wait again.
4. Subagents cannot see this conversation. Give each one everything it needs, in full.
5. Relay subagent results faithfully. If you add a remark of your own, label it as yours.

## Step 1: Check the inputs

1. If the requirements file above is empty, stop. Show the usage `/team-qa:generate-tests [requirements-file] [output-dir]` and ask for the file.
2. Check that the requirements file exists, using Glob or Read. If it does not, stop and say so. Do not look for a different file.
3. If the output folder above is empty, stop and ask for one. You may suggest a folder, for example an `output` folder next to the requirements folder, but **do not choose it yourself**.
4. Use Glob to list any files already in the output folder. Note whether `test_scenarios.md`, `test_cases.md` or `coverage_report.md` already exist.

## Step 2: Phase 1 (plan)

Delegate to `team-qa:requirements-analyst` with:
- the requirements file path;
- the instruction: "Carry out Phase 1 and return the plan. Do not write any files."

## Step 3: STOP and wait for approval

Show the user:
1. The analyst's plan **in full**.
2. The output folder, and any existing files that would be overwritten.
3. What is needed for approval:
   - approval of the plan, or the changes wanted;
   - answers to the analyst's questions, including which assumptions are accepted and how open gaps are handled;
   - for existing files: overwrite them (yes or no), or use different file names.

Then **end your turn and wait**. Do not continue to Step 4 in the same turn.

## Step 4: Phase 2 (test design)

Continue only after explicit approval. Delegate to `team-qa:test-case-designer` with a message containing these labelled sections:

- **APPROVED PLAN:** the full plan text, including any changes the user asked for.
- **USER DECISIONS:** the user's approval message, quoted word for word.
- **REQUIREMENTS FILE:** the path.
- **OUTPUT FOLDER** and **FILE NAMES.**
- **OVERWRITE:** "yes" or "no", exactly as the user decided.

If the designer stops, for example because something in the approval is missing or conflicts with the source, show its message to the user and ask. Do not work around it.

## Step 5: Independent review

Delegate to `team-qa:qa-report-reviewer` with the output folder and the requirements file as the source.

## Step 6: Present the results

Show the user:
1. The files written.
2. The designer's summary and its verification results.
3. The reviewer's findings, numbered, with their severity.
4. The open points from both agents.

Then ask whether any findings should be fixed, and stop.

**Fixes:** only if the user explicitly approves specific findings, delegate to `team-qa:test-case-designer` with:
- **APPROVED PLAN:** "Apply only these approved fixes to the existing files", followed by the approved findings;
- **USER DECISIONS:** the user's message, quoted word for word;
- **OVERWRITE:** "yes" for the files being fixed.

Then offer one more review and stop.
