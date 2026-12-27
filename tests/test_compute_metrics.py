"""
Tests for team-qa-plugin/skills/execution-report-analysis/scripts/compute_metrics.py

Run from the repository root:
    python -m unittest discover -s tests -v

The script is tested as a black box (run as a subprocess), exactly as the skill
uses it. Every run also checks that the input file was not modified.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "team-qa-plugin" / "skills" / "execution-report-analysis" / "scripts" / "compute_metrics.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
UC2_CSV = ROOT / "use-case-2-execution-analysis" / "input" / "execution_report.csv"
UC2_SHA256 = "a1b11082fc4db80c07cdda200d034a99273e20eee1d37686181d23a0738669e2"


def _state(path):
    p = Path(path)
    if not p.is_file():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns


def run(path, *args):
    """Run the script and assert the input file is unchanged."""
    before = _state(path)
    proc = subprocess.run([sys.executable, "-I", str(SCRIPT), str(path)] + list(args),
                          capture_output=True, text=True)
    after = _state(path)
    assert before == after, "input file was modified: {}".format(path)
    return proc


def run_json(testcase, path, *args, expect=0):
    proc = run(path, *args)
    testcase.assertEqual(proc.returncode, expect, proc.stderr)
    return json.loads(proc.stdout)


def issue_types(out, severity=None):
    return {c["type"]: c["count"] for c in out["validation"]["counts_by_type"]
            if severity is None or c["severity"] == severity}


def issues_of(out, type_):
    return [i for i in out["validation"]["issues"] if i["type"] == type_]


def category_counts(out):
    return {c["category"]: c["count"] for c in out["metrics"]["by_category"]}


class TempFileMixin:
    def make_file(self, data, suffix=".csv"):
        fd, name = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        self.addCleanup(os.remove, name)
        return name


# --------------------------------------------------------------------------- reference data

@unittest.skipUnless(UC2_CSV.is_file(), "Use Case 2 reference CSV not present")
class TestUseCase2Reference(unittest.TestCase):
    """Known-answer test: the script must reproduce the verified Use Case 2 analysis."""

    @classmethod
    def setUpClass(cls):
        proc = run(UC2_CSV)
        assert proc.returncode == 0, proc.stderr
        cls.out = json.loads(proc.stdout)

    def test_input_hash_matches_original(self):
        self.assertEqual(self.out["input"]["sha256"], UC2_SHA256)

    def test_auto_mapping_finds_all_roles(self):
        found = {r: m["column"] for r, m in self.out["mapping"].items()}
        self.assertEqual(found["id"], "test_case_id")
        self.assertEqual(found["status"], "status")
        self.assertTrue(all(found.values()))

    def test_counts_and_percentages(self):
        cats = {c["category"]: (c["count"], c["percent_of_total"]) for c in self.out["metrics"]["by_category"]}
        self.assertEqual(cats, {"pass": (10, 50.0), "fail": (8, 40.0), "skip": (2, 10.0)})
        self.assertEqual(self.out["metrics"]["total_records"], 20)
        self.assertEqual(self.out["metrics"]["executed_only"]["pass_percent_of_executed"], 55.6)

    def test_blank_line_before_header_reported(self):
        self.assertIn("blank_lines_before_header", issue_types(self.out))
        self.assertEqual(self.out["header"]["line"], 2)

    def test_not_run_environment_flagged_as_status_like(self):
        env = {g["value"]: g for g in self.out["breakdowns"]["environment"]}
        self.assertEqual(env["Not Run"]["flag"], "status_like")
        self.assertEqual(dict(env["QA"]["counts"]), {"pass": 8, "fail": 7})

    def test_empty_error_on_skipped_rows_not_flagged(self):
        types = issue_types(self.out)
        self.assertNotIn("fail_without_error", types)
        self.assertNotIn("error_on_non_failed", types)

    def test_exact_failure_groups(self):
        groups = {g["message"]: g["ids"] for g in self.out["failures"]["groups"]}
        self.assertEqual(len(groups), 5)
        self.assertEqual(self.out["failures"]["repeated_groups"], 3)
        self.assertEqual(groups["Name field validation message missing"], ["TC-002", "TC-010"])

    def test_untested_requirement_detected(self):
        self.assertEqual(self.out["breakdowns"]["requirements_without_executed_records"], ["NFR-002"])

    def test_durations_exclude_skipped_placeholders(self):
        d = self.out["durations"]
        self.assertEqual(d["n"], 18)
        self.assertEqual(d["mean"], 1.311)
        self.assertEqual({o["id"] for o in d["outliers"]}, {"TC-008", "TC-016"})
        self.assertEqual(issue_types(self.out)["placeholder_duration"], 2)

    def test_trend_facts_only(self):
        t = self.out["trend_facts"]
        self.assertEqual(t["distinct_dates"], 2)
        self.assertEqual(t["executed_ids_on_multiple_dates"], 0)
        self.assertEqual(t["executed_ids_on_3_or_more_dates"], 0)
        self.assertEqual(t["max_executed_dates_for_any_id"], 1)
        self.assertEqual([d["records"] for d in t["records_per_date"]], [10, 10])  # all records, incl. skipped
        # Only factual keys; no trend decision, direction or verdict field.
        self.assertEqual(set(t), {"note", "repetition_basis", "distinct_dates", "unparsed_dates",
                                  "records_per_date", "executed_ids_on_multiple_dates",
                                  "executed_ids_on_3_or_more_dates", "max_executed_dates_for_any_id",
                                  "executed_ids_on_multiple_dates_detail"})

        def all_keys(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    yield k
                    yield from all_keys(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from all_keys(v)

        trend_keys = {k for k in all_keys(self.out) if "trend" in k.lower()}
        self.assertEqual(trend_keys, {"trend_facts"})


# --------------------------------------------------------------------------- generic schemas

class TestAlternativeSchema(unittest.TestCase):
    """Different delimiter, column names, statuses and ID format."""

    PATH = FIXTURES / "alt_schema_semicolon.csv"

    @classmethod
    def setUpClass(cls):
        proc = run(cls.PATH)
        assert proc.returncode == 0, proc.stderr
        cls.out = json.loads(proc.stdout)

    def test_delimiter_and_mapping_detected(self):
        self.assertEqual(self.out["header"]["delimiter"], ";")
        found = {r: m["column"] for r, m in self.out["mapping"].items()}
        self.assertEqual(found, {"id": "Test ID", "status": "Result", "requirement": "Req", "name": None,
                                 "duration": "Time (s)", "error": "Message", "environment": "Env",
                                 "date": "Run Date"})

    def test_ids_preserved_exactly(self):
        groups = {g["message"]: g["ids"] for g in self.out["failures"]["groups"]}
        self.assertEqual(groups["Timeout waiting for token"], ["AUTH.LOGIN.002", "AUTH.LOGIN.004"])

    def test_unknown_status_stays_unmapped(self):
        self.assertEqual(category_counts(self.out), {"pass": 3, "fail": 3, "unmapped": 1})
        self.assertEqual(self.out["metrics"]["unmapped_status_values"][0]["value"], "Blocked")

    def test_status_map_option(self):
        out = run_json(self, self.PATH, "--status-map", "Blocked=blocked")
        self.assertEqual(category_counts(out), {"pass": 3, "fail": 3, "blocked": 1})
        self.assertEqual(out["metrics"]["executed_only"]["executed"], 6)

    def test_rows_counted_and_duplicates_flagged(self):
        m = self.out["metrics"]
        self.assertEqual(m["total_records"], 7)
        self.assertEqual(m["distinct_nonempty_id_values"], 6)
        self.assertNotIn("unique_ids", m)
        self.assertEqual(m["duplicate_ids"], 1)
        dup = self.out["duplicates"][0]
        self.assertEqual(dup["id"], "AUTH.LOGIN.002")
        self.assertEqual(dup["statuses"], ["Failed", "Passed"])
        self.assertTrue(dup["conflicting_statuses"])

    def test_placeholders_are_column_aware(self):
        types = issue_types(self.out)
        # N/A and '-' in the error column of passed rows are normal, not flagged
        self.assertNotIn("fail_without_error", types)
        self.assertEqual([i["severity"] for i in issues_of(self.out, "error_on_non_failed")], ["info"])
        # '-' in the environment column is flagged
        env_flags = issues_of(self.out, "placeholder_value")
        self.assertEqual([(i["id"], i["column"]) for i in env_flags], [("AUTH.LOGIN.003", "Env")])
        # missing duration on a non-executed record is not flagged
        self.assertNotIn("missing_duration", types)

    def test_near_identical_messages_listed_not_merged(self):
        self.assertEqual(len(self.out["failures"]["groups"]), 2)
        self.assertEqual(self.out["failures"]["near_identical_messages"],
                         [["Timeout waiting for token", "timeout waiting for token."]])

    def test_trend_facts(self):
        t = self.out["trend_facts"]
        self.assertEqual(t["distinct_dates"], 3)
        # AUTH.LOGIN.002: Failed 01-04, Passed 01-05 -> executed on 2 dates
        self.assertEqual(t["executed_ids_on_multiple_dates"], 1)
        self.assertEqual(t["executed_ids_on_3_or_more_dates"], 0)
        self.assertEqual(t["executed_ids_on_multiple_dates_detail"][0]["id"], "AUTH.LOGIN.002")


class TestTrendFactsExecutedOnly(unittest.TestCase):
    """Repetition across dates counts executed records only (pass + fail)."""

    PATH = FIXTURES / "trend_executed_only.csv"

    def test_skipped_and_unmapped_excluded(self):
        t = run_json(self, self.PATH)["trend_facts"]
        # REG-A executed on 3 dates; REG-D on 2. REG-B (all skipped) and REG-C
        # (one pass, two unmapped 'Blocked') would reach 3 dates only if
        # non-executed records were wrongly counted.
        self.assertEqual(t["executed_ids_on_multiple_dates"], 2)
        self.assertEqual(t["executed_ids_on_3_or_more_dates"], 1)
        self.assertEqual(t["max_executed_dates_for_any_id"], 3)
        detail = {d["id"]: d["dates"] for d in t["executed_ids_on_multiple_dates_detail"]}
        self.assertEqual(set(detail), {"REG-A", "REG-D"})
        self.assertEqual(detail["REG-D"], ["2027-02-01", "2027-02-03"])

    def test_records_per_date_still_counts_all_records(self):
        t = run_json(self, self.PATH)["trend_facts"]
        per_date = {d["date"]: d for d in t["records_per_date"]}
        self.assertEqual({k: v["records"] for k, v in per_date.items()},
                         {"2027-02-01": 4, "2027-02-02": 3, "2027-02-03": 4})
        self.assertEqual(dict(per_date["2027-02-02"]["counts"]), {"fail": 1, "skip": 1, "unmapped": 1})

    def test_status_mapping_changes_executed_basis(self):
        t = run_json(self, self.PATH, "--status-map", "Blocked=fail")["trend_facts"]
        self.assertEqual(t["executed_ids_on_3_or_more_dates"], 2)  # REG-A and REG-C

    def test_custom_non_executed_category_excluded(self):
        t = run_json(self, self.PATH, "--status-map", "Blocked=blocked")["trend_facts"]
        self.assertEqual(t["executed_ids_on_3_or_more_dates"], 1)


class TestDistinctIdValues(TempFileMixin, unittest.TestCase):
    def test_counts_distinct_nonempty_values_including_placeholders(self):
        path = self.make_file(b"test_id,status\nA,PASS\nN/A,FAIL\nN/A,PASS\n,PASS\nB,PASS\n")
        out = run_json(self, path)
        m = out["metrics"]
        self.assertEqual(m["total_records"], 5)
        self.assertEqual(m["distinct_nonempty_id_values"], 3)  # A, N/A, B
        self.assertEqual(m["records_with_empty_id"], 1)
        types = issue_types(out)
        self.assertEqual(types["placeholder_id"], 2)  # still flagged separately
        self.assertEqual(types["missing_id"], 1)
        self.assertEqual(types["duplicate_id"], 1)    # N/A appears twice


class TestValidationFindings(unittest.TestCase):
    def test_bad_values(self):
        out = run_json(self, FIXTURES / "bad_values.csv")
        types = issue_types(out)
        for expected in ("invalid_duration", "negative_duration", "invalid_date", "missing_id",
                         "missing_status", "empty_row", "fail_without_error", "missing_date",
                         "placeholder_duration"):
            self.assertIn(expected, types)
        self.assertEqual(out["metrics"]["total_records"], 6)  # the all-empty row is excluded
        self.assertEqual(types["fail_without_error"], 2)       # empty and 'n/a' on failed rows
        self.assertEqual(category_counts(out)["unmapped"], 1)  # empty status

    def test_ragged_rows(self):
        out = run_json(self, FIXTURES / "ragged_rows.csv")
        self.assertEqual(issue_types(out, "error")["field_count_mismatch"], 2)
        self.assertEqual(out["metrics"]["total_records"], 3)

    def test_max_examples_limits_list_not_counts(self):
        out = run_json(self, FIXTURES / "bad_values.csv", "--max-examples", "0")
        self.assertEqual(out["validation"]["issues"], [])
        self.assertTrue(out["validation"]["counts_by_type"])


class TestEncodingsAndDelimiters(TempFileMixin, unittest.TestCase):
    def test_bom_and_crlf(self):
        path = self.make_file("﻿id,status\r\nA-1,PASS\r\n".encode("utf-8"))
        out = run_json(self, path)
        self.assertTrue(out["input"]["bom"])
        self.assertEqual(out["mapping"]["id"]["column"], "id")
        self.assertEqual(out["input"]["line_endings"]["crlf"], 2)

    def test_non_utf8_fallback(self):
        path = self.make_file(b"id,status,error\nA,FAIL,caf\xe9 error\n")
        out = run_json(self, path)
        self.assertIn("fallback", out["input"]["encoding"])
        self.assertIn("encoding_fallback", issue_types(out))

    def test_tab_delimiter(self):
        path = self.make_file(b"test_id\tresult\nA\tPASS\nB\tFAIL\n")
        out = run_json(self, path)
        self.assertEqual(out["header"]["delimiter"], "tab")
        self.assertEqual(category_counts(out), {"pass": 1, "fail": 1})

    def test_markdown_format(self):
        path = self.make_file(b"id,status\nA,PASS\n")
        proc = run(path, "--format", "markdown")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("# Execution Report Metrics", proc.stdout)


# --------------------------------------------------------------------------- header-only and errors

class TestHeaderOnlyAndEmpty(TempFileMixin, unittest.TestCase):
    def test_header_only_exit_3_with_null_metrics(self):
        out = run_json(self, FIXTURES / "header_only.csv", expect=3)
        self.assertEqual(out["result"], "no_data_rows")
        self.assertIsNone(out["metrics"])
        self.assertEqual(out["mapping"]["id"]["column"], "case_id")
        self.assertIn("no_data_rows", issue_types(out, "error"))

    def test_empty_file_exit_2(self):
        proc = run(self.make_file(b""))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no header", proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_blank_lines_only_exit_2(self):
        proc = run(self.make_file(b"\r\n\r\n  \r\n"))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("no header", proc.stderr)


class TestUsageErrors(unittest.TestCase):
    def assert_usage_error(self, proc, *fragments):
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        for fragment in fragments:
            self.assertIn(fragment, proc.stderr)

    def test_missing_required_column(self):
        self.assert_usage_error(run(FIXTURES / "missing_status_column.csv"), "status", "--map")

    def test_ambiguous_mapping_rejected(self):
        self.assert_usage_error(run(FIXTURES / "ambiguous_columns.csv"), "ambiguous", "--map id=")

    def test_explicit_map_resolves_ambiguity(self):
        out = run_json(self, FIXTURES / "ambiguous_columns.csv", "--map", "id=test_id")
        self.assertEqual(out["mapping"]["id"]["method"], "explicit")
        self.assertEqual(out["mapping"]["id"]["column"], "test_id")

    def test_same_column_mapped_to_two_roles_rejected(self):
        proc = run(FIXTURES / "alt_schema_semicolon.csv", "--map", "id=Test ID", "--map", "status=Test ID")
        self.assert_usage_error(proc, "already assigned to role 'id'", "only one role")

    def test_same_column_case_insensitive_match_rejected(self):
        proc = run(FIXTURES / "alt_schema_semicolon.csv", "--map", "id=Test ID", "--map", "status=test id")
        self.assert_usage_error(proc, "already assigned")

    def test_same_role_mapped_twice_rejected(self):
        proc = run(FIXTURES / "alt_schema_semicolon.csv", "--map", "environment=Env", "--map", "environment=Req")
        self.assert_usage_error(proc, "mapped more than once")

    def test_explicit_map_takes_column_from_auto_detection(self):
        # Mapping Env to requirement is allowed; Env is then not auto-assigned to environment.
        out = run_json(self, FIXTURES / "alt_schema_semicolon.csv", "--map", "requirement=Env")
        self.assertEqual(out["mapping"]["requirement"]["column"], "Env")
        self.assertIsNone(out["mapping"]["environment"]["column"])

    def test_map_unknown_column(self):
        self.assert_usage_error(run(FIXTURES / "alt_schema_semicolon.csv", "--map", "id=Nope"), "not found")

    def test_map_unknown_role(self):
        self.assert_usage_error(run(FIXTURES / "alt_schema_semicolon.csv", "--map", "colour=Env"), "unknown role")

    def test_file_not_found(self):
        self.assert_usage_error(run(FIXTURES / "does_not_exist.csv"), "file not found")

    def test_negative_max_examples(self):
        proc = run(FIXTURES / "alt_schema_semicolon.csv", "--max-examples", "-1")
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
