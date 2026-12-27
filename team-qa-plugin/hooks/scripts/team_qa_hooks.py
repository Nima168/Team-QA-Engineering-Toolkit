"""Shared support for the team-qa plugin hooks (H1-H5).

Configuration loading and validation, protected-path pattern matching, path
normalisation, hashing, per-session state files and hook JSON output.

Hooks are guardrails, not a security boundary. See ../CONFIG.md.
Standard library only; Python 3.8+.
"""

import hashlib
import json
import os
import re
import sys
import tempfile

IS_WINDOWS = os.name == "nt"
SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
HOOKS_DIR = os.path.dirname(SCRIPTS_DIR)
PLUGIN_ROOT = os.path.dirname(HOOKS_DIR)
DEFAULT_CONFIG_FILE = os.path.join(HOOKS_DIR, "default-config.json")
CONFIG_RELATIVE = os.path.join(".claude", "team-qa-hooks.json")
CONFIG_ENV = "TEAM_QA_HOOKS_CONFIG"
GUARDRAIL_NOTE = "team-qa hooks are guardrails, not a security boundary."

KNOWN_KEYS = {
    "version", "protected_paths", "output_paths", "block_test_commands", "test_commands",
    "test_command_exceptions", "allowed_scripts", "report_checks",
}
REPORT_KEYS = {"required_elements", "wording_warnings", "traceability"}
TRACE_KEYS = {"reports", "source", "id_pattern"}


class ConfigError(Exception):
    """The configuration file exists but cannot be used."""


# --------------------------------------------------------------------------- input / output

def read_hook_input():
    raw = sys.stdin.read()
    if not raw.strip():
        raise ValueError("empty hook input")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("hook input is not a JSON object")
    return data


def emit(obj):
    """Print the hook's JSON result. Nothing else may go to stdout."""
    sys.stdout.write(json.dumps(obj))
    sys.stdout.flush()


def pre_tool_deny(reason):
    emit({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }})


def project_root(hook_input):
    root = os.environ.get("CLAUDE_PROJECT_DIR") or hook_input.get("cwd") or os.getcwd()
    return os.path.realpath(root)


# --------------------------------------------------------------------------- patterns

def _segments(pattern):
    if pattern.endswith("/"):
        pattern += "**"
    return pattern.split("/")


def _segment_regex(segment):
    out = []
    for ch in segment:
        if ch == "*":
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(ch))
    return "".join(out)


def glob_to_regex(pattern):
    """Translate a protected-path pattern into a full-match regex over '/'-separated paths.

    '*' and '?' stay within one folder name; '**' matches zero or more folders when it
    is followed by more segments, and one or more trailing segments when it is last.
    A trailing '/' means the same as '/**'.
    """
    segs = _segments(pattern)
    parts = []
    for i, seg in enumerate(segs):
        last = i == len(segs) - 1
        if seg == "**":
            parts.append("[^/]+(?:/[^/]+)*" if last else "(?:[^/]+/)*")
        else:
            parts.append(_segment_regex(seg) + ("" if last else "/"))
    return "^" + "".join(parts) + "$"


def validate_pattern(pattern, key):
    if not isinstance(pattern, str) or not pattern.strip():
        raise ConfigError("'{}' contains an empty pattern".format(key))
    p = pattern.strip()
    if "\\" in p:
        raise ConfigError("pattern {!r} in '{}': use '/' as the separator".format(p, key))
    if p.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", p):
        raise ConfigError("pattern {!r} in '{}' must be relative to the project root".format(p, key))
    segs = _segments(p)
    if any(s in ("", ".", "..") for s in segs):
        raise ConfigError("pattern {!r} in '{}' contains an empty, '.' or '..' segment".format(p, key))
    return p


class PatternSet:
    def __init__(self, patterns):
        flags = re.IGNORECASE if IS_WINDOWS else 0
        self.patterns = list(patterns)
        self._full = [(p, re.compile(glob_to_regex(p), flags)) for p in self.patterns]
        self._segs = [
            [None if s == "**" else re.compile("^" + _segment_regex(s) + "$", flags) for s in _segments(p)]
            for p in self.patterns
        ]

    def __bool__(self):
        return bool(self.patterns)

    def match(self, rel):
        """Return the first pattern matching the root-relative path, or None."""
        if rel is None or rel == "":
            return None
        for p, rx in self._full:
            if rx.match(rel):
                return p
        return None

    def may_match_under(self, rel_dir):
        """True if some pattern could match a path inside the root-relative folder."""
        dsegs = [s for s in rel_dir.split("/") if s] if rel_dir else []
        return any(self._prefix_ok(psegs, dsegs) for psegs in self._segs)

    @classmethod
    def _prefix_ok(cls, psegs, dsegs):
        if not dsegs:
            return bool(psegs)
        if not psegs:
            return False
        if psegs[0] is None:  # '**' can absorb the rest of the folder path
            return True
        if psegs[0].match(dsegs[0]):
            return cls._prefix_ok(psegs[1:], dsegs[1:])
        return False


# --------------------------------------------------------------------------- paths

_GITBASH_DRIVE = re.compile(r"^/([A-Za-z])(?=/|$)")


def to_abs(path, base):
    """Absolute real path for a path as written, or None if it cannot be placed."""
    p = path.strip()
    if not p:
        return None
    if IS_WINDOWS:
        m = _GITBASH_DRIVE.match(p)
        if m:
            p = m.group(1).upper() + ":" + (p[2:] or "/")
    p = os.path.expanduser(p)
    if not os.path.isabs(p):
        if base is None:
            return None
        p = os.path.join(base, p)
    return os.path.realpath(p)


def rel_to_root(abs_path, root):
    """'/'-separated path relative to the project root; '' for the root; None if outside."""
    if abs_path is None:
        return None
    try:
        rel = os.path.relpath(abs_path, root)
    except ValueError:  # different drive on Windows
        return None
    rel = rel.replace(os.sep, "/")
    if rel == ".":
        return ""
    if rel == ".." or rel.startswith("../"):
        return None
    return rel


def same_path(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


# --------------------------------------------------------------------------- configuration

def config_location(root):
    override = os.environ.get(CONFIG_ENV)
    if override:
        p = os.path.expanduser(override)
        return (p if os.path.isabs(p) else os.path.join(root, p)), True
    return os.path.join(root, CONFIG_RELATIVE), False


def _str_list(data, key, default):
    value = data.get(key, default)
    if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
        raise ConfigError("'{}' must be a list of non-empty strings".format(key))
    return [x.strip() for x in value]


def normalise_command_words(words):
    """Normalise the program name so that python3, py, python.exe and paths compare equal."""
    out = []
    for i, w in enumerate(words):
        if i == 0:
            b = re.split(r"[\\/]", w)[-1].lower()
            for ext in (".exe", ".cmd", ".bat"):
                if b.endswith(ext):
                    b = b[: -len(ext)]
            if re.match(r"^(python(\d+(\.\d+)*)?w?|py)$", b):
                b = "python"
            out.append(b)
        else:
            out.append(w)
    return out


def _command_patterns(strings):
    return [normalise_command_words(s.split()) for s in strings]


def _expand_vars(text, root):
    plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT") or PLUGIN_ROOT
    return text.replace("${CLAUDE_PLUGIN_ROOT}", plugin_root).replace("${CLAUDE_PROJECT_DIR}", root)


class Config:
    def __init__(self, path, raw, data, root):
        if not isinstance(data, dict):
            raise ConfigError("the configuration must be a JSON object")
        unknown = set(data) - KNOWN_KEYS
        if unknown:
            raise ConfigError("unknown setting(s): {}".format(", ".join(sorted(unknown))))
        if data.get("version", 1) != 1:
            raise ConfigError("'version' must be 1")
        self.path = path
        self.root = root
        self.sha256 = hashlib.sha256(raw).hexdigest()

        self.protected = PatternSet(validate_pattern(p, "protected_paths")
                                    for p in _str_list(data, "protected_paths", []))
        self.outputs = PatternSet(validate_pattern(p, "output_paths")
                                  for p in _str_list(data, "output_paths", []))

        block = data.get("block_test_commands", True)
        if not isinstance(block, bool):
            raise ConfigError("'block_test_commands' must be true or false")
        self.block_test_commands = block
        tests = data.get("test_commands")
        if tests is None:
            tests = load_default_test_commands()
        elif not isinstance(tests, list) or not all(isinstance(x, str) and x.strip() for x in tests):
            raise ConfigError("'test_commands' must be null or a list of non-empty strings")
        self.test_patterns = _command_patterns(tests)
        self.test_exceptions = _command_patterns(_str_list(data, "test_command_exceptions", []))

        self.allowed_scripts = set()
        for s in _str_list(data, "allowed_scripts", []):
            p = to_abs(_expand_vars(s, root), root)
            self.allowed_scripts.add(os.path.normcase(p))

        rc = data.get("report_checks", {})
        if not isinstance(rc, dict):
            raise ConfigError("'report_checks' must be an object")
        unknown = set(rc) - REPORT_KEYS
        if unknown:
            raise ConfigError("unknown report_checks setting(s): {}".format(", ".join(sorted(unknown))))
        self.required_elements = [[a.strip() for a in e.split("|") if a.strip()]
                                  for e in _str_list(rc, "required_elements", [])]
        self.wording_warnings = _str_list(rc, "wording_warnings", [])
        self.traceability = []
        trace = rc.get("traceability", [])
        if not isinstance(trace, list):
            raise ConfigError("'report_checks.traceability' must be a list")
        for t in trace:
            if not isinstance(t, dict) or set(t) != TRACE_KEYS:
                raise ConfigError("each traceability entry needs exactly: reports, source, id_pattern")
            if not all(isinstance(t[k], str) and t[k].strip() for k in TRACE_KEYS):
                raise ConfigError("traceability values must be non-empty strings")
            src = t["source"].strip()
            if os.path.isabs(src) or ".." in re.split(r"[\\/]", src):
                raise ConfigError("traceability source {!r} must be relative to the project root".format(src))
            try:
                rx = re.compile(t["id_pattern"])
            except re.error as e:
                raise ConfigError("traceability id_pattern {!r} is not a valid regex: {}".format(t["id_pattern"], e))
            self.traceability.append({
                "reports": PatternSet([validate_pattern(t["reports"], "traceability.reports")]),
                "source": os.path.join(root, src), "source_rel": src, "id_pattern": rx,
            })

    @property
    def protection_configured(self):
        return bool(self.protected)

    def is_allowed_script(self, abs_path):
        return abs_path is not None and os.path.normcase(abs_path) in self.allowed_scripts


def load_default_test_commands():
    try:
        with open(DEFAULT_CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        tests = data["test_commands"]
        if not isinstance(tests, list) or not all(isinstance(x, str) and x.strip() for x in tests):
            raise ValueError("test_commands must be a list of strings")
        return tests
    except (OSError, ValueError, KeyError) as e:
        raise ConfigError("cannot read the plugin's default-config.json: {}".format(e))


def load_config(root):
    """Return a Config, None when no configuration exists, or raise ConfigError."""
    path, explicit = config_location(root)
    if not os.path.exists(path):
        if explicit:
            raise ConfigError("{} points to {}, which does not exist".format(CONFIG_ENV, path))
        return None
    try:
        with open(path, "rb") as f:
            raw = f.read()
        data = json.loads(raw.decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        raise ConfigError("cannot read {}: {}".format(path, e))
    return Config(path, raw, data, root)


# --------------------------------------------------------------------------- hashing and state

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def protected_files(root, patterns, start=None):
    """Map root-relative path -> absolute path for every existing protected file.

    Walks from `start` (default: the root), pruning folders no pattern can reach.
    Symlinked folders are not followed.
    """
    found = {}
    top = start or root
    for dirpath, dirnames, filenames in os.walk(top):
        rel_dir = rel_to_root(dirpath, root)
        if rel_dir is None:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames
                       if patterns.may_match_under((rel_dir + "/" + d) if rel_dir else d)]
        for name in filenames:
            rel = (rel_dir + "/" + name) if rel_dir else name
            if patterns.match(rel):
                found[rel] = os.path.join(dirpath, name)
    return found


def hash_protected(root, patterns):
    hashes = {}
    for rel, path in sorted(protected_files(root, patterns).items()):
        try:
            hashes[rel] = sha256_file(path)
        except OSError:
            hashes[rel] = "<unreadable>"
    return hashes


def state_file(session_id):
    base = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(tempfile.gettempdir(), "team-qa-hooks")
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id or "")[:120] or "unknown-session"
    return os.path.join(base, "snapshots", safe + ".json")


def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json_atomic(path, data):
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
