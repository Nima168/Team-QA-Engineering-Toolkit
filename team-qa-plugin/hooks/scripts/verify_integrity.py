"""H5 verify_integrity (Stop).

Compares protected input files with the session baseline from snapshot_inputs.
Each new change (a path plus its current state) is reported once: the stop is
blocked one time so Claude tells the user. A file that changes again is reported
again; a file restored to its baseline is noted without blocking.
Never asks Claude to restore files. Exits at once when stop_hook_active is true.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import team_qa_hooks as th  # noqa: E402

REMOVED = "<removed>"


def message(text):
    th.emit({"systemMessage": text})


def main():
    hook_input = th.read_hook_input()
    if hook_input.get("stop_hook_active"):
        return  # Claude is already continuing because of a Stop hook: never block again
    root = th.project_root(hook_input)
    try:
        cfg = th.load_config(root)
    except th.ConfigError as e:
        message("team-qa: the integrity check could not be performed because the hook configuration is "
                "invalid ({}).".format(e))
        return
    if cfg is None or not cfg.protection_configured:
        return
    state_path = th.state_file(hook_input.get("session_id"))
    try:
        state = th.read_json(state_path)
    except (OSError, ValueError):
        message("team-qa: no input baseline exists for this session, so the integrity check could not be "
                "performed.")
        return

    notes = []
    if state.get("config_sha256") != cfg.sha256:
        notes.append("the hook configuration changed after the baseline was taken; this check uses the "
                     "patterns recorded in the baseline ({})".format(", ".join(state.get("patterns", []))))
    patterns = th.PatternSet(state.get("patterns", []))
    baseline = state.get("files", {})
    current = th.hash_protected(root, patterns)
    reported = state.get("reported", {})

    changes = {}
    for rel in sorted(set(baseline) | set(current)):
        before, after = baseline.get(rel), current.get(rel)
        if before == after:
            continue
        kind = "added" if before is None else "removed" if after is None else "changed"
        changes[rel] = (kind, after or REMOVED)

    new = [(rel, kind) for rel, (kind, sig) in changes.items() if reported.get(rel) != sig]
    restored = sorted(rel for rel in reported if rel not in changes)
    for rel in restored:
        del reported[rel]
    for rel, _ in new:
        reported[rel] = changes[rel][1]
    if new or restored:
        state["reported"] = reported
        th.write_json_atomic(state_path, state)

    if restored:
        notes.append("these protected files match their baseline again: {}".format(", ".join(restored)))
    if new:
        listing = "; ".join("{} ({})".format(rel, kind) for rel, kind in new)
        th.emit({
            "decision": "block",
            "reason": ("team-qa verify_integrity: protected input files changed during this session: {}. "
                       "Report this to the user, including which files changed. Do not restore, revert or "
                       "modify these files.".format(listing)),
            "systemMessage": "team-qa: protected input files changed: {}{}".format(
                listing, (". Note: " + "; ".join(notes)) if notes else ""),
        })
        return
    if notes:
        message("team-qa: " + "; ".join(notes) + ".")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.stderr.write("team-qa verify_integrity could not run ({}: {}); the integrity check was not "
                         "performed.\n".format(type(e).__name__, e))
        sys.exit(1)
