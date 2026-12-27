# Team QA Plugin

[![CI](https://github.com/Nima168/Team-QA-Engineering-Toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Nima168/Team-QA-Engineering-Toolkit/actions/workflows/ci.yml)

A Claude Code plugin with two QA workflows that share one set of evidence rules:

1. **Requirements to test cases:** turn a requirements document into traceable test scenarios, test cases and a coverage report.
2. **Execution results to analysis:** turn a test results file (CSV or other delimited text) into an execution summary, failure analysis, recommendations and a data-quality report.

Every workflow shows you a plan first and writes nothing until you approve it. An independent reviewer then checks the reports. Hooks guard your source files throughout.

## Why it exists

AI-written QA reports can go wrong in predictable ways:

- they invent results or root causes;
- they count skipped tests as passed or failed;
- they lose the link between test IDs and requirements;
- they change the source data.

This plugin builds rules against these mistakes into every step:

- **Every statement is labelled.** Test design content is marked documented, assumption, needs clarification or gap. Analysis content is marked observation, hypothesis or recommendation.
- **Figures come from a script** and are cross-checked by a separate recount.
- **Source files are protected** by hooks.

## What's included

| Type | Name | What it does | Writes files? |
|---|---|---|---|
| Agent | `requirements-analyst` | Reads a requirements document and returns the requirements, gaps, assumptions and a test-design plan | No |
| Agent | `test-case-designer` | Writes scenarios, test cases and a coverage report from an approved plan, then checks IDs and counts | After approval |
| Agent | `execution-analyst` | Phase 1: runs the metrics script and returns a plan. Phase 2: writes the 4 analysis reports | After approval |
| Agent | `qa-report-reviewer` | Checks finished reports against their source and returns findings ranked by severity | No |
| Skill | `qa-evidence-standards` | Shared rules: protect inputs, invent nothing, keep traceability, label certainty, count correctly | — |
| Skill | `requirements-test-design` | Test-design method, ID scheme and output templates | — |
| Skill | `execution-report-analysis` | Analysis method, output templates and the read-only metrics script | — |
| Command | `/team-qa:generate-tests` | Runs the requirements-to-test-cases workflow | Through agents |
| Command | `/team-qa:analyze-execution` | Runs the execution-analysis workflow | Through agents |
| Command | `/team-qa:review-reports` | Runs a read-only review of existing reports | No |
| Hook | H1 `protect_inputs` | Denies Write, Edit and NotebookEdit calls on protected files | — |
| Hook | H2 `guard_bash` | Denies Bash or PowerShell commands that run tests or could change protected files | — |
| Hook | H3 `validate_report` | After a report is saved, checks it and tells Claude what to fix | — |
| Hook | H4 `snapshot_inputs` | Records SHA-256 hashes of protected files when a session starts | — |
| Hook | H5 `verify_integrity` | At the end of each turn, reports any change to protected files once | — |

The three commands are skills that only you can start. Claude can't start them on its own. The three workflow skills aren't shown in the `/` menu; they're loaded into the agents.

## How it works

```mermaid
flowchart LR
    U([You]) -->|"/team-qa:analyze-execution"| C[Command]
    C -->|Phase 1| P[Agent: plan only]
    P -->|plan| C
    C -->|shows plan, stops| U
    U -->|explicit approval| C
    C -->|approved plan| W[Agent: writes reports]
    W --> R[qa-report-reviewer]
    R -->|findings| C
    C -->|fixes only if you approve| U
    H{{Hooks H1-H5}} -.->|guard| P
    H -.->|guard| W
```

- **Commands** coordinate the workflow in your conversation. **Agents** do the work, because the QA rules are loaded into them.
- Agents can't pause for approval, so the command stops after Phase 1 and waits for you. A partial or unclear reply isn't treated as approval.
- **Hooks** also apply to tool calls made by the agents.

## Requirements

| Requirement | Notes |
|---|---|
| Claude Code | Tested with 2.1.358 |
| Python 3 | The scripts are written for Python 3.8+ and use only the standard library. Their syntax is checked against 3.8, but they have only been **run** on 3.14 (Windows, Linux and macOS). `python3` and `python` are both tried |
| bash | The hooks start through `hooks/run_hook.sh`. On Windows this needs Git Bash |

## Installation

The repository is a Claude Code marketplace named `team-qa-toolkit`, defined in `.claude-plugin/marketplace.json`. Source code: [github.com/Nima168/Team-QA-Engineering-Toolkit](https://github.com/Nima168/Team-QA-Engineering-Toolkit).

```bash
# 1. Add the marketplace from GitHub
claude plugin marketplace add Nima168/Team-QA-Engineering-Toolkit

#    ...or from a local clone (path to the repository root)
claude plugin marketplace add "/path/to/Team-QA-Engineering-Toolkit"

# 2. Install the plugin (scope: user by default; or --scope project / --scope local)
claude plugin install team-qa@team-qa-toolkit

# 3. Check
claude plugin list
```

Inside a Claude Code session, the equivalent commands are `/plugin marketplace add Nima168/Team-QA-Engineering-Toolkit` and `/plugin install team-qa@team-qa-toolkit`.

To uninstall:

```bash
claude plugin uninstall team-qa@team-qa-toolkit
claude plugin marketplace remove team-qa-toolkit
```

For development, you can load the plugin without installing it: `claude --plugin-dir ./team-qa-plugin`.

- **Installed from GitHub:** Claude Code copies the plugin into its plugin cache. To get a newer version, use Claude Code's standard update commands: `claude plugin marketplace update team-qa-toolkit`, then `claude plugin update team-qa@team-qa-toolkit`. Updating hasn't been tested with this plugin.
- **Installed from a local clone:** the plugin is loaded directly from the `team-qa-plugin` folder. Changes take effect when the next session starts.

## Configuration

The agents, skills and commands work without any configuration. **The hooks are inactive until the project adds `.claude/team-qa-hooks.json`.** A minimal example:

```json
{
  "version": 1,
  "protected_paths": ["data/input/**", "docs/requirements/**"],
  "output_paths": ["reports/**"],
  "block_test_commands": true,
  "allowed_scripts": ["${CLAUDE_PLUGIN_ROOT}/skills/execution-report-analysis/scripts/compute_metrics.py"]
}
```

| Setting | Purpose |
|---|---|
| `protected_paths` | Files that must not be changed. Patterns are relative to the project root; `**` matches any number of folders |
| `output_paths` | Reports that H3 checks after they are saved |
| `block_test_commands` | Deny commands that run tests, such as `pytest`, `npm test` or `go test`. Use `test_command_exceptions` to allow specific commands |
| `allowed_scripts` | Scripts that may read protected files. The execution-analyst needs the metrics script listed here |
| `report_checks` | Optional H3 checks: required sections, wording warnings, ID traceability |

An invalid configuration makes H1 and H2 **deny every write and command** until you fix the file yourself. All settings, how patterns are read, and the guard rules are described in [hooks/CONFIG.md](hooks/CONFIG.md).

The commands don't grant any tool permissions, so Claude Code's normal permission prompts still apply.

## Usage

All three commands take the arguments in order. Put a path in quotes if it contains spaces. If a required argument is missing, the command stops and asks for it. If no output folder is given, it suggests one but doesn't choose it for you.

### `/team-qa:generate-tests [requirements-file] [output-dir]`

1. The **requirements-analyst** reads the document and returns a plan: requirements, gaps, proposed assumptions, ID scheme and file structure.
2. **It stops.** You approve the plan, answer its questions, and say whether existing files may be overwritten.
3. The **test-case-designer** writes `test_scenarios.md`, `test_cases.md` and `coverage_report.md`, then checks counts and IDs with a read-only script.
4. The **qa-report-reviewer** checks the files, and you see its findings. Fixes are made only if you approve them.

### `/team-qa:analyze-execution [results-file] [output-dir]`

1. The **execution-analyst** runs the metrics script and returns a plan: column mapping, status mapping, data-quality findings and report structure. It writes nothing.
2. **It stops.** You approve the plan, decide how any unmapped status values are treated, and confirm the output folder.
3. The analyst writes `execution_summary.md`, `failure_analysis.md`, `recommendations.md` and `data_quality_report.md`, and recounts the key figures independently.
4. The **qa-report-reviewer** checks the reports, and you see its findings. Fixes are made only if you approve them.

Supported input: one delimited text file (comma, semicolon, tab or pipe) with a header row. Column names are detected automatically, and you confirm the mapping in step 2.

### `/team-qa:review-reports [output-dir] [source-file]`

The **qa-report-reviewer** checks the Markdown reports in the folder and returns findings ranked by severity. **No files are changed.** Without a source file, it checks internal consistency only. Fixes go to the agent that wrote the reports, and only after you approve them.

### Example approval

> Approved. I accept the column and status mappings. Treat the value `Blocked` as skipped. The duration meaning is not documented. Create the four reports in `output`; overwrite: no.

## Example use cases

Two completed examples in this repository show the kind of input and output involved. They are **reference examples only, not plugin dependencies**: the plugin doesn't read them or need them.

- [Use case 1: test generation](../use-case-1-test-generation/): requirements document to scenarios, test cases and coverage.
- [Use case 2: execution analysis](../use-case-2-execution-analysis/): test results CSV to four analysis reports.

## Project structure

```
team-qa-plugin/
├── .claude-plugin/
│   ├── plugin.json                 # plugin manifest (name, version, author, licence)
│   └── icon.png                    # plugin icon
├── agents/                         # the 4 subagents
├── skills/
│   ├── qa-evidence-standards/      # shared rules
│   ├── requirements-test-design/   # test-design method and templates
│   ├── execution-report-analysis/  # analysis method, templates, scripts/compute_metrics.py
│   ├── generate-tests/             # command
│   ├── analyze-execution/          # command
│   └── review-reports/             # command
├── hooks/
│   ├── hooks.json                  # event and matcher wiring
│   ├── run_hook.sh                 # finds a working Python and runs a hook
│   ├── default-config.json         # generic list of test commands
│   ├── CONFIG.md                   # configuration reference
│   └── scripts/                    # the 5 hook scripts and shared modules
├── LICENSE                         # MIT
└── README.md
```

The tests are in `tests/` at the repository root, outside the plugin.

## Testing and validation

Run these from the repository root:

```bash
python -m unittest discover -s tests
claude plugin validate .                 # marketplace
claude plugin validate ./team-qa-plugin  # plugin
```

**Automated tests: 160, all passing.**

| Test file | Tests | Covers |
|---|---:|---|
| `test_compute_metrics.py` | 44 | Metrics script: known answers for use case 2, other file layouts, encodings, delimiters, validation findings, error handling, input never modified |
| `test_hooks.py` | 72 | All 5 hooks: allow and block cases, path and pattern handling, shell parsing, Python bypass attempts, change reporting, fail-closed behaviour |
| `test_agent_definitions.py` | 18 | Agent fields, tool lists (read-only agents can't write or run commands), skill references |
| `test_commands.py` | 12 | Command fields, arguments, the approval stop, agent references, read-only review |
| `test_skill_content.py` | 7 | The four evidence-strength levels and the data-quality classification |
| `test_marketplace.py` | 7 | Marketplace location, fields, and the plugin entry |

**Live checks** were run with `claude -p`, continuing sessions with `--resume`, in scratch projects using copies of the example inputs:

- The skills load into each agent when it runs as a subagent.
- Both writing commands stopped after Phase 1 and wrote nothing. A partial approval also wrote nothing.
- After approval, both commands wrote their reports and ran the review, and the source file hashes stayed the same.
- The review command changed no files.
- H1 and H2 denied writes to protected files, both in the main conversation and inside a subagent.
- H3 reported problems without blocking the write.
- H5 reported an outside change once, without repeating it.
- The marketplace was added **from a local folder and from GitHub**, and the plugin installed at local scope each time. In both cases the installed copy loaded the commands and hooks and ran a command's Phase 1. With the GitHub install, the copy that ran was the one in Claude Code's plugin cache. The plugin was then uninstalled.

`claude plugin validate --strict` passes for both the marketplace and the plugin.

### Continuous integration

GitHub Actions runs [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) on every push to `main` and on every pull request:

| Job | Runs on | What it checks |
|---|---|---|
| Tests | Windows, Linux, macOS (Python 3.14) | `python -m unittest discover -s tests -v`: all six test files |
| Plugin and marketplace validation | Linux (Claude Code 2.1.358) | `claude plugin validate --strict` on the plugin and on the marketplace. Warnings count as failures |

The badge at the top of this page shows the result of the latest run.

## Limitations

- **Hooks are guardrails, not a security boundary.** H2 reads command text. It can't see files written indirectly by scripts, and it denies anything it can't resolve, so it also blocks some harmless commands, such as `git checkout <branch>`, `node -e`, or `rm "$F"`. The Python check is static inspection.
- **The approval stop is an instruction to Claude, not a technical lock.** It is backed up by the agents' own rule to write only with an approved plan.
- **Results from the agents vary between runs** (for example, the number of scenarios or findings). Figures from the metrics script don't vary.
- **Supported inputs:** delimited text with a header row for results, and Markdown or plain text for requirements. JUnit XML, JSON and Excel are not supported.
- **Platforms tested:** live Claude Code sessions on Windows 11 only. The automated tests also pass on Linux and macOS in CI, but live sessions there haven't been tested.
- **MultiEdit** isn't available in Claude Code 2.1.358. The H1 matcher includes it in case a version has it.
- **Don't run the agents with `claude --agent`:** the skills are loaded only when an agent runs as a subagent, which is how the commands use them.
- H3 only checks reports written with Write or Edit, and its wording warnings can produce false positives. Paths outside the project root and MCP tools aren't checked by the hooks.

## Licence

MIT. See [LICENSE](LICENSE).
