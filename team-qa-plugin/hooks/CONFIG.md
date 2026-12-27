# team-qa Hooks: Configuration and Limitations

The plugin's five hooks protect a project's source inputs while QA work runs. They do nothing until the project adds a configuration file.

> **Hooks are guardrails, not a security boundary.** They inspect tool inputs and command text before or after a tool runs. They cannot see everything a program does, and they cannot undo a change. Keep backups and version control for anything that matters.

## 1. The five hooks

| Hook | Event | What it does |
|---|---|---|
| `protect_inputs` | PreToolUse: `Write\|Edit\|MultiEdit\|NotebookEdit` | Denies a write to a protected path |
| `guard_bash` | PreToolUse: `Bash\|PowerShell` | Denies commands that run tests or could change a protected path |
| `validate_report` | PostToolUse: `Write\|Edit\|MultiEdit` | Checks Markdown reports in output paths **after** they are saved, and asks Claude to correct problems |
| `snapshot_inputs` | SessionStart | Records the SHA-256 of each protected file as the session baseline |
| `verify_integrity` | Stop | Compares protected files with the baseline and reports each new change once |

`MultiEdit` is matched for Claude Code versions that have it; it is not present in every version.

## 2. Where the configuration lives

- Default: `{project root}/.claude/team-qa-hooks.json`.
- Override: set the environment variable `TEAM_QA_HOOKS_CONFIG` to another file (absolute, or relative to the project root). If the variable points to a missing file, that is a configuration error.
- **Project root** is `$CLAUDE_PROJECT_DIR` (the folder the session started in), or the hook input's `cwd` if that is not set.

## 3. Settings

```json
{
  "version": 1,
  "protected_paths": ["data/input/**", "**/requirements/**"],
  "output_paths": ["reports/**"],
  "block_test_commands": true,
  "test_commands": null,
  "test_command_exceptions": ["python -m unittest discover -s tests"],
  "allowed_scripts": ["${CLAUDE_PLUGIN_ROOT}/skills/execution-report-analysis/scripts/compute_metrics.py"],
  "report_checks": {
    "required_elements": ["Source|Data source", "Method", "Limitations"],
    "wording_warnings": ["root cause is", "caused by", "fully tested", "100% covered"],
    "traceability": [
      {"reports": "reports/*.md", "source": "data/input/results.csv", "id_pattern": "TC-[0-9]+"}
    ]
  }
}
```

The paths above are examples. The plugin ships no project paths.

| Setting | Default | Meaning |
|---|---|---|
| `version` | `1` | Must be 1 |
| `protected_paths` | `[]` | Patterns for files that must not be changed. Empty means no input protection |
| `output_paths` | `[]` | Patterns for reports that `validate_report` checks. Writing elsewhere is allowed |
| `block_test_commands` | `true` | Deny commands that run tests |
| `test_commands` | `null` | Command prefixes treated as test runs. `null` uses the generic list in `default-config.json` |
| `test_command_exceptions` | `[]` | Command prefixes allowed even though they match a test command |
| `allowed_scripts` | `[]` | Scripts that `python` may run with protected files as arguments. `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PROJECT_DIR}` are expanded |
| `report_checks.required_elements` | `[]` | Each entry must appear as a heading or bold label. `A\|B` means either |
| `report_checks.wording_warnings` | `[]` | Phrases flagged for review outside Hypotheses sections |
| `report_checks.traceability` | `[]` | IDs matching `id_pattern` in matching reports must exist in `source` |

Unknown settings are a configuration error, so that a typo cannot silently turn protection off.

Command prefixes are compared word by word. The program name is normalised, so `python3`, `py` and `C:\...\python.exe` all count as `python`. Prefixes written in a command, such as `ALLOW=1 pytest`, are never treated as permission.

## 4. How patterns are read

- Patterns are **relative to the project root** and use `/`, on every platform.
- `*` matches within one folder or file name. `?` matches one character.
- `**` matches zero or more folders when more segments follow, and everything below when it is last.
- A trailing `/` means the same as `/**`: `input/` protects everything under `input`.

| Pattern | Matches | Does not match |
|---|---|---|
| `input/**` | `input/a.csv`, `input/x/b.csv` | `data/input/a.csv` |
| `**/input/**` | `input/a.csv`, `p/q/input/a.csv` | `inputs/a.csv` |
| `use-case-*/input/**` | `use-case-2/input/r.csv` | `use-case-2/output/r.md` |
| `**/*.csv` | `a.csv`, `x/y/a.csv` | `a.csvx` |

- Matching ignores case on Windows and respects it elsewhere.
- A target path is resolved to an absolute real path (following `..` and symlinks) before matching. Windows `D:\…`, Git Bash `/d/…` and `D:/…` forms are all understood.
- **Paths outside the project root are never protected.**
- Absolute patterns, empty patterns, and patterns containing `.`, `..` or `\` are configuration errors.

## 5. What happens when

| Situation | `protect_inputs` / `guard_bash` | `validate_report` / `snapshot_inputs` / `verify_integrity` |
|---|---|---|
| No configuration file | Inactive | Inactive; `snapshot_inputs` tells Claude that protection is not configured |
| Invalid configuration | **Deny every write / every command** until the user fixes the file. Claude cannot fix it, because writes are denied | Each says its check could not be performed |
| Python not found, or a hook crashes | **Deny** (the launcher exits 2 and `onFailure` is `block`) | Report the problem; the action is not blocked |

## 6. `guard_bash` rules

A command is split on `;`, `&&`, `||`, `|`, `&` and new lines. Quotes, escapes, heredocs, `$(…)`, backticks, `<(…)`, `bash -c`, `eval` and `powershell -Command` are followed. Each simple command is then checked:

1. **Test runs:** denied if the command matches `test_commands` and no exception applies. Only the program and its leading words count, so `echo pytest` is allowed.
2. **Read-only commands** (for example `cat`, `grep`, `head`, `wc`, `sha256sum`, `ls`, `diff`, `Get-Content`, `Get-FileHash`, `Select-String`, `Import-Csv`) are allowed, even on protected files.
3. **Writes:** output redirection, `tee`, `rm`, `mv`, `cp` and `ln` to a protected path, `sed -i`, `truncate`, `touch`, `chmod`, `dd of=`, `Set-Content`, `Out-File`, `Remove-Item`, `Move-Item` and similar are denied when a target is protected or **cannot be resolved** (it contains a variable, a substitution, brace expansion, or a path relative to an unknown folder). A folder that contains protected files counts as protected.
4. **`git`** subcommands that can rewrite the working tree (`checkout`, `switch`, `restore`, `reset`, `clean`, `stash`, `merge`, `rebase`, `pull` and others) are denied while protection is configured.
5. **Python:** `python <script>` is allowed with protected arguments only if the script is in `allowed_scripts`. Inline code (`-c`, a quoted heredoc, or a here-string) is allowed only if a static check shows it is read-only (section 7). Code from a pipe or a redirected file, and unquoted heredocs containing `$` or backticks, are denied.
6. **Other inline code** (`node -e`, `perl -e`, `ruby -e`, encoded PowerShell, and similar) is denied while protection is configured.
7. **Any other program** is denied if one of its arguments is a protected path, contains a variable, or cannot be resolved.

## 7. The Python read-only check

The code is parsed with Python's `ast` module (it is not run). It is allowed only if all of the following hold:

- Imports come only from: `re`, `sys`, `json`, `csv`, `hashlib`, `collections`, `statistics`, `math`, `itertools`, `functools`, `datetime`, `decimal`, `fractions`, `string`, `textwrap`, `unicodedata`, `io`, `os`, `pathlib`. There are no relative or `*` imports.
- `os` is used only for `path`, `stat`, `listdir`, `scandir`, `walk`, `getcwd` and `sep`. `io` is used only for `StringIO`, `BytesIO`, `TextIOWrapper` and `open`.
- Every `open()`, `io.open()` and `.open()` has no mode, or a literal mode made only of `r`, `b` and `t`. There are no `*args`, `**kwargs` or `opener`.
- There is no `exec`, `eval`, `compile`, `__import__`, `globals`, `locals`, `vars`, `setattr`, `delattr`, `breakpoint`, no `getattr` with a computed name, and no dunder names or attributes (except `__name__`, `__file__`, `__doc__`).
- `open`, `getattr` and imported modules are only used directly. Assigning them to another name, or rebinding an imported name, is denied.
- There are no attributes that change files: `write_text`, `write_bytes`, `unlink`, `rmdir`, `mkdir`, `touch`, `chmod`, `rename`, `symlink_to`, `hardlink_to`, and `replace` when `pathlib` is imported.

Because the check only allows file access in read mode, it does not matter how a path is built.

## 8. `validate_report`

- It runs only for `.md` files that match `output_paths`, after Write or Edit.
- It checks required elements, consistent table column counts (ignoring escaped `\|` and fenced code), wording warnings, and optional traceability.
- Its message always begins "*{file} was saved.*" It cannot undo the write, and it never says it did.
- The message is sent as `hookSpecificOutput.additionalContext`, not as `decision: "block"`, so Claude Code does not label it as a blocking error.

## 9. `snapshot_inputs` and `verify_integrity`

- The baseline is stored in `${CLAUDE_PLUGIN_DATA}/snapshots/{session id}.json`, or in the system temp folder if that variable is not set.
- `startup` takes a new baseline. `resume`, `clear` and `compact` keep an existing one.
- At each Stop, files that were added, removed or changed since the baseline are listed. Each change is identified by its path and current hash, and is reported **once**:
  - A new change blocks the stop one time, so Claude reports it. Claude is told **not** to restore or modify the files.
  - A file that changes again has a new hash and is reported again.
  - A file restored to its baseline is noted without blocking.
- When `stop_hook_active` is true, the hook exits immediately, so it can never cause a loop.
- If the configuration changed after the baseline, the comparison uses the patterns stored in the baseline, and a note says so.

## 10. Known limitations

1. `guard_bash` reads command text. It cannot see:
   - scripts that write files indirectly;
   - aliases, functions or variables set in earlier commands;
   - symlinks created during the command;
   - programs that are not recognised as writing.
   It denies what it cannot resolve, so it will also deny some harmless commands.
2. The Python check is static inspection and can be wrong. Ambiguous code is denied.
3. Tools other than Bash, PowerShell, Write, Edit, MultiEdit and NotebookEdit (for example MCP tools) are not checked.
4. A change made outside Claude Code is only reported afterwards, at Stop.
5. Paths outside the project root are not protected.
6. `validate_report` only sees reports written with Write or Edit, and wording warnings will produce false positives.
7. Each hook starts Python twice (an interpreter check, then the script), which adds a short delay to every matched tool call.
8. The launcher needs `bash` (Git Bash on Windows).
