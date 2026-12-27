"""Command parsing for guard_bash (H2).

- A Bash lexer/parser: quotes, escapes, operators, redirections, heredocs, and
  $(...) / backtick / <(...) substitutions (returned for recursive checking).
- A PowerShell lexer: quotes, here-strings, backtick escapes, $(...) sub-expressions,
  statements split on ; | newline and braces.
- A conservative static checker for inline Python code.

This is static inspection of text. It cannot see what a program does when it runs,
so callers must treat anything it cannot classify as ambiguous.
"""

import ast
import re


class ParseError(Exception):
    pass


class Word:
    __slots__ = ("text", "raw", "quoted", "expansion", "glob", "subs", "start", "end")

    def __init__(self):
        self.text = ""
        self.raw = ""
        self.quoted = False
        self.expansion = False   # contains a variable, substitution or escape we cannot resolve
        self.glob = False        # contains an unquoted * ? [
        self.subs = []           # command strings found in $(...), `...`, <(...)
        self.start = 0
        self.end = 0

    def __repr__(self):
        return "Word({!r})".format(self.raw)


class Redirect:
    __slots__ = ("op", "target", "fd")

    def __init__(self, op, target, fd=None):
        self.op, self.target, self.fd = op, target, fd


class SimpleCommand:
    __slots__ = ("words", "redirects", "heredoc", "heredoc_quoted", "boundary")

    def __init__(self, boundary=False):
        self.words = []
        self.redirects = []
        self.heredoc = None
        self.heredoc_quoted = False
        self.boundary = boundary  # marks a subshell boundary: the working folder becomes unknown


# =========================================================================== Bash

_BASH_OPS = sorted([
    "&>>", "<<<", "<<-", "&&", "||", ";;", "|&", ">>", "&>", ">|", "<<", "<>", ">&", "<&",
    "<(", ">(", ">", "<", "|", ";", "&", "(", ")", "\n",
], key=len, reverse=True)
_WORD_BREAK = set(" \t\r\n;&|<>()")
SEPARATORS = {";", "&", "&&", "||", "|", "|&", ";;", "\n"}
SUBSHELL = {"(", ")"}
REDIR_OPS = {">", ">>", ">|", "&>", "&>>", "<", "<>", "<<<", ">&", "<&"}


def _balanced(s, i):
    """s[i] == '('. Return (inner text, index after the matching ')')."""
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "'":
            k = s.find("'", j + 1)
            if k < 0:
                raise ParseError("unterminated single quote")
            j = k + 1
            continue
        if c == '"':
            j += 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            if j >= n:
                raise ParseError("unterminated double quote")
            j += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ParseError("unbalanced parentheses")


def _find_backtick(s, i):
    j = i
    while j < len(s):
        if s[j] == "\\":
            j += 2
            continue
        if s[j] == "`":
            return j
        j += 1
    raise ParseError("unterminated backtick")


def _read_dollar(s, i, buf, w):
    n = len(s)
    nxt = s[i + 1] if i + 1 < n else ""
    if nxt == "(":
        inner, j = _balanced(s, i + 1)
        if inner.startswith("(") and inner.endswith(")"):  # $(( arithmetic ))
            inner = inner[1:-1]
        w.subs.append(inner)
        w.expansion = True
        buf.append("\x00")
        return j
    if nxt == "{":
        j = s.find("}", i + 2)
        if j < 0:
            raise ParseError("unterminated ${")
        w.expansion = True
        buf.append("\x00")
        return j + 1
    if nxt == "'":  # $'...' ANSI-C quoting can encode any character: treat as unresolvable
        j = i + 2
        while j < n and s[j] != "'":
            j += 2 if s[j] == "\\" else 1
        if j >= n:
            raise ParseError("unterminated $'")
        w.expansion = True
        buf.append("\x00")
        return j + 1
    if nxt and (nxt.isalpha() or nxt == "_"):
        j = i + 1
        while j < n and (s[j].isalnum() or s[j] == "_"):
            j += 1
        w.expansion = True
        buf.append("\x00")
        return j
    if nxt and (nxt.isdigit() or nxt in "@*#?$!-"):
        w.expansion = True
        buf.append("\x00")
        return i + 2
    buf.append("$")
    return i + 1


def _read_dquote(s, i, buf, w):
    n = len(s)
    while i < n:
        c = s[i]
        if c == '"':
            return i + 1
        if c == "\\" and i + 1 < n and s[i + 1] in '$`"\\\n':
            if s[i + 1] != "\n":
                buf.append(s[i + 1])
            i += 2
            continue
        if c == "$":
            i = _read_dollar(s, i, buf, w)
            continue
        if c == "`":
            j = _find_backtick(s, i + 1)
            w.subs.append(s[i + 1:j])
            w.expansion = True
            buf.append("\x00")
            i = j + 1
            continue
        buf.append(c)
        i += 1
    raise ParseError("unterminated double quote")


def _read_word(s, i):
    n = len(s)
    buf, w = [], Word()
    w.start = i
    while i < n:
        c = s[i]
        if c in _WORD_BREAK:
            break
        if c == "\\":
            if i + 1 < n:
                if s[i + 1] != "\n":
                    buf.append(s[i + 1])
                    w.quoted = True
                i += 2
            else:
                i += 1
            continue
        if c == "'":
            j = s.find("'", i + 1)
            if j < 0:
                raise ParseError("unterminated single quote")
            buf.append(s[i + 1:j])
            w.quoted = True
            i = j + 1
            continue
        if c == '"':
            i = _read_dquote(s, i + 1, buf, w)
            w.quoted = True
            continue
        if c == "$":
            i = _read_dollar(s, i, buf, w)
            continue
        if c == "`":
            j = _find_backtick(s, i + 1)
            w.subs.append(s[i + 1:j])
            w.expansion = True
            buf.append("\x00")
            i = j + 1
            continue
        if c in "*?[":
            w.glob = True
        if c == "{":
            close = s.find("}", i)
            if close > i and ("," in s[i:close] or ".." in s[i:close]):
                w.glob = True  # brace expansion such as {a,b} or {1..3}
        buf.append(c)
        i += 1
    w.text = "".join(buf)
    w.end = i
    w.raw = s[w.start:i]
    return w, i


def _read_heredoc(s, i, delim, strip_tabs):
    lines, n = [], len(s)
    while True:
        j = s.find("\n", i)
        line = s[i:] if j < 0 else s[i:j]
        nxt = n if j < 0 else j + 1
        cmp = line.lstrip("\t") if strip_tabs else line
        if cmp.rstrip("\r") == delim:
            return "\n".join(lines), nxt
        lines.append(line)
        if j < 0:
            return "\n".join(lines), n
        i = nxt


def lex_bash(s):
    toks, pending = [], []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in " \t\r":
            i += 1
            continue
        if s.startswith("\\\n", i):
            i += 2
            continue
        if c == "#" and (i == 0 or s[i - 1] in " \t\n;&|()"):
            j = s.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "\n":
            toks.append(("op", "\n", i, i + 1))
            i += 1
            for req in pending:
                body, i = _read_heredoc(s, i, req["delim"], req["strip"])
                req["tok"]["body"] = body
            pending = []
            continue
        op = next((o for o in _BASH_OPS if s.startswith(o, i)), None)
        if op in ("<(", ">("):
            inner, j = _balanced(s, i + 1)
            w = Word()
            w.text, w.raw, w.expansion, w.subs, w.start, w.end = "\x00", s[i:j], True, [inner], i, j
            toks.append(("word", w))
            i = j
            continue
        if op:
            toks.append(("op", op, i, i + len(op)))
            i += len(op)
            if op in ("<<", "<<-"):
                while i < n and s[i] in " \t":
                    i += 1
                w, i = _read_word(s, i)
                if not w.raw:
                    raise ParseError("heredoc without a delimiter")
                tok = {"body": None, "quoted": w.quoted}
                toks.append(("heredoc", tok))
                pending.append({"delim": w.text, "strip": op == "<<-", "tok": tok})
            continue
        w, i = _read_word(s, i)
        toks.append(("word", w))
    for req in pending:  # heredoc started on the last line: no body
        req["tok"]["body"] = ""
    return toks


def parse_bash(s):
    """Return the simple commands of a Bash command string, in order."""
    toks = lex_bash(s)
    cmds, cur = [], SimpleCommand()

    def flush():
        nonlocal cur
        if cur.words or cur.redirects or cur.heredoc is not None:
            cmds.append(cur)
        cur = SimpleCommand()

    k = 0
    while k < len(toks):
        t = toks[k]
        if t[0] == "word":
            cur.words.append(t[1])
            k += 1
            continue
        if t[0] == "heredoc":
            k += 1
            continue
        op = t[1]
        if op in SEPARATORS:
            flush()
            k += 1
            continue
        if op in SUBSHELL:
            flush()
            cmds.append(SimpleCommand(boundary=True))
            k += 1
            continue
        if op in ("<<", "<<-"):
            hd = toks[k + 1][1]
            cur.heredoc, cur.heredoc_quoted = hd["body"], hd["quoted"]
            k += 2
            continue
        if op in REDIR_OPS:
            fd = None
            if cur.words and cur.words[-1].end == t[2] and cur.words[-1].raw.isdigit():
                fd = cur.words.pop().text
            if k + 1 >= len(toks) or toks[k + 1][0] != "word":
                raise ParseError("redirection {!r} without a target".format(op))
            cur.redirects.append(Redirect(op, toks[k + 1][1], fd))
            k += 2
            continue
        raise ParseError("unexpected operator {!r}".format(op))
    flush()
    return cmds


# =========================================================================== PowerShell

class PSStatement:
    __slots__ = ("words", "redirects", "stop_parsing")

    def __init__(self):
        self.words, self.redirects, self.stop_parsing = [], [], False


_PS_REDIRECT = re.compile(r"(?:[1-6*])?>>?(?:&[12])?")


def _ps_read_dollar(s, i, w):
    n = len(s)
    if s.startswith("$(", i):
        inner, j = _balanced_ps(s, i + 1)
        w.subs.append(inner)
        w.expansion = True
        return j, "\x00"
    if s.startswith("${", i):
        j = s.find("}", i)
        if j < 0:
            raise ParseError("unterminated ${")
        w.expansion = True
        return j + 1, "\x00"
    j = i + 1
    while j < n and (s[j].isalnum() or s[j] in "_:?"):
        j += 1
    if j == i + 1:
        return i + 1, "$"
    name = s[i + 1:j].lower()
    if name in ("null",):
        return j, "$null"
    w.expansion = True
    return j, "\x00"


def _balanced_ps(s, i):
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c == "`":
            j += 2
            continue
        if c == "'":
            k = s.find("'", j + 1)
            if k < 0:
                raise ParseError("unterminated single quote")
            j = k + 1
            continue
        if c == '"':
            j += 1
            while j < n and s[j] != '"':
                j += 2 if s[j] == "`" else 1
            j += 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ParseError("unbalanced parentheses")


def parse_powershell(s):
    """Split PowerShell code into statements of words. Parentheses separate words but
    not statements, so the arguments of a method call stay with their command."""
    stmts, cur = [], PSStatement()
    i, n = 0, len(s)

    def flush():
        nonlocal cur
        if cur.words or cur.redirects:
            stmts.append(cur)
        cur = PSStatement()

    while i < n:
        c = s[i]
        if c in " \t\r,":
            i += 1
            continue
        if s.startswith("<#", i):
            j = s.find("#>", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "#":
            j = s.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in "\n;|{}" or s.startswith("&&", i) or s.startswith("||", i):
            flush()
            i += 2 if s.startswith(("&&", "||"), i) else 1
            continue
        if c in "()":
            i += 1
            continue
        if c == "&" or (c == "." and i + 1 < n and s[i + 1] in " \t"):
            i += 1  # call / dot-source operator: the next word is the program
            continue
        if s.startswith("--%", i):
            w = Word()
            w.text = w.raw = s[i:].split("\n")[0]
            w.expansion = True
            cur.words.append(w)
            cur.stop_parsing = True
            i += len(w.raw)
            continue
        m = _PS_REDIRECT.match(s, i) if (c == ">" or s[i + 1:i + 2] == ">") else None
        if m:
            op = m.group(0)
            i = m.end()
            if op.endswith(("&1", "&2")):
                continue
            while i < n and s[i] in " \t":
                i += 1
            w, i = _ps_read_word(s, i)
            cur.redirects.append(Redirect(op, w))
            continue
        w, i = _ps_read_word(s, i)
        cur.words.append(w)
    flush()
    return stmts


def _ps_read_word(s, i):
    n = len(s)
    w, buf = Word(), []
    w.start = i
    if s.startswith(("@'", '@"'), i) and s[i + 2:i + 3] in ("\n", "\r"):
        q = s[i + 1]
        end = re.compile(r"\r?\n" + q + "@").search(s, i + 2)
        if not end:
            raise ParseError("unterminated here-string")
        body = s[i + 2:end.start()].lstrip("\r\n")
        if q == '"' and ("$" in body or "`" in body):
            w.expansion = True
        buf.append(body)
        w.quoted = True
        i = end.end()
    while i < n:
        c = s[i]
        if c in " \t\r\n;|(){},>":
            break
        if c == "`":
            if i + 1 < n:
                buf.append(s[i + 1])
            i += 2
            continue
        if c == "'":
            j = i + 1
            part = []
            while True:
                k = s.find("'", j)
                if k < 0:
                    raise ParseError("unterminated single quote")
                part.append(s[j:k])
                if s.startswith("''", k):
                    part.append("'")
                    j = k + 2
                    continue
                break
            buf.append("".join(part))
            w.quoted = True
            i = k + 1
            continue
        if c == '"':
            j = i + 1
            while j < n and s[j] != '"':
                if s[j] == "`":
                    if j + 1 < n:
                        buf.append(s[j + 1])
                    j += 2
                    continue
                if s[j] == "$":
                    j, txt = _ps_read_dollar(s, j, w)
                    buf.append(txt)
                    continue
                buf.append(s[j])
                j += 1
            if j >= n:
                raise ParseError("unterminated double quote")
            w.quoted = True
            i = j + 1
            continue
        if c == "$":
            i, txt = _ps_read_dollar(s, i, w)
            buf.append(txt)
            continue
        if c in "*?[" and not w.text.startswith("["):
            w.glob = True
        buf.append(c)
        i += 1
    w.text = "".join(buf)
    w.end = i
    w.raw = s[w.start:i]
    if not w.raw:
        raise ParseError("unexpected character {!r}".format(s[i:i + 1]))
    return w, i


# =========================================================================== Python checker

ALLOWED_MODULES = {
    "re", "sys", "json", "csv", "hashlib", "collections", "statistics", "math", "itertools",
    "functools", "datetime", "decimal", "fractions", "string", "textwrap", "unicodedata",
    "io", "os", "os.path", "pathlib",
}
MEMBER_RULES = {  # module -> allowed members (None = all members allowed)
    "os": {"path", "stat", "listdir", "scandir", "walk", "getcwd", "sep"},
    "io": {"StringIO", "BytesIO", "open", "TextIOWrapper"},
    "pathlib": {"Path", "PurePath", "PurePosixPath", "PureWindowsPath", "PosixPath", "WindowsPath"},
    "sys": None,
}
SYS_DENIED = {"modules", "meta_path", "path_hooks", "settrace", "setprofile", "addaudithook", "_getframe"}
MODULE_OBJECTS = {"os", "os.path", "io", "pathlib", "sys"}
DENIED_NAMES = {"exec", "eval", "compile", "__import__", "globals", "locals", "vars",
                "setattr", "delattr", "breakpoint", "__builtins__"}
ALLOWED_DUNDER_NAMES = {"__name__", "__file__", "__doc__"}
WRITE_ATTRS = {"write_text", "write_bytes", "unlink", "rmdir", "mkdir", "touch", "chmod",
               "lchmod", "symlink_to", "hardlink_to", "link_to", "rename"}
PATHLIB_WRITE_ATTRS = {"replace"}
_READ_MODE = re.compile(r"^[rbt]*$")


class _PyChecker(ast.NodeVisitor):
    def __init__(self, tree):
        self.problems = []
        self.aliases = {}          # local name -> qualified name ("os", "os.remove", "io.open", ...)
        self.uses_pathlib = any(
            (isinstance(n, ast.Import) and any(a.name.split(".")[0] == "pathlib" for a in n.names))
            or (isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "pathlib")
            for n in ast.walk(tree))
        self.parent = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                self.parent[child] = node

    def deny(self, node, msg):
        self.problems.append("line {}: {}".format(getattr(node, "lineno", "?"), msg))

    # imports ---------------------------------------------------------------
    def _check_member(self, node, module, member):
        if module == "sys" and member in SYS_DENIED:
            self.deny(node, "sys.{} is not allowed".format(member))
            return
        allowed = MEMBER_RULES.get(module, None)
        if module in MEMBER_RULES and allowed is not None and member not in allowed:
            self.deny(node, "{}.{} is not allowed in read-only code".format(module, member))

    def visit_Import(self, node):
        for a in node.names:
            if a.name not in ALLOWED_MODULES:
                self.deny(node, "import of {} is not allowed".format(a.name))
            if a.asname:
                self.aliases[a.asname] = a.name
            else:
                self.aliases[a.name.split(".")[0]] = a.name.split(".")[0]

    def visit_ImportFrom(self, node):
        mod = node.module or ""
        if node.level:
            self.deny(node, "relative imports are not allowed")
            return
        if mod not in ALLOWED_MODULES:
            self.deny(node, "import from {} is not allowed".format(mod))
            return
        for a in node.names:
            if a.name == "*":
                self.deny(node, "'from {} import *' is not allowed".format(mod))
                continue
            self._check_member(node, mod, a.name)
            self.aliases[a.asname or a.name] = mod + "." + a.name

    # names and attributes ----------------------------------------------------
    def _qualified(self, node):
        """Qualified name for Name/Attribute chains rooted in an import alias, else None."""
        if isinstance(node, ast.Name):
            return self.aliases.get(node.id)
        if isinstance(node, ast.Attribute):
            base = self._qualified(node.value)
            return base + "." + node.attr if base else None
        return None

    def _is_call_func(self, node):
        p = self.parent.get(node)
        return isinstance(p, ast.Call) and p.func is node

    def visit_Name(self, node):
        name = node.id
        if name.startswith("__") and name.endswith("__") and name not in ALLOWED_DUNDER_NAMES:
            self.deny(node, "use of {} is not allowed".format(name))
        elif name in DENIED_NAMES:
            self.deny(node, "use of {} is not allowed".format(name))
        qual = self.aliases.get(name)
        if name == "open" and qual is None or qual == "io.open":
            if not self._is_call_func(node):
                self.deny(node, "indirect reference to open() is not allowed")
        if name == "getattr" and not self._is_call_func(node):
            self.deny(node, "indirect reference to getattr() is not allowed")
        if qual in MODULE_OBJECTS:
            p = self.parent.get(node)
            if not (isinstance(p, ast.Attribute) and p.value is node):
                self.deny(node, "module {} may only be used as module.member".format(qual))
        if isinstance(node.ctx, (ast.Store, ast.Del)) and name in self.aliases:
            self.deny(node, "rebinding the imported name {} is not allowed".format(name))

    def _check_attr_name(self, node, attr):
        if attr.startswith("__") and attr.endswith("__"):
            self.deny(node, "attribute {} is not allowed".format(attr))
        elif attr in WRITE_ATTRS:
            self.deny(node, "attribute .{} can change files".format(attr))
        elif attr in PATHLIB_WRITE_ATTRS and self.uses_pathlib:
            self.deny(node, "attribute .{} can move files when pathlib is used".format(attr))

    def visit_Attribute(self, node):
        self._check_attr_name(node, node.attr)
        qual = self._qualified(node)
        if qual:
            parts = qual.split(".")
            if parts[0] in MEMBER_RULES and len(parts) >= 2 and not qual.startswith("os.path"):
                self._check_member(node, parts[0], parts[1])
        if node.attr == "open" and not self._is_call_func(node):
            self.deny(node, "indirect reference to .open() is not allowed")
        self.generic_visit(node)

    # calls -------------------------------------------------------------------
    def _check_mode(self, node, mode_pos):
        if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):
            self.deny(node, "open() with *args or **kwargs cannot be checked")
            return
        mode = node.args[mode_pos] if len(node.args) > mode_pos else None
        for k in node.keywords:
            if k.arg == "mode":
                mode = k.value
            elif k.arg == "opener":
                self.deny(node, "open() with an opener is not allowed")
        if mode is None:
            return
        if not (isinstance(mode, ast.Constant) and isinstance(mode.value, str)):
            self.deny(node, "open() mode must be a literal string")
        elif not _READ_MODE.match(mode.value):
            self.deny(node, "open() mode {!r} is not read-only".format(mode.value))

    def visit_Call(self, node):
        f = node.func
        qual = self._qualified(f)
        if isinstance(f, ast.Name) and f.id == "open" and self.aliases.get("open") is None:
            self._check_mode(node, 1)
        elif qual == "io.open":
            self._check_mode(node, 1)
        elif isinstance(f, ast.Attribute) and f.attr == "open":
            self._check_mode(node, 0)
        elif isinstance(f, ast.Name) and f.id == "getattr":
            if len(node.args) < 2 or not (isinstance(node.args[1], ast.Constant)
                                          and isinstance(node.args[1].value, str)):
                self.deny(node, "getattr() with a computed attribute name is not allowed")
            else:
                attr = node.args[1].value
                self._check_attr_name(node, attr)
                if attr == "open":
                    self.deny(node, "getattr(..., 'open') is not allowed")
        self.generic_visit(node)


def check_python_readonly(code):
    """Return a list of problems; an empty list means the code passed the read-only check."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return ["the code could not be parsed as Python ({})".format(e.msg)]
    checker = _PyChecker(tree)
    checker.visit(tree)
    return checker.problems
