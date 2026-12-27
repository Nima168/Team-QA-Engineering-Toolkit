"""Static checks for the plugin's subagent definitions (team-qa-plugin/agents/*.md).

These tests read the agent files only. They check the frontmatter rules from the
Claude Code subagent documentation, the plugin-specific restrictions, and this
project's own rules (read-only agents, no nested agents, skill references that
resolve to real skills). Whether a skill actually loads at runtime is checked
separately, with a live run; see the Execution Report.
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "team-qa-plugin"
AGENTS_DIR = PLUGIN / "agents"
SKILLS_DIR = PLUGIN / "skills"

# Agents that must never be able to change files or run commands.
READ_ONLY_AGENTS = {"requirements-analyst", "qa-report-reviewer"}
# Agents that may write output files and run read-only scripts, after approval.
WRITING_AGENTS = {"test-case-designer", "execution-analyst"}
EXPECTED_AGENTS = READ_ONLY_AGENTS | WRITING_AGENTS

WRITE_OR_RUN_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit", "Bash", "PowerShell"}
KNOWN_TOOLS = {"Read", "Grep", "Glob", "Write", "Edit", "MultiEdit", "NotebookEdit", "Bash"}
# Ignored for plugin agents (security restriction in the plugin docs).
IGNORED_IN_PLUGINS = {"permissionMode", "hooks", "mcpServers", "initialPrompt"}
SUPPORTED_FIELDS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode",
    "maxTurns", "autoCompactWindow", "skills", "mcpServers", "hooks", "memory",
    "background", "omitClaudeMd", "effort", "isolation", "color", "initialPrompt",
    "experimental",
}
COLORS = {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"}


def parse_frontmatter(path):
    """Parse the simple YAML subset used in agent files: 'key: value' and '  - item' lists."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, re.S)
    if not m:
        raise AssertionError("{}: no frontmatter block".format(path.name))
    fields, key = {}, None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and key is not None:
            if not isinstance(fields[key], list):
                fields[key] = []
            fields[key].append(item.group(1).strip())
            continue
        kv = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not kv:
            raise AssertionError("{}: unparseable frontmatter line: {!r}".format(path.name, line))
        key = kv.group(1)
        if key in fields:
            raise AssertionError("{}: duplicate field {}".format(path.name, key))
        fields[key] = kv.group(2).strip()
    return fields, m.group(2)


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [v.strip() for v in value.split(",") if v.strip()]


def skill_name(skill_dir):
    fields, _ = parse_frontmatter(skill_dir / "SKILL.md")
    return fields.get("name")


class AgentDefinitionTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.plugin_name = json.loads(
            (PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"]
        cls.agents = {}
        for path in sorted(AGENTS_DIR.glob("*.md")):
            fields, body = parse_frontmatter(path)
            cls.agents[path.stem] = (path, fields, body)
        cls.skills = {skill_name(d): d for d in SKILLS_DIR.iterdir() if (d / "SKILL.md").is_file()}

    def each(self):
        for stem, (path, fields, body) in self.agents.items():
            with self.subTest(agent=stem):
                yield stem, path, fields, body

    def test_expected_agents_exist(self):
        self.assertEqual(set(self.agents), EXPECTED_AGENTS)

    def test_required_fields_and_name_rules(self):
        for stem, _, f, _ in self.each():
            self.assertTrue(f.get("name"), "name is required")
            self.assertTrue(f.get("description"), "description is required")
            self.assertEqual(f["name"], stem, "name should match the file name")
            self.assertNotIn(":", f["name"], "':' is reserved for plugin-scoped names")
            self.assertFalse(f["name"].startswith("-"))
            self.assertLessEqual(len(f["name"]), 256)
            self.assertRegex(f["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$", "kebab-case")

    def test_description_is_usable_for_delegation(self):
        for _, _, f, _ in self.each():
            d = f["description"]
            self.assertNotRegex(d, r"[<>]", "no angle brackets in descriptions")
            self.assertIn("Use ", d, "description should say when to use the agent")
            self.assertLess(len(d), 600, "keep descriptions short; detail belongs in the body")

    def test_only_supported_fields_and_none_ignored_for_plugins(self):
        for _, _, f, _ in self.each():
            self.assertEqual(set(f) - SUPPORTED_FIELDS, set(), "unknown fields are silently ignored")
            self.assertEqual(set(f) & IGNORED_IN_PLUGINS, set(), "ignored for plugin agents")

    def test_model_inherit_and_valid_color(self):
        for _, _, f, _ in self.each():
            self.assertEqual(f.get("model"), "inherit")
            self.assertIn(f.get("color"), COLORS)

    def test_tools_are_an_explicit_known_allowlist(self):
        for _, _, f, _ in self.each():
            tools = as_list(f.get("tools"))
            self.assertTrue(tools, "an explicit allowlist is required; omitting it inherits every tool")
            self.assertEqual(set(tools) - KNOWN_TOOLS, set(), "unknown or unplanned tool")
            self.assertNotIn("Agent", tools, "agents must not start other agents")
            self.assertNotIn("Skill", tools, "skills are preloaded through the skills field")
            self.assertEqual(len(tools), len(set(tools)), "duplicate tool entries")

    def test_read_only_agents_cannot_write_or_run(self):
        for stem in READ_ONLY_AGENTS:
            with self.subTest(agent=stem):
                tools = set(as_list(self.agents[stem][1].get("tools")))
                self.assertEqual(tools & WRITE_OR_RUN_TOOLS, set())
                self.assertEqual(tools, {"Read", "Grep", "Glob"})

    def test_writing_agents_have_exactly_the_approved_tools(self):
        for stem in WRITING_AGENTS:
            with self.subTest(agent=stem):
                tools = set(as_list(self.agents[stem][1].get("tools")))
                self.assertEqual(tools, {"Read", "Grep", "Glob", "Write", "Edit", "Bash"})

    def test_bash_only_for_writing_agents(self):
        for stem, _, f, _ in self.each():
            if "Bash" in as_list(f.get("tools")):
                self.assertIn(stem, WRITING_AGENTS)

    def test_skill_references_resolve_to_plugin_skills(self):
        for _, _, f, _ in self.each():
            refs = as_list(f.get("skills"))
            self.assertIn("{}:qa-evidence-standards".format(self.plugin_name), refs,
                          "every agent preloads the shared standards")
            for ref in refs:
                prefix, _, bare = ref.partition(":")
                self.assertEqual(prefix, self.plugin_name, "use the namespaced form tested live")
                self.assertIn(bare, self.skills, "skill '{}' does not exist".format(ref))

    def test_agent_specific_skills(self):
        p = self.plugin_name
        expected = {
            "requirements-analyst": {p + ":qa-evidence-standards", p + ":requirements-test-design"},
            "qa-report-reviewer": {p + ":qa-evidence-standards", p + ":requirements-test-design",
                                   p + ":execution-report-analysis"},
            "test-case-designer": {p + ":qa-evidence-standards", p + ":requirements-test-design"},
            "execution-analyst": {p + ":qa-evidence-standards", p + ":execution-report-analysis"},
        }
        for stem, skills in expected.items():
            with self.subTest(agent=stem):
                self.assertEqual(set(as_list(self.agents[stem][1].get("skills"))), skills)

    def test_body_states_read_only_boundary_and_final_message(self):
        for stem in READ_ONLY_AGENTS:
            with self.subTest(agent=stem):
                body = self.agents[stem][2]
                self.assertIn("read-only", body)
                self.assertIn("## Final message", body)
                self.assertRegex(body, r"no files were (created or )?changed")

    def test_writing_agents_state_gate_and_bash_limits(self):
        for stem in WRITING_AGENTS:
            with self.subTest(agent=stem):
                body = self.agents[stem][2]
                self.assertIn("**approved plan**", body, "writing is gated on an approved plan")
                self.assertRegex(body, r"(?i)write nothing")
                self.assertIn("explicitly says so", body, "no overwrite without approval")
                self.assertRegex(body, r"\*\*Never\*\* write to, move or delete the \w+ \w+")
                self.assertIn("Never run tests", body)
                self.assertIn("standard input", body, "helper code is not saved as files")
                self.assertIn("## Final message", body)

    def test_execution_analyst_uses_plugin_root_script_path(self):
        body = self.agents["execution-analyst"][2]
        rel = "skills/execution-report-analysis/scripts/compute_metrics.py"
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/" + rel, body)
        self.assertTrue((PLUGIN / rel).is_file())


class FrontmatterParserTests(unittest.TestCase):
    """The parser must reject what it cannot read, so the checks above cannot pass silently."""

    def write(self, text):
        import tempfile
        d = Path(tempfile.mkdtemp())
        p = d / "x.md"
        p.write_text(text, encoding="utf-8")
        return p

    def test_parses_list_and_scalar(self):
        f, body = parse_frontmatter(self.write("---\nname: a\nskills:\n  - p:x\n  - p:y\n---\nBody\n"))
        self.assertEqual(f, {"name": "a", "skills": ["p:x", "p:y"]})
        self.assertEqual(body, "Body\n")

    def test_comma_separated_tools(self):
        self.assertEqual(as_list("Read, Grep,Glob"), ["Read", "Grep", "Glob"])

    def test_missing_frontmatter_rejected(self):
        with self.assertRaises(AssertionError):
            parse_frontmatter(self.write("name: a\n"))

    def test_duplicate_field_rejected(self):
        with self.assertRaises(AssertionError):
            parse_frontmatter(self.write("---\nname: a\nname: b\n---\n"))


if __name__ == "__main__":
    unittest.main()
