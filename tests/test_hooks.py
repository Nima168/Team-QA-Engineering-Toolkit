"""Allow/block tests for the five team-qa hooks.

Every test runs a hook script as a separate process with JSON on stdin, against a
temporary project with its own configuration and a temporary CLAUDE_PLUGIN_DATA.
No real project folder is touched.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "team-qa-plugin"
HOOKS = PLUGIN / "hooks"
SCRIPTS = HOOKS / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "hooks"
METRICS = PLUGIN / "skills" / "execution-report-analysis" / "scripts" / "compute_metrics.py"
IS_WINDOWS = os.name == "nt"
BASH = shutil.which("bash")

DEFAULT_CONFIG = {
    "version": 1,
    "protected_paths": ["input/**", "requirements/**"],
    "output_paths": ["output/**"],
    "block_test_commands": True,
    "test_command_exceptions": ["python -m unittest discover -s tests"],
    "allowed_scripts": ["${CLAUDE_PLUGIN_ROOT}/skills/execution-report-analysis/scripts/compute_metrics.py"],
    "report_checks": {
        "required_elements": ["Source|Data source", "Method", "Limitations"],
        "wording_warnings": ["root cause is", "fully tested"],
    },
}


def h3_feedback(test, out):
    """H3 output must be context only: no decision/reason keys, so no 'blocking error' label."""
    test.assertIsNotNone(out, "expected validate_report feedback")
    test.assertEqual(set(out), {"hookSpecificOutput"})
    hso = out["hookSpecificOutput"]
    test.assertEqual(set(hso), {"hookEventName", "additionalContext"})
    test.assertEqual(hso["hookEventName"], "PostToolUse")
    return hso["additionalContext"]


class HookCase(unittest.TestCase):
    config = DEFAULT_CONFIG

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="team-qa-hooks-"))
        self.proj = self.tmp / "proj"
        self.data = self.tmp / "plugin-data"
        for d in ("input", "requirements", "output", "docs", "a/b/input", ".claude"):
            (self.proj / d).mkdir(parents=True, exist_ok=True)
        (self.proj / "input" / "results.csv").write_text("id,status\nTC-001,PASS\n", encoding="utf-8")
        (self.proj / "requirements" / "req.md").write_text("FR-001\n", encoding="utf-8")
        (self.proj / "a" / "b" / "input" / "deep.csv").write_text("x\n", encoding="utf-8")
        (self.proj / "docs" / "notes.md").write_text("notes\n", encoding="utf-8")
        if self.config is not None:
            self.write_config(self.config)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_config(self, cfg):
        path = self.proj / ".claude" / "team-qa-hooks.json"
        path.write_text(cfg if isinstance(cfg, str) else json.dumps(cfg), encoding="utf-8")

    def env(self):
        env = {k: v for k, v in os.environ.items() if k != "TEAM_QA_HOOKS_CONFIG"}
        env.update(CLAUDE_PROJECT_DIR=str(self.proj), CLAUDE_PLUGIN_DATA=str(self.data),
                   CLAUDE_PLUGIN_ROOT=str(PLUGIN))
        return env

    def run_hook(self, name, payload, raw=None):
        proc = subprocess.run([sys.executable, "-I", str(SCRIPTS / (name + ".py"))],
                              input=raw if raw is not None else json.dumps(payload),
                              capture_output=True, text=True, env=self.env(), timeout=60)
        out = json.loads(proc.stdout) if proc.stdout.strip() else None
        return proc.returncode, out, proc.stderr

    # PreToolUse helpers ------------------------------------------------------
    def pre(self, hook, tool, tool_input, cwd=None):
        code, out, err = self.run_hook(hook, {
            "session_id": "t", "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": tool_input, "cwd": str(cwd or self.proj)})
        self.assertEqual(code, 0, err)
        if out is None:
            return None, ""
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "PreToolUse")
        return hso["permissionDecision"], hso["permissionDecisionReason"]

    def shell(self, command, tool="Bash", cwd=None):
        return self.pre("guard_bash", tool, {"command": command, "description": "test"}, cwd)

    def assertDenied(self, command, tool="Bash", contains=None, cwd=None):
        decision, reason = self.shell(command, tool, cwd)
        self.assertEqual(decision, "deny", "expected deny for {!r}".format(command))
        self.assertIn("guardrails, not a security boundary", reason)
        if contains:
            self.assertIn(contains, reason)

    def assertAllowed(self, command, tool="Bash", cwd=None):
        decision, reason = self.shell(command, tool, cwd)
        self.assertIsNone(decision, "expected allow for {!r}, got: {}".format(command, reason))

    def write_tool(self, path, tool="Write", field="file_path"):
        return self.pre("protect_inputs", tool, {field: str(path), "content": "x"})


# =========================================================================== H1

class TestProtectInputs(HookCase):

    def test_write_edit_notebookedit_to_protected_denied(self):
        self.assertEqual(self.write_tool(self.proj / "input" / "results.csv")[0], "deny")
        self.assertEqual(self.write_tool(self.proj / "requirements" / "req.md", "Edit")[0], "deny")
        d, reason = self.write_tool(self.proj / "input" / "nb.ipynb", "NotebookEdit", "notebook_path")
        self.assertEqual(d, "deny")
        self.assertIn("input/**", reason)

    def test_multiedit_shape_with_file_path_denied(self):
        self.assertEqual(self.write_tool(self.proj / "input" / "results.csv", "MultiEdit")[0], "deny")

    def test_new_file_inside_protected_folder_denied(self):
        self.assertEqual(self.write_tool(self.proj / "input" / "new.csv")[0], "deny")

    def test_output_and_unprotected_files_allowed(self):
        self.assertIsNone(self.write_tool(self.proj / "output" / "summary.md", "Edit")[0])
        self.assertIsNone(self.write_tool(self.proj / "docs" / "notes.md")[0])
        self.assertIsNone(self.write_tool(self.proj / "inputs.csv")[0])

    def test_relative_and_dotdot_paths_resolved(self):
        self.assertEqual(self.write_tool("input/results.csv")[0], "deny")
        self.assertEqual(self.write_tool(str(self.proj / "docs" / ".." / "input" / "results.csv"))[0], "deny")

    @unittest.skipUnless(IS_WINDOWS, "Windows path forms")
    def test_windows_spellings_denied(self):
        win = str(self.proj / "docs").replace("/", "\\") + "\\..\\INPUT\\Results.CSV"
        self.assertEqual(self.write_tool(win)[0], "deny")
        drive, rest = os.path.splitdrive(str(self.proj))
        gitbash = "/" + drive[0].lower() + rest.replace("\\", "/") + "/input/results.csv"
        self.assertEqual(self.write_tool(gitbash)[0], "deny")
        self.assertEqual(self.write_tool(str(self.proj).replace("\\", "/") + "/input/results.csv")[0], "deny")

    def test_missing_path_field_denied(self):
        d, reason = self.pre("protect_inputs", "Write", {"content": "x"})
        self.assertEqual(d, "deny")
        self.assertIn("no target path", reason)

    def test_unreadable_hook_input_denied(self):
        code, out, _ = self.run_hook("protect_inputs", None, raw="not json")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_outside_project_root_not_protected(self):
        outside = self.tmp / "input" / "x.csv"
        self.assertIsNone(self.write_tool(outside)[0])


class TestNoConfig(HookCase):
    config = None

    def test_all_hooks_inactive(self):
        self.assertIsNone(self.write_tool(self.proj / "input" / "results.csv")[0])
        self.assertIsNone(self.shell("rm -rf input && pytest")[0])
        code, out, _ = self.run_hook("validate_report", {"tool_name": "Write", "cwd": str(self.proj),
                                                         "tool_input": {"file_path": str(self.proj / "output" / "r.md")}})
        self.assertIsNone(out)
        code, out, _ = self.run_hook("verify_integrity", {"session_id": "t", "stop_hook_active": False})
        self.assertIsNone(out)

    def test_snapshot_says_not_configured(self):
        code, out, _ = self.run_hook("snapshot_inputs", {"session_id": "t", "source": "startup"})
        self.assertIn("not configured", out["hookSpecificOutput"]["additionalContext"])


class TestInvalidConfig(HookCase):
    config = "{ not json"

    def test_guards_fail_closed(self):
        d, reason = self.write_tool(self.proj / "docs" / "notes.md")
        self.assertEqual(d, "deny")
        self.assertIn("configuration error", reason)
        self.assertEqual(self.shell("ls")[0], "deny")

    def test_other_hooks_report_that_checks_could_not_run(self):
        (self.proj / "output" / "r.md").write_text("# x\n", encoding="utf-8")
        _, out, _ = self.run_hook("validate_report", {"tool_name": "Write", "cwd": str(self.proj),
                                                      "tool_input": {"file_path": str(self.proj / "output" / "r.md")}})
        self.assertIn("was saved but could not be validated", h3_feedback(self, out))
        _, out, _ = self.run_hook("snapshot_inputs", {"session_id": "t", "source": "startup"})
        self.assertIn("cannot be performed", out["hookSpecificOutput"]["additionalContext"])
        _, out, _ = self.run_hook("verify_integrity", {"session_id": "t", "stop_hook_active": False})
        self.assertIn("could not be performed", out["systemMessage"])
        self.assertNotIn("decision", out)

    def test_semantic_errors_are_config_errors(self):
        for bad in ({"protected_paths": ["/abs/**"]}, {"protected_paths": ["../x/**"]},
                    {"protected_paths": ["a\\b"]}, {"protected_paths": [""]},
                    {"protected_path": ["input/**"]}, {"version": 2},
                    {"block_test_commands": "yes"},
                    {"report_checks": {"traceability": [{"reports": "o/*.md", "source": "s", "id_pattern": "("}]}}):
            with self.subTest(config=bad):
                self.write_config(bad)
                self.assertEqual(self.write_tool(self.proj / "docs" / "notes.md")[0], "deny")

    def test_env_override_to_missing_file_is_error(self):
        self.write_config(DEFAULT_CONFIG)
        env = self.env()
        env["TEAM_QA_HOOKS_CONFIG"] = str(self.tmp / "missing.json")
        proc = subprocess.run([sys.executable, "-I", str(SCRIPTS / "protect_inputs.py")],
                              input=json.dumps({"tool_name": "Write", "cwd": str(self.proj),
                                                "tool_input": {"file_path": str(self.proj / "docs" / "n.md")}}),
                              capture_output=True, text=True, env=env)
        self.assertIn("does not exist", json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecisionReason"])


class TestPatternSemantics(HookCase):

    def check(self, patterns, path, expected):
        cfg = dict(DEFAULT_CONFIG, protected_paths=patterns)
        self.write_config(cfg)
        target = self.proj / path
        target.parent.mkdir(parents=True, exist_ok=True)
        d = self.write_tool(target)[0]
        self.assertEqual(d == "deny", expected, "{} vs {}".format(patterns, path))

    def test_root_relative_patterns(self):
        self.check(["input/**"], "input/a.csv", True)
        self.check(["input/**"], "input/x/b.csv", True)
        self.check(["input/**"], "a/b/input/deep.csv", False)
        self.check(["input/"], "input/x/b.csv", True)

    def test_double_star_prefix(self):
        self.check(["**/input/**"], "input/a.csv", True)
        self.check(["**/input/**"], "a/b/input/deep.csv", True)
        self.check(["**/input/**"], "inputs/a.csv", False)

    def test_single_star_stays_in_one_segment(self):
        self.check(["use-case-*/input/**"], "use-case-2/input/r.csv", True)
        self.check(["use-case-*/input/**"], "use-case-2/output/r.md", False)
        self.check(["use-case-*/input/**"], "x/use-case-2/input/r.csv", False)
        self.check(["*.csv"], "a/b/input/deep.csv", False)
        self.check(["**/*.csv"], "a/b/input/deep.csv", True)
        self.check(["**/*.csv"], "docs/a.csvx", False)


# =========================================================================== H2

class TestGuardBashReadOnly(HookCase):

    def test_read_only_commands_on_protected_files_allowed(self):
        for c in ("cat input/results.csv", "head -5 input/results.csv", "grep TC input/results.csv",
                  "sha256sum input/results.csv", "wc -l input/*.csv", "ls -la input",
                  "diff input/results.csv output/x.csv", "cp input/results.csv output/copy.csv",
                  "sort input/results.csv", "sed -n 1,3p input/results.csv", "git status", "git diff",
                  "ls output/", "echo done > /dev/null", "cat input/results.csv 2>&1 | head"):
            with self.subTest(command=c):
                self.assertAllowed(c)

    def test_powershell_read_cmdlets_allowed(self):
        for c in ("Get-Content input/results.csv", "Get-FileHash input\\results.csv -Algorithm SHA256",
                  "Import-Csv input/results.csv | Measure-Object", "gc input/results.csv | Select-String TC",
                  "Get-ChildItem -Name", "Test-Path input/results.csv"):
            with self.subTest(command=c):
                self.assertAllowed(c, tool="PowerShell")

    def test_allowed_metrics_script_allowed(self):
        self.assertAllowed('python "{}" input/results.csv'.format(METRICS))
        self.assertAllowed('python3 "{}" input/results.csv --format markdown'.format(METRICS))

    def test_script_not_in_allowlist_with_protected_argument_denied(self):
        self.assertDenied("python tools/convert.py input/results.csv", contains="not a known read-only command")

    def test_unrelated_commands_allowed(self):
        for c in ("mkdir -p output/reports", "rm -f output/old.md", "touch output/new.md",
                  "mv output/a.md output/b.md", "npm install", "git log --oneline -3"):
            with self.subTest(command=c):
                self.assertAllowed(c)


class TestGuardBashWrites(HookCase):

    def test_direct_writes_denied(self):
        for c in ("echo x > input/results.csv", "echo x >> input/results.csv", "rm input/results.csv",
                  "rm -rf input", "mv input/results.csv output/", "mv output/x.csv input/results.csv",
                  "cp output/x.csv input/results.csv", "sed -i s/a/b/ input/results.csv",
                  "tee input/results.csv", "truncate -s 0 input/results.csv", "touch input/new.csv",
                  "chmod 000 input/results.csv", "dd if=/dev/zero of=input/results.csv",
                  "sort -o input/results.csv output/x", "ln -sf output/x input/results.csv",
                  "rm requirements/req.md", "git checkout -- input/results.csv", "git restore .",
                  "git stash", "find input -delete", "awk '{print > \"x\"}' input/results.csv"):
            with self.subTest(command=c):
                self.assertDenied(c)

    def test_copy_into_protected_folder_denied(self):
        self.assertDenied("cp output/new.csv input/")
        self.assertDenied("mv output/new.csv requirements")
        self.assertDenied("cp -r output input")

    def test_copy_into_folder_that_only_contains_protected_files_deeper_allowed(self):
        # cp creates ./new.csv and a/new.csv; neither is protected, even though the folders
        # contain protected files further down.
        self.assertAllowed("cp output/new.csv .")
        self.assertAllowed("mv output/new.csv a/")

    def test_powershell_writes_denied(self):
        for c in ("Set-Content input/results.csv 'x'", "Remove-Item input\\results.csv",
                  "'x' | Out-File input/results.csv", "Add-Content -Path input/results.csv -Value x",
                  "Move-Item input/results.csv output/", "Copy-Item output/a.csv -Destination input/results.csv",
                  "Rename-Item input/results.csv old.csv", "echo x > input/results.csv",
                  "rm -Recurse input", "[System.IO.File]::WriteAllText('input/results.csv', 'x')",
                  "Get-ChildItem input | Remove-Item", "Clear-Content input/results.csv"):
            with self.subTest(command=c):
                self.assertDenied(c, tool="PowerShell")


class TestGuardBashParsing(HookCase):

    def test_chained_commands(self):
        for c in ("ls && rm input/results.csv", "true; rm input/results.csv", "false || rm input/results.csv",
                  "cat output/a | tee input/results.csv", "ls\nrm input/results.csv",
                  "(rm input/results.csv)", "ls & rm input/results.csv"):
            with self.subTest(command=c):
                self.assertDenied(c)

    def test_substitutions_and_nested_shells(self):
        for c in ("echo $(rm input/results.csv)", "echo `rm input/results.csv`",
                  'bash -c "rm input/results.csv"', "sh -c 'echo x > input/results.csv'",
                  "eval rm input/results.csv", "cat <(rm input/results.csv)",
                  'powershell -Command "Remove-Item input/results.csv"'):
            with self.subTest(command=c):
                self.assertDenied(c)

    def test_quoting(self):
        self.assertDenied('rm "input/results.csv"')
        self.assertDenied("rm 'in'put/results.csv")
        self.assertDenied("rm input/result\\s.csv")
        self.assertAllowed('echo "rm input/results.csv"')
        self.assertAllowed("echo 'echo x > input/results.csv'")
        self.assertAllowed('grep "a;rm input" output/x.md')

    def test_heredocs(self):
        self.assertDenied("cat <<EOF > input/results.csv\nx\nEOF")
        self.assertAllowed("cat <<'EOF'\nrm input/results.csv\nEOF")
        self.assertDenied("bash <<'EOF'\nrm input/results.csv\nEOF")

    def test_cd_tracking(self):
        self.assertDenied("cd input && rm results.csv")
        self.assertDenied("cd $DIR && rm results.csv")
        self.assertDenied("cd input; cd ..; rm input/results.csv")
        self.assertAllowed("cd output && rm old.md")
        self.assertDenied("(cd output) && rm results.csv", )

    def test_unresolved_write_targets_denied(self):
        for c in ('rm "$F"', "echo x > $OUT", "cp output/a $(cat dest.txt)", "rm output/{a,b}.md",
                  "touch ${HOME}/x", "mytool --out=$X", "$EDITOR input/results.csv", "rm $'\\x69nput'/results.csv"):
            with self.subTest(command=c):
                self.assertDenied(c)

    def test_unparsable_command_denied(self):
        self.assertDenied('echo "unterminated', contains="could not be parsed")

    def test_cwd_from_hook_input(self):
        self.assertDenied("rm results.csv", cwd=self.proj / "input")
        self.assertAllowed("rm results.csv", cwd=self.proj / "output")


class TestGuardBashTests(HookCase):

    def test_test_commands_denied(self):
        for c in ("pytest", "pytest -q tests/", "python -m pytest", "python3 -m unittest -v", "npm test",
                  "npx jest", "uv run pytest", "./gradlew test", "go test ./...", "cd x && pytest",
                  "bash -c 'npm test'", "C:/Python/python.exe -m pytest"):
            with self.subTest(command=c):
                self.assertDenied(c, contains="runs tests")

    def test_test_commands_in_powershell_denied(self):
        self.assertDenied("python -m pytest", tool="PowerShell", contains="runs tests")

    def test_exception_prefix_allowed(self):
        self.assertAllowed("python -m unittest discover -s tests")
        self.assertAllowed("python -m unittest discover -s tests -v")
        self.assertDenied("python -m unittest discover -s other")

    def test_mentions_are_not_runs(self):
        self.assertAllowed('echo "pytest is a tool"')
        self.assertAllowed("grep pytest docs/notes.md")

    def test_environment_prefix_is_not_permission(self):
        self.assertDenied("TEAM_QA_ALLOW_TESTS=1 pytest", contains="runs tests")

    def test_blocking_can_be_disabled(self):
        self.write_config(dict(DEFAULT_CONFIG, block_test_commands=False))
        self.assertAllowed("pytest -q")
        self.assertDenied("rm input/results.csv")

    def test_custom_test_list(self):
        self.write_config(dict(DEFAULT_CONFIG, test_commands=["make qa"]))
        self.assertDenied("make qa")
        self.assertAllowed("pytest")


class TestPythonStaticAnalysis(HookCase):
    """Inline Python must be verifiably read-only, whichever path it touches."""

    def heredoc(self, code):
        return "python - <<'EOF'\n" + textwrap.dedent(code).strip() + "\nEOF"

    def test_read_only_code_allowed(self):
        for code in (
            "print(open('input/results.csv').read())",
            "import csv, sys\nrows = list(csv.reader(open(sys.argv[1], newline='')))\nprint(len(rows))",
            "import hashlib\nwith open('input/results.csv', 'rb') as f:\n    print(hashlib.sha256(f.read()).hexdigest())",
            "import re, statistics as st\nfrom collections import Counter\nprint(Counter('aab'), st.mean([1, 2]))",
            "from pathlib import Path\nprint(Path('input/results.csv').read_text(encoding='utf-8'))",
            "import os\nfor d, _, fs in os.walk('input'):\n    print(d, fs, os.path.getsize(os.path.join(d, fs[0])) if fs else 0)",
            "import sys\nsys.stdout.write('x'.replace('x', 'y'))",
            "if __name__ == '__main__':\n    print(1)",
        ):
            with self.subTest(code=code):
                self.assertAllowed(self.heredoc(code))
        self.assertAllowed("python -c \"print(open('input/results.csv').read())\"")
        self.assertAllowed('python <<< "print(1)"')

    def test_write_modes_denied(self):
        for code in ("open('input/results.csv', 'w').write('x')", "open('o.txt', 'a')",
                     "open('input/results.csv', 'r+')", "open('x', mode='wb')", "open('x', 'rw')"):
            with self.subTest(code=code):
                self.assertDenied(self.heredoc(code), contains="not verifiably read-only")

    def test_aliased_imports_denied(self):
        for code in ("import os as o\no.remove('input/results.csv')",
                     "from os import remove as r\nr('input/results.csv')",
                     "import shutil as s\ns.rmtree('input')",
                     "from pathlib import Path as P\nP('input/results.csv').write_text('')",
                     "import subprocess as sp\nsp.run(['rm', 'x'])",
                     "import importlib\nimportlib.import_module('os').remove('x')",
                     "from io import open as o\no('input/results.csv', 'w')",
                     "import os.path as op, os\nos.unlink('x')",
                     "import os\nos.system('rm x')", "import os\nos.popen('x')"):
            with self.subTest(code=code):
                self.assertDenied(self.heredoc(code), contains="not verifiably read-only")

    def test_indirect_file_operations_denied(self):
        for code in ("f = open\nf('input/results.csv', 'w')",
                     "import os\nm = os\nm.remove('x')",
                     "g = getattr\ng(__builtins__, 'open')('x', 'w')",
                     "getattr(__builtins__, 'open')('x', 'w')",
                     "import os\ngetattr(os, 'rem' + 'ove')('x')",
                     "__import__('os').remove('x')", "exec(\"open('x','w')\")", "eval('1')",
                     "compile('x', 'f', 'exec')", "import sys\nsys.modules['os'].remove('x')",
                     "().__class__.__base__.__subclasses__()",
                     "from pathlib import Path\nPath('input/results.csv').unlink()",
                     "from pathlib import Path\nPath('a').rename('input/results.csv')",
                     "from pathlib import Path\nPath('a').replace('input/results.csv')",
                     "from pathlib import Path\np = Path('input/results.csv')\nw = p.write_text\nw('x')",
                     "from pathlib import Path\nPath('input/results.csv').open('w')",
                     "import io\nio.FileIO('input/results.csv', 'w')",
                     "import os\nos.open('x', 1)", "import codecs\ncodecs.open('x', 'w')",
                     "import json\njson.dump({}, open('input/results.csv', 'w'))",
                     "print('x', file=open('input/results.csv', 'w'))",
                     "open(*['input/results.csv', 'w'])", "open('x', **{'mode': 'w'})",
                     "open('x', opener=lambda p, f: 0)", "from os import *",
                     "os = 1\nimport os\nos = None"):
            with self.subTest(code=code):
                self.assertDenied(self.heredoc(code), contains="not verifiably read-only")

    def test_dynamically_constructed_paths_and_modes_denied(self):
        for code in ("open('in' + 'put/results.csv', 'w')",
                     "import sys\nopen(sys.argv[1], 'w')",
                     "p = 'input/' + 'results.csv'\nm = 'w'\nopen(p, m)",
                     "open('input/results.csv', 'r' + '+')",
                     "open('input/results.csv', ''.join(['w']))",
                     "open(chr(105) + 'nput/results.csv', mode='a')"):
            with self.subTest(code=code):
                self.assertDenied(self.heredoc(code), contains="not verifiably read-only")

    def test_ambiguous_python_sources_denied(self):
        self.assertDenied("cat script.py | python -", contains="standard input")
        self.assertDenied("python < script.py", contains="redirected file")
        self.assertDenied("python - <<EOF\nprint('$HOME')\nEOF", contains="unquoted heredoc")
        self.assertDenied('python -c "$CODE"')
        self.assertDenied("python -c 'import os; os.remove(\"x\")'")
        self.assertDenied("python - <<'EOF'\ndef (:\nEOF", contains="could not be parsed")

    def test_other_inline_interpreters_denied(self):
        for c in ("node -e \"require('fs').unlinkSync('x')\"", "perl -e 'unlink q(x)'",
                  "perl -pi -e s/a/b/ input/results.csv", "ruby -e 'File.delete(\"x\")'"):
            with self.subTest(command=c):
                self.assertDenied(c)

    def test_python_checked_from_powershell_too(self):
        self.assertDenied("python -c \"open('input/results.csv','w')\"", tool="PowerShell")
        self.assertAllowed("python -c \"print(1)\"", tool="PowerShell")


class TestGuardBashOnlyTestsConfigured(HookCase):
    config = {"version": 1, "protected_paths": [], "block_test_commands": True}

    def test_no_protection_means_only_test_blocking(self):
        self.assertAllowed("rm -rf input")
        self.assertAllowed('python -c "open(\'x\',\'w\')"')
        self.assertDenied("pytest")
        self.assertDenied("bash -c 'pytest'")


# =========================================================================== H3

class TestValidateReport(HookCase):

    def post(self, rel_path, source_file=None, tool="Write"):
        target = self.proj / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if source_file:
            shutil.copy(FIXTURES / source_file, target)
        code, out, err = self.run_hook("validate_report", {
            "session_id": "t", "hook_event_name": "PostToolUse", "tool_name": tool, "cwd": str(self.proj),
            "tool_input": {"file_path": str(target)}, "tool_response": {"filePath": str(target)}})
        self.assertEqual(code, 0, err)
        return out

    def assertSavedWording(self, reason):
        self.assertIn("was saved", reason)
        for word in ("prevent", "block", "reject", "not saved", "was not written", "stopped", "error"):
            self.assertNotIn(word, reason.lower())

    def test_valid_report_gives_no_feedback(self):
        self.assertIsNone(self.post("output/summary.md", "valid_report.md"))

    def test_problems_reported_for_correction(self):
        out = self.post("output/summary.md", "bad_report.md")
        reason = h3_feedback(self, out)
        self.assertTrue(reason.startswith("output/summary.md was saved. "))
        self.assertSavedWording(reason)
        self.assertIn("missing required element: Method", reason)
        self.assertIn("missing required element: Limitations", reason)
        self.assertIn("line(s) 9", reason)
        self.assertIn("'root cause is'", reason)

    def test_feedback_is_context_not_a_block_decision(self):
        out = self.post("output/summary.md", "bad_report.md")
        h3_feedback(self, out)
        self.assertNotIn("decision", out)
        self.assertNotIn("reason", out)
        self.assertNotIn("continue", out)

    def test_written_file_is_left_unchanged(self):
        target = self.proj / "output" / "summary.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIXTURES / "bad_report.md", target)
        before = target.read_bytes()
        h3_feedback(self, self.post("output/summary.md"))
        self.assertEqual(target.read_bytes(), before)

    def test_files_outside_output_paths_not_checked(self):
        self.assertIsNone(self.post("docs/summary.md", "bad_report.md"))
        self.assertIsNone(self.post("output/data.csv", "bad_report.md"))

    def test_traceability_reports_unknown_ids(self):
        cfg = json.loads(json.dumps(DEFAULT_CONFIG))
        cfg["report_checks"]["traceability"] = [
            {"reports": "output/*.md", "source": "input/results.csv", "id_pattern": "TC-[0-9]+"}]
        self.write_config(cfg)
        reason = h3_feedback(self, self.post("output/summary.md", "bad_report.md"))
        self.assertIn("IDs not found in input/results.csv: TC-999", reason)
        self.assertNotIn("TC-001,", reason)
        self.assertSavedWording(reason)

    def test_edit_tool_also_checked(self):
        self.assertSavedWording(h3_feedback(self, self.post("output/summary.md", "bad_report.md", tool="Edit")))

    def test_unreadable_report_says_saved_but_not_validated(self):
        code, out, _ = self.run_hook("validate_report", {
            "tool_name": "Write", "cwd": str(self.proj),
            "tool_input": {"file_path": str(self.proj / "output" / "missing.md")}})
        self.assertIn("was saved but could not be read", h3_feedback(self, out))


# =========================================================================== H4 / H5

class TestSnapshotAndIntegrity(HookCase):

    def snapshot(self, source="startup", session="s1"):
        code, out, err = self.run_hook("snapshot_inputs", {"session_id": session, "source": source,
                                                           "hook_event_name": "SessionStart"})
        self.assertEqual(code, 0, err)
        return out["hookSpecificOutput"]["additionalContext"]

    def stop(self, active=False, session="s1"):
        code, out, err = self.run_hook("verify_integrity", {"session_id": session, "hook_event_name": "Stop",
                                                            "stop_hook_active": active})
        self.assertEqual(code, 0, err)
        return out

    def state(self, session="s1"):
        return json.loads((self.data / "snapshots" / (session + ".json")).read_text(encoding="utf-8"))

    def test_startup_records_all_protected_files(self):
        ctx = self.snapshot()
        self.assertIn("2 protected input files", ctx)
        self.assertEqual(sorted(self.state()["files"]), ["input/results.csv", "requirements/req.md"])

    def test_resume_keeps_baseline(self):
        self.snapshot()
        before = self.state()
        (self.proj / "input" / "results.csv").write_text("changed\n", encoding="utf-8")
        ctx = self.snapshot("resume")
        self.assertIn("keeping the input baseline", ctx)
        self.assertEqual(self.state()["files"], before["files"])

    def test_change_sequence_reported_once_per_new_state(self):
        csv, req = self.proj / "input" / "results.csv", self.proj / "requirements" / "req.md"
        original = csv.read_bytes()
        self.snapshot()
        self.assertIsNone(self.stop())                                   # nothing changed
        csv.write_text("changed once\n", encoding="utf-8")
        out = self.stop()                                                # new change -> block once
        self.assertEqual(out["decision"], "block")
        self.assertIn("input/results.csv (changed)", out["reason"])
        self.assertIn("Do not restore", out["reason"])
        self.assertIsNone(self.stop())                                   # same change -> silent
        csv.write_text("changed twice\n", encoding="utf-8")
        out = self.stop()                                                # changed again -> new report
        self.assertIn("input/results.csv (changed)", out["reason"])
        req.unlink()
        out = self.stop()                                                # only the new change
        self.assertIn("requirements/req.md (removed)", out["reason"])
        self.assertNotIn("input/results.csv", out["reason"])
        (self.proj / "input" / "extra.csv").write_text("x", encoding="utf-8")
        out = self.stop()
        self.assertIn("input/extra.csv (added)", out["reason"])
        csv.write_bytes(original)
        out = self.stop()                                                # restored -> note only
        self.assertNotIn("decision", out)
        self.assertIn("match their baseline again: input/results.csv", out["systemMessage"])

    def test_stop_hook_active_never_blocks_or_changes_state(self):
        self.snapshot()
        (self.proj / "input" / "results.csv").write_text("changed\n", encoding="utf-8")
        before = self.state()
        self.assertIsNone(self.stop(active=True))
        self.assertEqual(self.state(), before)
        self.assertEqual(self.stop()["decision"], "block")  # still reported at the next normal stop

    def test_no_snapshot_message_only(self):
        out = self.stop(session="never-snapshotted")
        self.assertNotIn("decision", out)
        self.assertIn("no input baseline", out["systemMessage"])

    def test_config_change_noted_and_old_patterns_used(self):
        self.snapshot()
        self.write_config(dict(DEFAULT_CONFIG, protected_paths=["docs/**"]))
        out = self.stop()
        self.assertNotIn("decision", out)
        self.assertIn("configuration changed", out["systemMessage"])

    def test_session_id_is_sanitised(self):
        self.snapshot(session="../../evil/x")
        files = list((self.data / "snapshots").iterdir())
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].parent, self.data / "snapshots")
        self.assertNotIn("/", files[0].name)
        self.assertFalse((self.tmp / "evil").exists())


# =========================================================================== wiring

class TestWiring(unittest.TestCase):

    def test_hooks_json_structure(self):
        data = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))
        hooks = data["hooks"]
        self.assertEqual(set(hooks), {"PreToolUse", "PostToolUse", "SessionStart", "Stop"})
        expected = {
            ("PreToolUse", "Write|Edit|MultiEdit|NotebookEdit"): ("protect_inputs", "block"),
            ("PreToolUse", "Bash|PowerShell"): ("guard_bash", "block"),
            ("PostToolUse", "Write|Edit|MultiEdit"): ("validate_report", None),
            ("SessionStart", "startup|resume|clear|compact"): ("snapshot_inputs", None),
            ("Stop", None): ("verify_integrity", None),
        }
        seen = {}
        for event, groups in hooks.items():
            for g in groups:
                for h in g["hooks"]:
                    self.assertEqual(h["type"], "command")
                    self.assertIn('"${CLAUDE_PLUGIN_ROOT}/hooks/run_hook.sh"', h["command"])
                    name = h["command"].split()[-1]
                    self.assertTrue((SCRIPTS / (name + ".py")).is_file())
                    seen[(event, g.get("matcher"))] = (name, h.get("onFailure"))
        self.assertEqual(seen, expected)

    @unittest.skipUnless(BASH, "bash is required for run_hook.sh")
    def test_launcher_runs_hooks_and_rejects_unknown_names(self):
        launcher = str(HOOKS / "run_hook.sh")
        ok = subprocess.run([BASH, launcher, "verify_integrity"], input='{"stop_hook_active": true}',
                            capture_output=True, text=True, timeout=60)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        bad = subprocess.run([BASH, launcher, "../evil"], input="{}", capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("unknown hook name", bad.stderr)

    @unittest.skipUnless(BASH, "bash is required for run_hook.sh")
    def test_launcher_fails_closed_for_guards_without_python(self):
        env = {"PATH": "/nonexistent", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
        for name, code in (("guard_bash", 2), ("protect_inputs", 2), ("verify_integrity", 1)):
            with self.subTest(hook=name):
                proc = subprocess.run([BASH, str(HOOKS / "run_hook.sh"), name], input="{}",
                                      capture_output=True, text=True, env=env)
                self.assertEqual(proc.returncode, code, proc.stderr)
                self.assertIn("no working Python", proc.stderr)

    def test_default_config_has_test_commands_only_generic(self):
        data = json.loads((HOOKS / "default-config.json").read_text(encoding="utf-8"))
        self.assertIn("pytest", data["test_commands"])
        self.assertFalse(any("use-case" in c or "TC-" in c for c in data["test_commands"]))

    def test_plugin_hooks_have_no_project_specific_values(self):
        for path in list(SCRIPTS.glob("*.py")) + [HOOKS / "hooks.json", HOOKS / "default-config.json"]:
            text = path.read_text(encoding="utf-8")
            for word in ("use-case", "execution_report.csv", "requirements.md", "FR-0", "NFR-", "TC-0"):
                with self.subTest(file=path.name, word=word):
                    self.assertNotIn(word, text)

    def test_dev_config_is_valid_and_matches_decision(self):
        cfg = json.loads((ROOT / ".claude" / "team-qa-hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["protected_paths"], ["use-case-*/input/**", "use-case-*/requirements/**"])
        self.assertEqual(cfg["output_paths"], ["use-case-*/output/**"])
        self.assertTrue(cfg["block_test_commands"])
        self.assertEqual(cfg["test_command_exceptions"], ["python -m unittest discover -s tests"])


if __name__ == "__main__":
    unittest.main()
