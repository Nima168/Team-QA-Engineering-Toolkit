"""H4 snapshot_inputs (SessionStart: startup | resume | clear | compact).

Records the SHA-256 of every protected input file as this session's baseline, and
tells Claude which files are protected. On resume, clear and compact an existing
baseline is kept, so later changes are still compared with the original state.
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import team_qa_hooks as th  # noqa: E402


def context(text):
    th.emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}})


def main():
    hook_input = th.read_hook_input()
    root = th.project_root(hook_input)
    try:
        cfg = th.load_config(root)
    except th.ConfigError as e:
        context("team-qa: the hook configuration is invalid ({}). No input snapshot was taken, so the "
                "integrity check cannot be performed. Until the user fixes it, protect_inputs denies all "
                "file writes and guard_bash denies all shell commands.".format(e))
        return
    if cfg is None:
        path, _ = th.config_location(root)
        context("team-qa: input protection is not configured (no {} found), so the team-qa hooks are "
                "inactive in this project.".format(path))
        return
    if not cfg.protection_configured:
        context("team-qa: no protected_paths are configured, so no input snapshot was taken.")
        return

    source = hook_input.get("source", "startup")
    state_path = th.state_file(hook_input.get("session_id"))
    if source != "startup" and os.path.exists(state_path):
        try:
            state = th.read_json(state_path)
            context("team-qa: keeping the input baseline from earlier in this session ({} protected files; "
                    "patterns: {}). Do not modify, move or delete protected inputs.".format(
                        len(state.get("files", {})), ", ".join(state.get("patterns", []))))
            return
        except (OSError, ValueError):
            pass  # unreadable baseline: take a new one below

    files = th.hash_protected(root, cfg.protected)
    th.write_json_atomic(state_path, {
        "version": 1,
        "session_id": hook_input.get("session_id"),
        "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": source,
        "root": root,
        "config_path": cfg.path,
        "config_sha256": cfg.sha256,
        "patterns": cfg.protected.patterns,
        "files": files,
        "reported": {},
    })
    context("team-qa: {} protected input files recorded (patterns: {}). Do not modify, move or delete "
            "them; write results to an output location. Changes are reported when the turn ends.".format(
                len(files), ", ".join(cfg.protected.patterns)))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.stderr.write("team-qa snapshot_inputs could not run ({}: {}); no baseline was recorded and "
                         "the integrity check cannot be performed.\n".format(type(e).__name__, e))
        sys.exit(1)
