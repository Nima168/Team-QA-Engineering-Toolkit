"""H3 validate_report (PostToolUse: Write | Edit | MultiEdit).

Runs after a Markdown file inside a configured output path has been written, and
asks Claude to correct any problems found. The write has already happened: the
feedback always says the file was saved and never claims to have stopped anything.

Feedback is sent as hookSpecificOutput.additionalContext, not decision "block", so
Claude Code does not label it as a blocking error.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import team_qa_hooks as th  # noqa: E402

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^\s*#{1,6}\s+(.*)$")


def feedback(text):
    th.emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})


def find_required(lines, alternatives):
    for alt in alternatives:
        word = re.escape(alt)
        rx = re.compile(r"^\s*#{1,6}\s.*\b" + word + r"\b|\*\*[^*]*\b" + word + r"\b[^*]*\*\*", re.IGNORECASE)
        if any(rx.search(l) for l in lines):
            return True
    return False


def unescaped_pipes(line):
    count, i = 0, 0
    while i < len(line):
        if line[i] == "\\":
            i += 2
            continue
        if line[i] == "|":
            count += 1
        i += 1
    return count


def check_tables(lines, in_code):
    problems, table = [], []

    def finish():
        if len(table) >= 2:
            expected = table[0][1]
            bad = [n for n, c in table[1:] if c != expected]
            if bad:
                problems.append("table starting at line {} has {} columns in the header, but line(s) {} "
                                "have a different number".format(table[0][0], expected, ", ".join(map(str, bad))))
        table.clear()

    for n, line in enumerate(lines, 1):
        if not in_code[n - 1] and line.lstrip().startswith("|"):
            s = line.strip()
            cells = unescaped_pipes(s) - (1 if s.startswith("|") else 0) - (1 if s.endswith("|") and not s.endswith("\\|") else 0) + 1
            table.append((n, cells))
        else:
            finish()
    finish()
    return problems


def main():
    hook_input = th.read_hook_input()
    tool_input = hook_input.get("tool_input") or {}
    target = tool_input.get("file_path") or tool_input.get("path")
    if not isinstance(target, str) or not target.lower().endswith(".md"):
        return
    root = th.project_root(hook_input)
    try:
        cfg = th.load_config(root)
    except th.ConfigError as e:
        feedback("{} was saved but could not be validated: the team-qa configuration is invalid ({}). "
                 "No report checks were performed.".format(target, e))
        return
    if cfg is None or not cfg.outputs:
        return
    abs_path = th.to_abs(target, os.path.realpath(hook_input.get("cwd") or root))
    rel = th.rel_to_root(abs_path, root)
    if not cfg.outputs.match(rel):
        return
    try:
        with open(abs_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError as e:
        feedback("{} was saved but could not be read for validation ({}). No report checks were "
                 "performed.".format(rel, e))
        return

    lines = text.splitlines()
    in_code, inside = [], False
    for line in lines:
        if FENCE.match(line):
            in_code.append(True)
            inside = not inside
            continue
        in_code.append(inside)
    visible = [l for l, c in zip(lines, in_code) if not c]

    problems = []
    for alternatives in cfg.required_elements:
        if not find_required(visible, alternatives):
            problems.append("missing required element: {} (looked for a heading or bold label)".format(
                " or ".join(alternatives)))
    problems.extend(check_tables(lines, in_code))

    section = ""
    for n, line in enumerate(lines, 1):
        if in_code[n - 1]:
            continue
        m = HEADING.match(line)
        if m:
            section = m.group(1).lower()
            continue
        if "hypothes" in section:
            continue
        for phrase in cfg.wording_warnings:
            if phrase.lower() in line.lower():
                problems.append("wording to review at line {}: '{}' (may be a false positive)".format(n, phrase))

    for t in cfg.traceability:
        if not t["reports"].match(rel):
            continue
        try:
            with open(t["source"], "r", encoding="utf-8", errors="replace") as f:
                source_ids = set(t["id_pattern"].findall(f.read()))
        except OSError:
            problems.append("traceability could not be checked: source {} was not found".format(t["source_rel"]))
            continue
        missing = sorted(set(t["id_pattern"].findall(text)) - source_ids)
        if missing:
            problems.append("IDs not found in {}: {}".format(t["source_rel"], ", ".join(missing[:20])))

    if problems:
        feedback("{} was saved. validate_report found these problems; please correct them in the file:\n- {}"
                 .format(rel, "\n- ".join(problems)))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.stderr.write("team-qa validate_report could not run ({}: {}); the file was saved and "
                         "has not been validated.\n".format(type(e).__name__, e))
        sys.exit(1)
