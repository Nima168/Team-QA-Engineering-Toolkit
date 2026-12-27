"""Static checks for the repository's Claude Code marketplace definition.

The marketplace lives at <repo>/.claude-plugin/marketplace.json and lists the single
plugin in ./team-qa-plugin. Installation itself is checked live (see the report).
"""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN_MANIFEST = ROOT / "team-qa-plugin" / ".claude-plugin" / "plugin.json"
RESERVED = {"claude-plugins-official", "claude-code-plugins", "anthropic-marketplace", "agent-skills",
            "inline", "builtin", "skills-dir", "synced", "claude-plugin-test"}
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class MarketplaceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mp = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
        cls.plugin = json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8"))

    def test_location(self):
        self.assertTrue(MARKETPLACE.is_file())
        self.assertFalse((ROOT / "marketplace.json").exists(), "the old root-level file was replaced")
        self.assertEqual(sorted(p.name for p in MARKETPLACE.parent.iterdir()), ["marketplace.json"],
                         "the root .claude-plugin folder holds only the marketplace, no plugin.json")

    def test_required_fields_and_name(self):
        self.assertEqual(self.mp["name"], "team-qa-toolkit")
        self.assertRegex(self.mp["name"], NAME)
        self.assertNotIn("..", self.mp["name"])
        self.assertNotIn(self.mp["name"], RESERVED)
        self.assertFalse(self.mp["name"].startswith(("claude", "anthropic")))
        self.assertTrue(self.mp["owner"]["name"].strip())
        self.assertIsInstance(self.mp["plugins"], list)

    def test_no_personal_contact_details(self):
        text = MARKETPLACE.read_text(encoding="utf-8")
        self.assertNotIn("email", self.mp["owner"])
        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+")

    def test_single_plugin_entry_matches_manifest(self):
        self.assertEqual(len(self.mp["plugins"]), 1)
        entry = self.mp["plugins"][0]
        self.assertEqual(entry["name"], self.plugin["name"])
        self.assertRegex(entry["name"], NAME)
        self.assertNotIn(entry["name"], RESERVED)

    def test_source_is_a_relative_path_to_the_plugin(self):
        source = self.mp["plugins"][0]["source"]
        self.assertTrue(source.startswith("./"))
        self.assertNotIn("..", source)
        self.assertNotIn("\\", source)
        self.assertEqual((ROOT / source).resolve(), PLUGIN_MANIFEST.parent.parent.resolve())

    def test_version_and_display_fields_live_only_in_plugin_json(self):
        entry = self.mp["plugins"][0]
        for field in ("version", "description", "license", "keywords", "author"):
            self.assertNotIn(field, entry, "{} comes from plugin.json".format(field))
        self.assertNotIn("version", self.mp)
        self.assertIn("version", self.plugin)

    def test_no_component_overrides_in_the_entry(self):
        entry = self.mp["plugins"][0]
        for field in ("commands", "agents", "skills", "hooks", "mcpServers", "strict"):
            self.assertNotIn(field, entry, "components are discovered from the plugin folder")


if __name__ == "__main__":
    unittest.main()
