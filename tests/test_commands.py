"""Static checks for the plugin's three slash commands (skills invoked as /team-qa:<name>).

Each command coordinates a workflow in the main conversation and delegates the work to
the team-qa subagents. These tests check the frontmatter, the arguments, the approval
gate, the agent references and the read-only rules. Live behaviour is checked separately.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "team-qa-plugin"
SKILLS = PLUGIN / "skills"
AGENTS = PLUGIN / "agents"

COMMANDS = {
    "generate-tests": {"args": ["requirements_file", "output_dir"], "writer": "test-case-designer",
                       "agents": {"requirements-analyst", "test-case-designer", "qa-report-reviewer"}},
    "analyze-execution": {"args": ["results_file", "output_dir"], "writer": "execution-analyst",
                          "agents": {"execution-analyst", "qa-report-reviewer"}},
    "review-reports": {"args": ["output_dir", "source_file"], "writer": None,
                       "agents": {"qa-report-reviewer", "test-case-designer", "execution-analyst"}},
}
WORKFLOW_SKILLS = {"qa-evidence-standards", "requirements-test-design", "execution-report-analysis"}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, re.S)
    assert m, "{}: no frontmatter".format(path)
    fields = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        assert k.strip() and k == k.strip(), "{}: unexpected frontmatter line {!r}".format(path, line)
        assert k not in fields, "{}: duplicate field {}".format(path, k)
        fields[k] = v.strip()
    return fields, m.group(2)


def inline_list(value):
    m = re.match(r"^\[(.*)\]$", value)
    assert m, "expected an inline YAML list, got {!r}".format(value)
    return [x.strip() for x in m.group(1).split(",") if x.strip()]


class CommandDefinitionTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.cmds = {name: frontmatter(SKILLS / name / "SKILL.md") for name in COMMANDS}
        cls.agent_names = {p.stem for p in AGENTS.glob("*.md")}

    def each(self):
        for name, (fields, body) in self.cmds.items():
            with self.subTest(command=name):
                yield name, fields, body

    def test_skill_folders_are_exactly_workflows_plus_commands(self):
        found = {p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()}
        self.assertEqual(found, WORKFLOW_SKILLS | set(COMMANDS))

    def test_frontmatter_fields(self):
        for name, f, _ in self.each():
            self.assertEqual(set(f), {"name", "description", "argument-hint", "arguments",
                                      "disable-model-invocation"})
            self.assertEqual(f["name"], name)
            self.assertEqual(f["disable-model-invocation"], "true", "only the user may start a workflow")
            self.assertNotRegex(f["description"], r"[<>]")
            self.assertNotRegex(f["argument-hint"], r"[<>]")

    def test_no_permission_grants_or_forked_context(self):
        for _, f, body in self.each():
            for field in ("allowed-tools", "context", "agent", "user-invocable"):
                self.assertNotIn(field, f)

    def test_arguments_match_hint_and_body(self):
        for name, f, body in self.each():
            args = inline_list(f["arguments"])
            self.assertEqual(args, COMMANDS[name]["args"])
            hint = re.findall(r"\[([^\]]+)\]", f["argument-hint"].strip('"'))
            self.assertEqual([h.replace("-", "_") for h in hint], args)
            for a in args:
                self.assertIn("`$" + a + "`", body, "argument placeholder must appear in the body")
            self.assertIn("/team-qa:{} {}".format(name, f["argument-hint"].strip('"')), body,
                          "usage line must match the argument hint")

    def test_required_first_argument_is_checked(self):
        for name, f, body in self.each():
            step1 = body.split("## Step 1")[1].split("## Step 2")[0]
            self.assertIn("is empty, stop", step1)
            self.assertIn("exists", step1)

    def test_missing_output_folder_is_asked_not_chosen(self):
        for name in ("generate-tests", "analyze-execution"):
            body = self.cmds[name][1]
            self.assertIn("output folder above is empty, stop and ask", body)
            self.assertIn("**do not choose it yourself**", body)

    def test_agent_references_exist_and_are_expected(self):
        for name, _, body in self.each():
            refs = set(re.findall(r"`team-qa:([a-z0-9-]+)`", body))
            self.assertEqual(refs, COMMANDS[name]["agents"])
            self.assertTrue(refs <= self.agent_names, refs - self.agent_names)
            self.assertNotIn("team-qa:qa-evidence-standards", body)

    def test_writing_commands_stop_for_approval_before_writing(self):
        for name in ("generate-tests", "analyze-execution"):
            with self.subTest(command=name):
                body = self.cmds[name][1]
                stop = body.index("## Step 3: STOP and wait for approval")
                write = body.index("## Step 4:")
                self.assertLess(stop, write)
                self.assertIn("**end your turn and wait**", body[stop:write])
                self.assertIn("Continue only after explicit approval", body[write:])
                self.assertIn("**Approval must be explicit.**", body)
                for label in ("**APPROVED PLAN:**", "**USER DECISIONS:**", "**OVERWRITE:**"):
                    self.assertIn(label, body[write:])
                self.assertIn("quoted word for word", body)

    def test_only_the_writing_agent_writes(self):
        for name, _, body in self.each():
            self.assertIn("Do not write, edit, move or delete", body)
            self.assertIn("Never run tests", body)
            writer = COMMANDS[name]["writer"]
            if writer:
                self.assertIn("Only `team-qa:{}` writes output files".format(writer), body)

    def test_review_command_is_read_only_and_fixes_need_approval(self):
        body = self.cmds["review-reports"][1]
        self.assertIn("**This review changes no files.**", body)
        self.assertIn("## Step 4: Fixes (only after explicit approval)", body)
        self.assertLess(body.index("## Step 3: Present the findings"), body.index("## Step 4: Fixes"))

    def test_fixes_need_explicit_approval_everywhere(self):
        for _, _, body in self.each():
            self.assertRegex(body, r"only (if|after) the user explicitly approves|only after explicit approval")

    def test_no_project_specific_values(self):
        for _, f, body in self.each():
            text = " ".join(f.values()) + body
            for word in ("use-case", "execution_report.csv", "requirements.md", "FR-0", "NFR-", "TC-0"):
                self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
