"""H1 protect_inputs (PreToolUse: Write | Edit | MultiEdit | NotebookEdit).

Denies a file-tool write whose target matches a configured protected pattern.
Otherwise prints nothing, so Claude Code's normal permission flow decides.
Fails closed: invalid configuration, unreadable input, a missing path field or an
unexpected error all deny the write.

Hooks are guardrails, not a security boundary.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import team_qa_hooks as th  # noqa: E402

PATH_FIELDS = ("file_path", "notebook_path", "path")


def main():
    try:
        hook_input = th.read_hook_input()
    except ValueError as e:
        th.pre_tool_deny("team-qa protect_inputs could not read the hook input ({}); the write was "
                         "denied. {}".format(e, th.GUARDRAIL_NOTE))
        return
    root = th.project_root(hook_input)
    try:
        cfg = th.load_config(root)
    except th.ConfigError as e:
        th.pre_tool_deny("team-qa protect_inputs: configuration error ({}). All file writes are denied "
                         "until the configuration is fixed by the user. {}".format(e, th.GUARDRAIL_NOTE))
        return
    if cfg is None or not cfg.protection_configured:
        return

    tool_input = hook_input.get("tool_input") or {}
    target = next((tool_input[f] for f in PATH_FIELDS if isinstance(tool_input.get(f), str)), None)
    if not target:
        th.pre_tool_deny("team-qa protect_inputs: no target path was found in the {} input, so the "
                         "write was denied. {}".format(hook_input.get("tool_name", "tool"), th.GUARDRAIL_NOTE))
        return

    base = os.path.realpath(hook_input.get("cwd") or root)
    abs_path = th.to_abs(target, base)
    rel = th.rel_to_root(abs_path, root)
    pattern = cfg.protected.match(rel)
    if pattern:
        th.pre_tool_deny(
            "team-qa protect_inputs: '{}' is a protected input (pattern '{}' in {}). Source inputs must "
            "not be modified; write results to an output location instead. {}".format(
                rel, pattern, cfg.path, th.GUARDRAIL_NOTE))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # fail closed
        th.pre_tool_deny("team-qa protect_inputs failed ({}: {}); the write was denied. {}".format(
            type(e).__name__, e, th.GUARDRAIL_NOTE))
