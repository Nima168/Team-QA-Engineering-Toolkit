"""Content checks for the execution-report-analysis skill and its output templates.

Locks in the four evidence-strength levels and the separate
"Not applicable — data-quality action" classification, so a later edit cannot
silently turn the classification into a fifth level or change a definition.
"""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent / "team-qa-plugin" / "skills" / "execution-report-analysis"
SKILL = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
TEMPLATES = (SKILL_DIR / "output-templates.md").read_text(encoding="utf-8")

DQ_LABEL = "Not applicable — data-quality action"
LEVELS = {
    "Strong": "A repeated exact failure group, or at least two executions of a requirement with every execution failing",
    "Moderate": "A single specific failure, or an environment difference supported by a small sample",
    "Limited": "Generic messages, judgement-based groupings, or duration outliers",
    "No execution evidence": "Untested requirements, skipped or unmapped records",
}


def section(text, start, end):
    m = re.search(re.escape(start) + r"(.*?)" + re.escape(end), text, re.S)
    if not m:
        raise AssertionError("section {!r} not found".format(start))
    return m.group(1)


def table_rows(text, header_first_cell):
    """Rows (as cell lists) of every Markdown table whose header starts with header_first_cell."""
    rows, in_table = [], False
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else None
        if cells is None:
            in_table = False
            continue
        if cells[0] == header_first_cell:
            in_table = True
            continue
        if in_table and not set(cells[0]) <= set("-: "):
            rows.append(cells)
    return rows


class EvidenceStrengthLevels(unittest.TestCase):

    def test_skill_has_exactly_the_four_levels_unchanged(self):
        s10 = section(SKILL, "## 10. Recommendations", "## 11.")
        rows = table_rows(s10, "Evidence strength")
        self.assertEqual({r[0].strip("*"): r[1] for r in rows}, LEVELS)

    def test_template_has_exactly_the_four_levels_unchanged(self):
        rec = section(TEMPLATES, "## 3. `recommendations.md`", "## 4. `data_quality_report.md`")
        rows = table_rows(rec, "Evidence strength")
        self.assertEqual({r[0]: r[1] for r in rows}, LEVELS)


class DataQualityClassification(unittest.TestCase):

    def test_label_is_defined_in_skill_section_10(self):
        s10 = section(SKILL, "## 10. Recommendations", "## 11.")
        self.assertIn("### Data-quality actions", s10)
        self.assertIn("**{}**".format(DQ_LABEL), s10)
        for topic in ("missing or incomplete input data", "CSV structure or formatting",
                      "missing execution details", "report schema or data-quality improvements"):
            self.assertIn(topic, s10)

    def test_skill_states_it_is_not_a_fifth_level_and_not_for_execution_evidence(self):
        s10 = section(SKILL, "## 10. Recommendations", "## 11.")
        self.assertIn("**not a fifth evidence-strength level**", s10)
        self.assertIn("Never use it for a recommendation based on test execution evidence", s10)

    def test_label_is_never_a_row_in_an_evidence_strength_table(self):
        for name, text in (("SKILL.md", SKILL), ("output-templates.md", TEMPLATES)):
            with self.subTest(file=name):
                labels = [r[0] for r in table_rows(text, "Evidence strength")]
                self.assertTrue(labels, "evidence-strength table not found")
                self.assertFalse(any("data-quality" in l or "Not applicable" in l for l in labels))

    def test_template_offers_label_for_recommendation_items_and_summary_table(self):
        rec = section(TEMPLATES, "## 3. `recommendations.md`", "## 4. `data_quality_report.md`")
        bullet = [l for l in rec.splitlines() if l.startswith("- **Evidence strength:**")]
        self.assertEqual(len(bullet), 1)
        self.assertIn("Strong / Moderate / Limited / No execution evidence", bullet[0])
        self.assertIn(DQ_LABEL, bullet[0])
        summary = section(rec, "## 5. Summary Table", "```")
        self.assertIn("| ID | Priority | Area | Evidence strength | Test IDs |", summary)
        self.assertIn(DQ_LABEL, summary)

    def test_label_spelled_identically_everywhere(self):
        # Catch variants such as a hyphen instead of the em dash, or different capitalisation.
        for name, text in (("SKILL.md", SKILL), ("output-templates.md", TEMPLATES)):
            with self.subTest(file=name):
                variants = set(re.findall(r"Not applicable\s*\S\s*data-quality action", text, re.I))
                self.assertEqual(variants, {DQ_LABEL})


if __name__ == "__main__":
    unittest.main()
