#!/usr/bin/env bash
# Launch one team-qa hook script with a working Python 3.8+ interpreter.
# Tries python3, then python, and checks that each one actually runs (on Windows,
# python3 can be a Microsoft Store placeholder that only prints an install message).
# If no interpreter works, the guard hooks (protect_inputs, guard_bash) exit 2 so the
# action is blocked; the other hooks exit 1, which Claude Code treats as non-blocking.

hook="$1"
case "$hook" in
  protect_inputs|guard_bash) fail_code=2 ;;
  validate_report|snapshot_inputs|verify_integrity) fail_code=1 ;;
  *) echo "team-qa hooks: unknown hook name '$hook'" >&2; exit 2 ;;
esac

dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

for py in python3 python; do
  if command -v "$py" >/dev/null 2>&1 &&
     "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' </dev/null >/dev/null 2>&1; then
    exec "$py" -I "$dir/scripts/$hook.py"
  fi
done

echo "team-qa hooks: no working Python 3.8+ interpreter found (tried python3, python); $hook did not run" >&2
exit "$fail_code"
