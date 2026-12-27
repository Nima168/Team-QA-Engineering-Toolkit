#!/usr/bin/env python3
"""
compute_metrics.py - read-only validation and metrics for test execution reports.

Part of the team-qa plugin (execution-report-analysis skill).

Reads ONE delimited text file (comma, semicolon, tab or pipe) with a header row
and prints facts to stdout as JSON (default) or Markdown.

Guarantees
  * The input file is opened read-only, in binary mode. Nothing is ever written.
  * IDs and values are reported exactly as recorded (only surrounding
    whitespace is trimmed, and that is reported).
  * The script reports facts only. It does not group failures by meaning,
    explain causes, or decide whether a trend exists.

Exit codes
  0  analysed successfully (validation findings are inside the output)
  1  unexpected internal error
  2  usage or input error: file missing or unreadable, no header row, required
     column missing, ambiguous column mapping, invalid argument
  3  valid header but no data rows (header-only file). Structure and mapping are
     still reported; all metrics are null.

Python 3.8+ standard library only.
"""

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import sys
from collections import Counter, OrderedDict
from datetime import datetime

SCHEMA_VERSION = 1
EXIT_OK, EXIT_INTERNAL, EXIT_USAGE, EXIT_NO_DATA = 0, 1, 2, 3

ROLES = ("id", "status", "requirement", "name", "duration", "error", "environment", "date")
REQUIRED_ROLES = ("id", "status")

# Normalised header names (lower-case, letters and digits only, bracketed parts
# removed) that suggest each role. Lists are disjoint. A role matching more than
# one column is treated as ambiguous and must be mapped explicitly.
SYNONYMS = {
    "id": ("testcaseid", "testid", "caseid", "tcid", "id"),
    "status": ("status", "result", "outcome", "verdict", "teststatus", "testresult", "executionstatus"),
    "requirement": ("requirementid", "requirement", "requirements", "reqid", "req", "storyid", "story"),
    "name": ("testname", "testcasename", "name", "title", "testtitle"),
    "duration": ("durationseconds", "duration", "time", "elapsed", "elapsedtime", "executiontime", "runtime"),
    "error": ("errormessage", "error", "message", "failuremessage", "failurereason", "errordetails"),
    "environment": ("environment", "env", "testenvironment", "executionenvironment"),
    "date": ("executiondate", "date", "rundate", "testdate", "executedon", "executedat"),
}

# Only unambiguous synonyms are mapped by default. Everything else stays
# "unmapped" until the user maps it with --status-map.
DEFAULT_STATUS_MAP = {
    "pass": "pass", "passed": "pass",
    "fail": "fail", "failed": "fail",
    "skip": "skip", "skipped": "skip",
}
EXECUTED_CATEGORIES = ("pass", "fail")
CATEGORY_ORDER = ("pass", "fail", "skip")

PLACEHOLDERS = {"n/a", "na", "-", "--", "---", "none", "null", "nil", "unknown", "tbd", "?", ".", "not applicable"}
EXTRA_STATUS_WORDS = {"not run", "notrun", "not executed", "blocked", "pending", "in progress", "error"}

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
NO_MESSAGE_KEY = "(no error message recorded)"


class UsageError(Exception):
    """Problem with the arguments or the input that the user must fix."""


# --------------------------------------------------------------------------- helpers

def normalise_header(name):
    s = name.strip().lower()
    s = re.sub(r"[\(\[\{].*?[\)\]\}]", "", s)
    return re.sub(r"[^a-z0-9]", "", s)


def norm_token(value):
    return re.sub(r"\s+", " ", value.strip().casefold())


def is_placeholder(value):
    return norm_token(value) in PLACEHOLDERS


def pct(n, d):
    return None if not d else round(100.0 * n / d, 1)


def ordered_categories(counter):
    cats = [c for c in CATEGORY_ORDER if c in counter]
    cats += sorted(c for c in counter if c not in CATEGORY_ORDER and c != "unmapped")
    if "unmapped" in counter:
        cats.append("unmapped")
    return cats


def counts_dict(counter):
    return OrderedDict((c, counter[c]) for c in ordered_categories(counter))


class Issues:
    def __init__(self):
        self.items = []

    def add(self, type_, severity, message, **ctx):
        item = OrderedDict([("type", type_), ("severity", severity), ("message", message)])
        for key in ("line", "row", "id", "column", "value"):
            if ctx.get(key) is not None:
                item[key] = ctx[key]
        self.items.append(item)

    def summary(self, max_examples):
        counts = Counter(i["type"] for i in self.items)
        severity = {i["type"]: i["severity"] for i in self.items}
        shown, per_type, omitted = [], Counter(), Counter()
        for item in self.items:
            if per_type[item["type"]] < max_examples:
                shown.append(item)
                per_type[item["type"]] += 1
            else:
                omitted[item["type"]] += 1
        ordered = sorted(counts, key=lambda t: (SEVERITY_ORDER[severity[t]], t))
        return OrderedDict([
            ("counts_by_type", [OrderedDict([("type", t), ("severity", severity[t]), ("count", counts[t])]) for t in ordered]),
            ("issues", shown),
            ("omitted_by_type", dict(omitted)),
        ])


# --------------------------------------------------------------------------- reading

def read_input(path, issues):
    try:
        with open(path, "rb") as handle:  # read-only, binary
            data = handle.read()
    except FileNotFoundError:
        raise UsageError("file not found: {}".format(path))
    except IsADirectoryError:
        raise UsageError("path is a directory, not a file: {}".format(path))
    except OSError as exc:
        raise UsageError("cannot read file: {} ({})".format(path, exc.strerror or exc))

    bom = data.startswith(b"\xef\xbb\xbf")
    try:
        text = data.decode("utf-8-sig")
        encoding = "utf-8-sig" if bom else "utf-8"
    except UnicodeDecodeError:
        try:
            text = data.decode("cp1252")
            encoding = "cp1252 (fallback)"
        except UnicodeDecodeError:
            text = data.decode("latin-1")
            encoding = "latin-1 (fallback)"
        issues.add("encoding_fallback", "warning",
                   "file is not valid UTF-8; decoded as {}. Check special characters.".format(encoding))

    crlf = text.count("\r\n")
    endings = OrderedDict([("crlf", crlf), ("lf", text.count("\n") - crlf), ("cr", text.count("\r") - crlf)])
    if sum(1 for v in endings.values() if v) > 1:
        issues.add("mixed_line_endings", "warning", "file mixes line-ending styles: {}".format(dict(endings)))

    physical = re.split(r"\r\n|\r|\n", text)
    if physical and physical[-1] == "":
        physical.pop()
    blank_lines = [i + 1 for i, line in enumerate(physical) if not line.strip()]

    info = OrderedDict([
        ("path", path),
        ("sha256", hashlib.sha256(data).hexdigest()),
        ("size_bytes", len(data)),
        ("encoding", encoding),
        ("bom", bom),
        ("line_endings", endings),
        ("physical_lines", len(physical)),
        ("blank_lines", blank_lines),
    ])
    return text, physical, info


def choose_delimiter(header_line, choice):
    if choice != "auto":
        delim = "\t" if choice in ("tab", "\\t") else choice
        if len(delim) != 1:
            raise UsageError("--delimiter must be one character, 'tab' or 'auto'")
        return delim, "explicit"
    candidates = (",", ";", "\t", "|")
    counts = {d: header_line.count(d) for d in candidates}
    best = max(candidates, key=lambda d: counts[d])  # ties keep the earlier candidate
    if counts[best] == 0:
        return ",", "auto (no delimiter found in header; single column assumed)"
    return best, "auto (most frequent in header)"


def parse_rows(text, delim, issues):
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delim)
    header, header_line, data_rows = None, None, []
    try:
        while True:
            start = reader.line_num + 1
            try:
                row = next(reader)
            except StopIteration:
                break
            if not row or all(cell.strip() == "" for cell in row):
                if header is not None and row:
                    issues.add("empty_row", "warning",
                               "row has only empty fields; excluded from all counts", line=start)
                continue
            if header is None:
                header, header_line = row, start
            else:
                data_rows.append((start, row))
    except csv.Error as exc:
        raise UsageError("could not parse file as delimited text: {}".format(exc))
    return header, header_line, data_rows


# --------------------------------------------------------------------------- mapping

def build_mapping(header, explicit_maps, delim, issues):
    cleaned = [h.strip() for h in header]
    for i, (raw, clean) in enumerate(zip(header, cleaned)):
        if clean == "":
            issues.add("empty_column_name", "warning", "header column {} has no name".format(i + 1))
        elif raw != clean:
            issues.add("whitespace_around_value", "info", "header name has surrounding whitespace",
                       column=clean, value=raw)
    name_counts = Counter(c for c in cleaned if c)
    for name, count in name_counts.items():
        if count > 1:
            issues.add("duplicate_column_name", "warning",
                       "column name appears {} times in the header".format(count), column=name)

    mapping = OrderedDict((role, None) for role in ROLES)
    method = {}
    used = set()
    assigned_by = {}  # column index -> role, for explicit mappings

    for entry in explicit_maps:
        if "=" not in entry:
            raise UsageError("--map expects ROLE=COLUMN, got '{}'".format(entry))
        role, column = entry.split("=", 1)
        role, column = role.strip().lower(), column.strip()
        if role not in ROLES:
            raise UsageError("--map: unknown role '{}'. Roles: {}".format(role, ", ".join(ROLES)))
        if role in method:
            raise UsageError("--map: role '{}' is mapped more than once; give each role one --map".format(role))
        if column == "":
            method[role] = "disabled"
            continue
        matches = [i for i, c in enumerate(cleaned) if c == column]
        if not matches:
            matches = [i for i, c in enumerate(cleaned) if c.casefold() == column.casefold()]
        if not matches:
            raise UsageError("--map {}: column '{}' not found. Columns: {}".format(role, column, cleaned))
        if len(matches) > 1:
            raise UsageError("--map {}: column name '{}' is not unique in the header".format(role, column))
        if matches[0] in assigned_by:
            raise UsageError(
                "--map {}: column '{}' is already assigned to role '{}'. "
                "Each column can be mapped to only one role".format(role, cleaned[matches[0]], assigned_by[matches[0]]))
        mapping[role] = matches[0]
        method[role] = "explicit"
        used.add(matches[0])
        assigned_by[matches[0]] = role

    for role in ROLES:
        if role in method:
            continue
        candidates = [i for i, c in enumerate(cleaned)
                      if i not in used and c and normalise_header(c) in SYNONYMS[role]]
        if len(candidates) > 1:
            raise UsageError(
                "ambiguous column mapping for role '{}': columns {} all match. "
                "Choose one with --map {}=COLUMN".format(role, [cleaned[i] for i in candidates], role))
        if candidates:
            mapping[role] = candidates[0]
            method[role] = "auto"
            used.add(candidates[0])
        else:
            method[role] = "not found"

    for role in REQUIRED_ROLES:
        if mapping[role] is None:
            raise UsageError(
                "required column for role '{}' not found. Columns: {}. Delimiter used: {!r}. "
                "Use --map {}=COLUMN (or --delimiter if the columns look merged)".format(
                    role, cleaned, delim, role))

    described = OrderedDict()
    for role in ROLES:
        idx = mapping[role]
        described[role] = OrderedDict([
            ("column", cleaned[idx] if idx is not None else None),
            ("position", idx + 1 if idx is not None else None),
            ("method", method[role]),
        ])
    unmapped_columns = [c for i, c in enumerate(cleaned) if i not in used]
    return mapping, described, unmapped_columns, cleaned


def build_status_map(entries):
    status_map = dict(DEFAULT_STATUS_MAP)
    for entry in entries:
        if "=" not in entry:
            raise UsageError("--status-map expects VALUE=CATEGORY, got '{}'".format(entry))
        value, category = entry.rsplit("=", 1)
        value, category = norm_token(value), category.strip().lower()
        if not value:
            raise UsageError("--status-map: empty status value in '{}'".format(entry))
        if not re.match(r"^[a-z][a-z0-9_-]*$", category):
            raise UsageError("--status-map: category '{}' must be a simple lower-case word".format(category))
        if category == "unmapped":
            raise UsageError("--status-map: 'unmapped' is reserved")
        status_map[value] = category
    return status_map


# --------------------------------------------------------------------------- analysis

def analyse(args):
    issues = Issues()
    status_map = build_status_map(args.status_map)
    text, physical, file_info = read_input(args.file, issues)

    first_content = next((i for i, line in enumerate(physical) if line.strip()), None)
    if first_content is None:
        raise UsageError("no header row: the file is empty or contains only blank lines")
    if first_content > 0:
        issues.add("blank_lines_before_header", "warning",
                   "{} blank line(s) before the header; some CSV readers will misread the header".format(first_content),
                   line=1)

    delim, delim_method = choose_delimiter(physical[first_content], args.delimiter)
    header, header_line, data_rows = parse_rows(text, delim, issues)
    if header is None:
        raise UsageError("no header row found")
    for line_no in file_info["blank_lines"]:
        if line_no > header_line:
            issues.add("blank_line_in_data", "info", "blank line inside the data; ignored", line=line_no)

    mapping, described, unmapped_columns, columns = build_mapping(header, args.map, delim, issues)
    ncols = len(header)

    output = OrderedDict([
        ("schema_version", SCHEMA_VERSION),
        ("tool", "team-qa compute_metrics"),
        ("result", "ok"),
        ("input", file_info),
        ("header", OrderedDict([
            ("line", header_line),
            ("columns", columns),
            ("delimiter", "tab" if delim == "\t" else delim),
            ("delimiter_method", delim_method),
        ])),
        ("mapping", described),
        ("unmapped_columns", unmapped_columns),
        ("status_map", OrderedDict(sorted(status_map.items()))),
    ])

    if not data_rows:
        issues.add("no_data_rows", "error", "header found but the file has no data rows; nothing to analyse")
        output["result"] = "no_data_rows"
        output["validation"] = issues.summary(args.max_examples)
        for key in ("metrics", "duplicates", "breakdowns", "failures", "durations", "trend_facts"):
            output[key] = None
        return output, EXIT_NO_DATA

    def col(role):
        return described[role]["column"]

    observed_status_words = set()
    for _, row in data_rows:
        idx = mapping["status"]
        if idx < len(row) and row[idx].strip():
            observed_status_words.add(norm_token(row[idx]))
    status_words = set(status_map) | EXTRA_STATUS_WORDS | observed_status_words

    records = []
    for n, (line_no, row) in enumerate(data_rows, start=1):
        if len(row) != ncols:
            issues.add("field_count_mismatch", "error",
                       "row has {} fields; header has {}. Values may be misaligned.".format(len(row), ncols),
                       line=line_no, row=n)

        def get(role):
            idx = mapping[role]
            if idx is None:
                return None
            return row[idx] if idx < len(row) else ""

        raw = {role: get(role) for role in ROLES}
        tid = (raw["id"] or "").strip()
        ctx = {"line": line_no, "row": n, "id": tid or None}
        flags = {}

        # id
        if not tid:
            issues.add("missing_id", "error", "test ID is empty", column=col("id"), **ctx)
        elif is_placeholder(tid):
            issues.add("placeholder_id", "error", "test ID is a placeholder value", column=col("id"), value=tid, **ctx)
        elif raw["id"] != tid:
            issues.add("whitespace_around_value", "info", "test ID has surrounding whitespace; trimmed for analysis",
                       column=col("id"), value=raw["id"], **ctx)

        # status
        status = (raw["status"] or "").strip()
        if not status:
            category = "unmapped"
            issues.add("missing_status", "error", "status is empty; counted as unmapped", column=col("status"), **ctx)
        else:
            category = status_map.get(norm_token(status))
            if category is None:
                category = "unmapped"
                issues.add("unmapped_status", "warning",
                           "status '{}' is not mapped to a category; counted as unmapped. "
                           "Map it with --status-map".format(status), column=col("status"), value=status, **ctx)
        executed = category in EXECUTED_CATEGORIES

        # requirement and environment: traceability / grouping columns
        for role in ("requirement", "environment"):
            if mapping[role] is None:
                continue
            value = raw[role].strip()
            if not value:
                flags[role] = "empty"
                msg = ("requirement ID is empty; traceability is lost for this record"
                       if role == "requirement" else "environment is empty; treated as unknown")
                issues.add("missing_" + role, "warning", msg, column=col(role), **ctx)
            elif is_placeholder(value):
                flags[role] = "placeholder"
                issues.add("placeholder_value", "warning",
                           "{} is a placeholder value; treated as unknown".format(role),
                           column=col(role), value=value, **ctx)
            elif norm_token(value) in status_words:
                flags[role] = "status_like"
                issues.add("status_value_in_column", "warning",
                           "{} column contains a status-like value; treated as unknown".format(role),
                           column=col(role), value=value, **ctx)
            elif role == "requirement" and re.search(r"[,;|]", value):
                issues.add("possible_multiple_values", "info",
                           "requirement cell may contain several IDs; it is not split",
                           column=col(role), value=value, **ctx)

        # error message: meaning depends on the status
        message = ""
        if mapping["error"] is not None:
            value = raw["error"].strip()
            has_message = bool(value) and not is_placeholder(value)
            message = value if has_message else ""
            if category == "fail" and not has_message:
                detail = " (placeholder '{}')".format(value) if value else ""
                issues.add("fail_without_error", "warning",
                           "failed record has no error message{}".format(detail),
                           column=col("error"), **ctx)
            elif category != "fail" and has_message:
                severity = "warning" if category == "pass" else "info"
                issues.add("error_on_non_failed", severity,
                           "record with status '{}' has an error message".format(status or "(empty)"),
                           column=col("error"), value=value, **ctx)

        # duration: only executed records contribute to statistics
        duration = None
        if mapping["duration"] is not None:
            value = raw["duration"].strip()
            if not value or is_placeholder(value):
                if executed:
                    issues.add("missing_duration", "warning", "executed record has no duration",
                               column=col("duration"), **ctx)
            else:
                try:
                    number = float(value)
                    valid = math.isfinite(number)
                except ValueError:
                    valid = False
                if not valid:
                    issues.add("invalid_duration", "error", "duration '{}' is not a number".format(value),
                               column=col("duration"), value=value, **ctx)
                elif number < 0:
                    issues.add("negative_duration", "error", "duration is negative",
                               column=col("duration"), value=value, **ctx)
                elif not executed:
                    if number == 0:
                        issues.add("placeholder_duration", "info",
                                   "duration is 0 on a record that was not executed; treated as missing",
                                   column=col("duration"), value=value, **ctx)
                    else:
                        issues.add("duration_on_non_executed", "info",
                                   "record that was not executed has a duration; excluded from statistics",
                                   column=col("duration"), value=value, **ctx)
                else:
                    duration = number
                    if number == 0:
                        issues.add("zero_duration", "info", "executed record has duration 0; included as recorded",
                                   column=col("duration"), value=value, **ctx)

        # date
        date_value, date_parsed = "", None
        if mapping["date"] is not None:
            value = raw["date"].strip()
            if not value:
                flags["date"] = "empty"
                issues.add("missing_date", "warning", "date is empty", column=col("date"), **ctx)
            elif is_placeholder(value):
                flags["date"] = "placeholder"
                issues.add("placeholder_value", "warning", "date is a placeholder value",
                           column=col("date"), value=value, **ctx)
            else:
                date_value = value
                try:
                    date_parsed = datetime.strptime(value, args.date_format)
                except ValueError:
                    flags["date"] = "unparsed"
                    issues.add("invalid_date", "warning",
                               "date '{}' does not match format {}; not interpreted".format(value, args.date_format),
                               column=col("date"), value=value, **ctx)

        # name: free text, only emptiness is checked
        if mapping["name"] is not None and not raw["name"].strip():
            issues.add("missing_name", "info", "test name is empty", column=col("name"), **ctx)

        records.append({
            "line": line_no, "row": n, "id": tid, "status": status, "category": category,
            "requirement": (raw["requirement"] or "").strip() if mapping["requirement"] is not None else None,
            "environment": (raw["environment"] or "").strip() if mapping["environment"] is not None else None,
            "date": date_value if mapping["date"] is not None else None,
            "date_parsed": date_parsed, "error": message, "duration": duration, "flags": flags,
        })

    label = lambda r: r["id"] or "(row {})".format(r["row"])

    # ---- duplicates (rows are still counted individually)
    by_id = OrderedDict()
    for r in records:
        if r["id"]:
            by_id.setdefault(r["id"], []).append(r)
    duplicates = []
    for tid, rows in by_id.items():
        if len(rows) < 2:
            continue
        categories = sorted({r["category"] for r in rows})
        conflicting = len(categories) > 1
        entry = OrderedDict([
            ("id", tid),
            ("records", len(rows)),
            ("lines", [r["line"] for r in rows]),
            ("statuses", [r["status"] for r in rows]),
            ("dates", [r["date"] for r in rows] if mapping["date"] is not None else None),
            ("environments", [r["environment"] for r in rows] if mapping["environment"] is not None else None),
            ("conflicting_statuses", conflicting),
        ])
        duplicates.append(entry)
        issues.add("duplicate_id", "warning",
                   "test ID appears in {} records (lines {}); each record is counted separately{}".format(
                       len(rows), entry["lines"], "; recorded statuses differ" if conflicting else ""),
                   id=tid)

    # ---- metrics
    total = len(records)
    cats = Counter(r["category"] for r in records)
    executed_n = sum(cats[c] for c in EXECUTED_CATEGORIES)
    unmapped_values = OrderedDict()
    for r in records:
        if r["category"] == "unmapped":
            unmapped_values.setdefault(r["status"] or "(empty)", []).append(label(r))
    metrics = OrderedDict([
        ("counting_basis", "row: one record per data row; duplicate IDs are counted separately and flagged"),
        ("total_records", total),
        ("distinct_nonempty_id_values", len(by_id)),  # includes placeholder IDs; flagged separately
        ("records_with_empty_id", sum(1 for r in records if not r["id"])),
        ("duplicate_ids", len(duplicates)),
        ("records_with_duplicate_ids", sum(d["records"] for d in duplicates)),
        ("by_category", [OrderedDict([("category", c), ("count", cats[c]), ("percent_of_total", pct(cats[c], total))])
                         for c in ordered_categories(cats)]),
        ("executed_only", OrderedDict([
            ("note", "supplementary view; executed = pass + fail only"),
            ("executed", executed_n),
            ("not_executed", total - executed_n),
            ("pass_percent_of_executed", pct(cats["pass"], executed_n)),
            ("fail_percent_of_executed", pct(cats["fail"], executed_n)),
        ])),
        ("unmapped_status_values", [OrderedDict([("value", v), ("count", len(ids)), ("ids", ids)])
                                    for v, ids in unmapped_values.items()]),
    ])

    # ---- breakdowns
    def breakdown(role):
        groups = OrderedDict()
        for r in records:
            key = r[role] if r[role] else "(empty)"
            g = groups.setdefault(key, {"flag": r["flags"].get(role), "records": 0, "counts": Counter(),
                                        "ids": OrderedDict(), "parsed": r.get("date_parsed")})
            g["records"] += 1
            g["counts"][r["category"]] += 1
            g["ids"].setdefault(r["category"], []).append(label(r))
        keys = list(groups)
        if role == "date":
            keys.sort(key=lambda k: (groups[k]["parsed"] is None, groups[k]["parsed"] or datetime.min, k))
        else:
            keys.sort()
        result = []
        for k in keys:
            g = groups[k]
            result.append(OrderedDict([
                ("value", k), ("flag", g["flag"]), ("records", g["records"]),
                ("counts", counts_dict(g["counts"])),
                ("ids", OrderedDict((c, g["ids"][c]) for c in ordered_categories(g["counts"]))),
            ]))
        return result

    breakdowns = OrderedDict()
    for role in ("environment", "date", "requirement"):
        breakdowns[role] = breakdown(role) if mapping[role] is not None else None
    if breakdowns["requirement"] is not None:
        breakdowns["requirements_without_executed_records"] = [
            g["value"] for g in breakdowns["requirement"]
            if sum(g["counts"].get(c, 0) for c in EXECUTED_CATEGORIES) == 0]

    # ---- failures: exact message groups only
    failures = None
    if mapping["error"] is not None:
        groups = OrderedDict()
        for r in records:
            if r["category"] != "fail":
                continue
            key = r["error"] or NO_MESSAGE_KEY
            groups.setdefault(key, []).append(r)

        def uniq(rows, field):
            if mapping[field] is None:
                return None
            return sorted({r[field] for r in rows if r[field]})

        group_list = []
        for msg, rows in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            group_list.append(OrderedDict([
                ("message", msg), ("no_message", msg == NO_MESSAGE_KEY), ("count", len(rows)),
                ("ids", [label(r) for r in rows]),
                ("requirements", uniq(rows, "requirement")),
                ("environments", uniq(rows, "environment")),
                ("dates", uniq(rows, "date")),
            ]))
        loose = OrderedDict()
        for msg in groups:
            if msg != NO_MESSAGE_KEY:
                loose.setdefault(re.sub(r"[\W_]+", " ", msg.casefold()).strip(), []).append(msg)
        near = [sorted(v) for v in loose.values() if len(v) > 1]
        failures = OrderedDict([
            ("grouping", "exact match of the recorded message (surrounding whitespace trimmed)"),
            ("failed_records", sum(len(v) for v in groups.values())),
            ("groups", group_list),
            ("repeated_groups", sum(1 for g in group_list if g["count"] > 1 and not g["no_message"])),
            ("near_identical_messages", near),
            ("near_identical_note", "listed for review only; never merged"),
        ])

    # ---- durations
    durations = None
    if mapping["duration"] is not None:
        values = [(label(r), r["duration"]) for r in records if r["duration"] is not None]
        nums = [v for _, v in values]
        durations = OrderedDict([
            ("column", col("duration")),
            ("note", "values as recorded; unit and what is measured are not interpreted. "
                     "Only executed records (pass/fail) with a valid number are included."),
            ("n", len(nums)),
        ])
        if nums:
            durations.update(OrderedDict([
                ("min", min(nums)), ("max", max(nums)),
                ("mean", round(statistics.mean(nums), 3)), ("median", round(statistics.median(nums), 3)),
            ]))
        if len(nums) >= 4:
            q1, _, q3 = statistics.quantiles(nums, n=4)
            iqr = q3 - q1
            low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            durations.update(OrderedDict([
                ("q1", round(q1, 3)), ("q3", round(q3, 3)), ("iqr", round(iqr, 3)),
                ("lower_fence", round(low, 3)), ("upper_fence", round(high, 3)),
                ("outliers", [OrderedDict([("id", i), ("duration", v)]) for i, v in values if v < low or v > high]),
                ("outlier_method", "1.5 x IQR across all executed records; a screening aid, not a verdict"),
            ]))
        else:
            durations["outliers"] = None
            durations["outlier_method"] = "not computed: fewer than 4 values"
        if mapping["requirement"] is not None and nums:
            per = OrderedDict()
            for r in records:
                if r["duration"] is not None:
                    per.setdefault(r["requirement"] or "(empty)", []).append(r["duration"])
            durations["by_requirement"] = [
                OrderedDict([("requirement", k), ("n", len(v)), ("min", min(v)), ("max", max(v)),
                             ("mean", round(statistics.mean(v), 3))]) for k, v in sorted(per.items())]

    # ---- trend facts (no verdict)
    trend_facts = None
    if mapping["date"] is not None:
        # Repetition across dates uses EXECUTED records only (pass + fail).
        # Skipped, unmapped and other categories are excluded, because a test
        # that did not run gives no result to compare over time.
        executed_dates = OrderedDict()
        for r in records:
            if r["category"] in EXECUTED_CATEGORIES and r["id"] and r["date"]:
                executed_dates.setdefault(r["id"], set()).add(r["date"])
        repeated = [(i, sorted(d)) for i, d in executed_dates.items() if len(d) > 1]
        dates = [g for g in breakdowns["date"] if g["value"] != "(empty)"]
        trend_facts = OrderedDict([
            ("note", "facts only; whether a trend can be claimed is a QA judgement made in the skill"),
            ("repetition_basis", "executed records only (pass + fail); skipped, unmapped and other categories excluded"),
            ("distinct_dates", len(dates)),
            ("unparsed_dates", sum(1 for g in dates if g["flag"] == "unparsed")),
            ("records_per_date", [OrderedDict([("date", g["value"]), ("records", g["records"]),
                                               ("counts", g["counts"])]) for g in dates]),
            ("executed_ids_on_multiple_dates", len(repeated)),
            ("executed_ids_on_3_or_more_dates", sum(1 for d in executed_dates.values() if len(d) >= 3)),
            ("max_executed_dates_for_any_id", max((len(d) for d in executed_dates.values()), default=0)),
            ("executed_ids_on_multiple_dates_detail", [OrderedDict([("id", i), ("dates", d)])
                                                       for i, d in repeated[:args.max_examples]]),
        ])

    output["validation"] = issues.summary(args.max_examples)
    output["metrics"] = metrics
    output["duplicates"] = duplicates
    output["breakdowns"] = breakdowns
    output["failures"] = failures
    output["durations"] = durations
    output["trend_facts"] = trend_facts
    return output, EXIT_OK


# --------------------------------------------------------------------------- markdown

def to_markdown(out):
    L = []
    add = L.append
    add("# Execution Report Metrics")
    add("")
    add("- **File:** `{}`".format(out["input"]["path"]))
    add("- **SHA-256:** `{}`".format(out["input"]["sha256"]))
    add("- **Encoding / delimiter:** {} / `{}`".format(out["input"]["encoding"], out["header"]["delimiter"]))
    add("- **Result:** {}".format(out["result"]))
    add("")
    add("## Column mapping")
    add("")
    add("| Role | Column | Method |")
    add("|---|---|---|")
    for role, m in out["mapping"].items():
        add("| {} | {} | {} |".format(role, m["column"] or "—", m["method"]))
    add("")
    m = out["metrics"]
    if m:
        add("## Metrics ({} records, counted by row)".format(m["total_records"]))
        add("")
        add("| Category | Count | % of total |")
        add("|---|---:|---:|")
        for c in m["by_category"]:
            add("| {} | {} | {} |".format(c["category"], c["count"], c["percent_of_total"]))
        e = m["executed_only"]
        add("")
        add("Supplementary (executed only, {}): pass {}% · fail {}%".format(
            e["executed"], e["pass_percent_of_executed"], e["fail_percent_of_executed"]))
        add("")
        add("Distinct non-empty ID values: {} · Duplicate IDs: {}".format(
            m["distinct_nonempty_id_values"], m["duplicate_ids"]))
        add("")
    f = out.get("failures")
    if f:
        add("## Failure groups (exact message)")
        add("")
        add("| Count | Message | IDs |")
        add("|---:|---|---|")
        for g in f["groups"]:
            add("| {} | {} | {} |".format(g["count"], g["message"].replace("|", "\\|"), ", ".join(g["ids"])))
        add("")
    d = out.get("durations")
    if d and d.get("n"):
        add("## Durations (executed records)")
        add("")
        add("n={n}, min={min}, max={max}, mean={mean}, median={median}".format(**d))
        if d.get("outliers"):
            add("")
            add("Outliers (1.5 x IQR): " + ", ".join("{} ({})".format(o["id"], o["duration"]) for o in d["outliers"]))
        add("")
    t = out.get("trend_facts")
    if t:
        add("## Trend facts (no verdict)")
        add("")
        add("Distinct dates (all records): {} · Executed IDs on multiple dates: {} · "
            "Executed IDs on 3+ dates: {}".format(t["distinct_dates"], t["executed_ids_on_multiple_dates"],
                                                  t["executed_ids_on_3_or_more_dates"]))
        add("")
    add("## Validation findings")
    add("")
    add("| Severity | Type | Count |")
    add("|---|---|---:|")
    for c in out["validation"]["counts_by_type"]:
        add("| {} | {} | {} |".format(c["severity"], c["type"], c["count"]))
    add("")
    return "\n".join(L)


# --------------------------------------------------------------------------- cli

def parse_args(argv):
    p = argparse.ArgumentParser(
        description="Read-only validation and metrics for a delimited test execution report.")
    p.add_argument("file", help="path to the execution report (CSV, TSV, semicolon or pipe delimited)")
    p.add_argument("--map", action="append", default=[], metavar="ROLE=COLUMN",
                   help="explicit column mapping; roles: " + ", ".join(ROLES) + ". 'ROLE=' disables a role.")
    p.add_argument("--status-map", action="append", default=[], metavar="VALUE=CATEGORY",
                   help="map a status value to a category (e.g. Blocked=blocked, Error=fail)")
    p.add_argument("--delimiter", default="auto", help="auto (default), ',', ';', '|' or 'tab'")
    p.add_argument("--date-format", default="%Y-%m-%d", help="strptime format for dates (default %%Y-%%m-%%d)")
    p.add_argument("--format", choices=("json", "markdown"), default="json")
    p.add_argument("--max-examples", type=int, default=20, help="example issues shown per type (default 20)")
    args = p.parse_args(argv)
    if args.max_examples < 0:
        p.error("--max-examples must be 0 or greater")
    return args


def main(argv=None):
    args = parse_args(argv)
    try:
        output, code = analyse(args)
    except UsageError as exc:
        sys.stderr.write("error: {}\n".format(exc))
        return EXIT_USAGE
    except Exception as exc:  # pragma: no cover - defensive
        sys.stderr.write("internal error: {}: {}\n".format(type(exc).__name__, exc))
        return EXIT_INTERNAL
    if args.format == "markdown":
        text = to_markdown(output)
    else:
        text = json.dumps(output, indent=2, ensure_ascii=True, default=str)
    sys.stdout.write(text + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
