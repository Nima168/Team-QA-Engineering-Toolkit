"""H2 guard_bash (PreToolUse: Bash | PowerShell).

Denies shell commands that run tests (when test blocking is on) or that could change
a protected input file. Read-only commands are allowed. Anything that cannot be
resolved with confidence is denied while protection is configured.

Static inspection of command text only: hooks are guardrails, not a security boundary.
"""

import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import team_qa_hooks as th  # noqa: E402
from shell_parse import (ParseError, check_python_readonly, parse_bash,  # noqa: E402
                         parse_powershell)

MAX_DEPTH = 4
SAFE_TARGETS = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty", "nul", "$null", "-"}

READ_ONLY = {
    "cat", "head", "tail", "less", "more", "wc", "grep", "egrep", "fgrep", "rg", "ag", "cut", "diff",
    "cmp", "comm", "join", "paste", "file", "stat", "ls", "dir", "tree", "du", "df", "sha256sum",
    "sha1sum", "sha512sum", "md5sum", "shasum", "cksum", "b2sum", "echo", "printf", "pwd", "true",
    "false", "test", "[", "[[", "which", "type", "whereis", "basename", "dirname", "realpath",
    "readlink", "column", "nl", "od", "hexdump", "strings", "fold", "tr", "rev", "jq", "date",
    "whoami", "id", "uname", "hostname", "printenv", "sleep", "seq", "expr", "nproc", "ps", "wait",
    "exit", "return", "set", "shopt", "export", "local", "declare", "unset", "trap", "umask", "hash",
    "read", "alias", "history", "command", ":",
}
SKIP_KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}",
                 "time", "esac"}
NON_COMMAND_KEYWORDS = {"for", "select", "case", "function"}
WRITE_ALL = {"rm", "rmdir", "unlink", "shred", "truncate", "touch", "chmod", "chown", "chgrp",
             "mkdir", "mkfifo", "mknod", "split", "csplit", "patch"}
COPY_LIKE = {"cp", "install", "rsync", "scp", "ln"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
POWERSHELLS = {"powershell", "pwsh"}
INLINE_INTERPRETERS = {
    "node": {"-e", "--eval", "-p", "--print"}, "nodejs": {"-e", "--eval", "-p", "--print"},
    "deno": {"eval"}, "bun": {"-e", "--eval"}, "perl": {"-e", "-E", "-i", "-pi"},
    "ruby": {"-e", "-i"}, "php": {"-r"}, "rscript": {"-e"}, "lua": {"-e"}, "osascript": {"-e"},
}
GIT_READ = {"status", "diff", "log", "show", "blame", "ls-files", "ls-tree", "rev-parse", "branch",
            "grep", "cat-file", "describe", "shortlog", "remote", "fetch", "tag", "reflog", "config",
            "add", "commit", "push", "help", "version"}
GIT_TREE = {"checkout", "switch", "restore", "reset", "clean", "stash", "merge", "rebase", "pull",
            "cherry-pick", "revert", "apply", "am", "rm", "mv", "read-tree", "checkout-index",
            "sparse-checkout", "worktree"}

PS_ALIASES = {
    "cat": "get-content", "gc": "get-content", "type": "get-content", "ls": "get-childitem",
    "dir": "get-childitem", "gci": "get-childitem", "rm": "remove-item", "del": "remove-item",
    "erase": "remove-item", "ri": "remove-item", "rd": "remove-item", "rmdir": "remove-item",
    "mv": "move-item", "move": "move-item", "mi": "move-item", "cp": "copy-item", "copy": "copy-item",
    "cpi": "copy-item", "sc": "set-content", "ac": "add-content", "ni": "new-item", "ren": "rename-item",
    "rni": "rename-item", "clc": "clear-content", "echo": "write-output", "write": "write-output",
    "sls": "select-string", "tee": "tee-object", "select": "select-object", "measure": "measure-object",
    "sort": "sort-object", "where": "where-object", "?": "where-object", "%": "foreach-object",
    "foreach": "foreach-object", "cd": "set-location", "sl": "set-location", "chdir": "set-location",
    "pushd": "push-location", "popd": "pop-location", "iex": "invoke-expression", "gi": "get-item",
    "pwd": "get-location", "gl": "get-location", "ft": "format-table", "fl": "format-list",
}
PS_READ = {
    "get-content", "get-childitem", "get-item", "get-filehash", "select-string", "test-path",
    "import-csv", "measure-object", "get-location", "resolve-path", "split-path", "join-path",
    "write-output", "write-host", "select-object", "where-object", "sort-object", "format-table",
    "format-list", "out-string", "out-host", "out-null", "convertfrom-json", "convertto-json",
    "convertfrom-csv", "compare-object", "get-date", "get-command", "group-object", "foreach-object",
    "get-itemproperty", "get-acl", "write-verbose", "write-warning", "write-error",
}
PS_WRITE = {
    "set-content", "add-content", "out-file", "remove-item", "move-item", "copy-item", "rename-item",
    "clear-content", "new-item", "tee-object", "export-csv", "set-item", "clear-item", "set-itemproperty",
    "expand-archive", "compress-archive", "invoke-webrequest", "invoke-restmethod", "export-clixml",
    "set-acl", "new-itemproperty", "remove-itemproperty",
}
PS_PATH_PARAMS = {"-path", "-literalpath", "-filepath", "-destination", "-destinationpath", "-outfile",
                  "-target", "-pspath", "-lp"}
PS_SWITCHES = {"-force", "-recurse", "-nonewline", "-append", "-whatif", "-confirm", "-passthru",
               "-noclobber", "-raw", "-notypeinformation", "-container", "-file", "-directory",
               "-hidden", "-erroraction"}
PS_WRITE_METHOD = re.compile(
    r"::\s*(Write\w*|Append\w*|Delete|Move|Copy|Replace|Create\w*|Open(?!Read\b|Text\b)\w*|"
    r"Encrypt|Decrypt|Set\w+)\b|\.(Delete|MoveTo|CopyTo|Replace|WriteAll\w*|AppendAll\w*|"
    r"Create\w*|OpenWrite|SetAccessControl|Encrypt|Decrypt)\b", re.IGNORECASE)


class Ctx:
    def __init__(self, cfg, root, cwd):
        self.cfg, self.root, self.cwd = cfg, root, cwd

    def copy(self):
        return Ctx(self.cfg, self.root, self.cwd)

    @property
    def protect(self):
        return self.cfg.protection_configured


# --------------------------------------------------------------------------- path checks

def _protected_in_abs(ctx, abs_path, shown):
    rel = th.rel_to_root(abs_path, ctx.root)
    if rel is None:
        return None
    pat = ctx.cfg.protected.match(rel)
    if pat:
        return "{} matches protected pattern '{}'".format(shown, pat)
    if os.path.isdir(abs_path):
        inside = th.protected_files(ctx.root, ctx.cfg.protected, start=abs_path)
        if inside:
            return "{} contains protected file '{}'".format(shown, sorted(inside)[0])
    return None


def classify(ctx, word, text=None):
    """('ok'|'protected'|'unresolved', detail) for a path argument as written."""
    shown = getattr(word, "raw", None) or text or ""
    if text is None:
        if word.expansion:
            return "unresolved", "'{}' contains a variable or substitution".format(shown)
        text = word.text
    if text.strip().lower() in SAFE_TARGETS or not text.strip():
        return "ok", None
    is_glob = getattr(word, "glob", False) and text is word.text
    if ctx.cwd is None and not os.path.isabs(os.path.expanduser(text)) and not re.match(r"^/[A-Za-z](/|$)", text):
        return "unresolved", "'{}' is relative to an unknown folder (after a cd that could not be resolved)".format(shown)
    if is_glob:
        base = ctx.cwd if not os.path.isabs(text) else ""
        matches = glob.glob(os.path.join(base, text))
        for m in matches:
            hit = _protected_in_abs(ctx, os.path.realpath(m), "'{}' (matching {})".format(m, shown))
            if hit:
                return "protected", hit
        if re.search(r"\{[^}]*(,|\.\.)", text):
            return "unresolved", "'{}' uses brace expansion".format(shown)
        return "ok", None
    abs_path = th.to_abs(text, ctx.cwd)
    if abs_path is None:
        return "unresolved", "'{}' cannot be resolved".format(shown)
    hit = _protected_in_abs(ctx, abs_path, "'{}'".format(shown))
    return ("protected", hit) if hit else ("ok", None)


def check_targets(ctx, words, verb):
    if not ctx.protect:
        return None
    for w in words:
        status, detail = classify(ctx, w)
        if status == "protected":
            return "{}: {}".format(verb, detail)
        if status == "unresolved":
            return "{}: write target cannot be resolved, {}".format(verb, detail)
    return None


def is_existing_dir(ctx, word):
    if word.expansion or word.glob:
        return False
    p = th.to_abs(word.text, ctx.cwd)
    return bool(p) and os.path.isdir(p)


def check_dest(ctx, dest, sources, verb):
    """Destination of cp/mv/ln: an existing folder is checked by the file created inside it."""
    if is_existing_dir(ctx, dest):
        return check_into(ctx, dest, sources, verb)
    return check_targets(ctx, [dest], verb + " writes to")


def check_into(ctx, dest_word, sources, verb):
    """For cp/mv/ln into an existing folder, also check dest/<source name>."""
    if not ctx.protect or dest_word.expansion:
        return None
    dest = th.to_abs(dest_word.text, ctx.cwd)
    if dest and os.path.isdir(dest):
        for s in sources:
            if s.expansion:
                return "{}: source '{}' cannot be resolved, so the destination name is unknown".format(verb, s.raw)
            target = os.path.join(dest, os.path.basename(s.text.rstrip("/\\")))
            hit = _protected_in_abs(ctx, os.path.realpath(target), "'{}'".format(target))
            if hit:
                return "{}: {}".format(verb, hit)
    return None


def generic_args(ctx, name, args):
    """An unknown program: deny if any argument is, or could be, a protected path."""
    if not ctx.protect:
        return None
    for a in args:
        if a.expansion:
            return ("'{}' is not a known read-only command and argument '{}' contains a variable "
                    "or substitution, so it could be a protected path".format(name, a.raw))
        text = a.text
        if text.startswith("-"):
            if "=" in text:
                status, detail = classify(ctx, a, text=text.split("=", 1)[1])
                if status != "ok":
                    return "'{}' is not a known read-only command: {}".format(name, detail)
            continue
        status, detail = classify(ctx, a)
        if status != "ok":
            return "'{}' is not a known read-only command: {}".format(name, detail)
    return None


def non_options(args):
    return [a for a in args if not (not a.expansion and a.text.startswith("-") and a.text != "-")]


# --------------------------------------------------------------------------- tests

def test_match(ctx, words):
    if not ctx.cfg.block_test_commands or not words or any(w.expansion for w in words[:4]):
        return None
    norm = th.normalise_command_words([w.text for w in words])
    for exc in ctx.cfg.test_exceptions:
        if norm[:len(exc)] == exc:
            return None
    for pat in ctx.cfg.test_patterns:
        if norm[:len(pat)] == pat:
            return " ".join(pat)
    return None


def strip_wrappers(words):
    i = 0
    while i < len(words):
        w = words[i]
        t = w.text
        if not w.expansion and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t) and not w.quoted:
            i += 1
            continue
        b = os.path.basename(t).lower()
        if b in ("sudo", "doas", "nohup", "builtin", "exec", "nice", "stdbuf", "time"):
            i += 1
            while i < len(words) and words[i].text.startswith("-"):
                i += 1
            continue
        if b == "env":
            i += 1
            while i < len(words) and (words[i].text.startswith("-") or "=" in words[i].text):
                i += 1
            continue
        if b == "timeout":
            i += 1
            while i < len(words) and words[i].text.startswith("-"):
                i += 1
            i += 1
            continue
        if b in ("npx", "bunx"):
            i += 1
            while i < len(words) and words[i].text.startswith("-"):
                i += 1
            continue
        nxt = words[i + 1].text if i + 1 < len(words) else ""
        if b in ("uv", "poetry", "pipenv", "pdm", "hatch", "rye") and nxt == "run":
            i += 2
            continue
        if b in ("pnpm", "yarn") and nxt in ("exec", "dlx"):
            i += 2
            continue
        break
    return words[i:]


# --------------------------------------------------------------------------- interpreters

def check_python(ctx, cmd, args, heredoc, heredoc_quoted, stdin_redirected, here_string):
    code_word = code_text = script = module = None
    stdin_code = False
    i = 0
    while i < len(args):
        a = args[i]
        t = a.text
        if a.expansion:
            if not ctx.protect:
                return None
            return "python argument '{}' contains a variable or substitution".format(a.raw)
        if t == "-c":
            if i + 1 >= len(args):
                return "python -c without code"
            code_word = args[i + 1]
            code_text = code_word.text
            rest = args[i + 2:]
            break
        if t.startswith("-c") and len(t) > 2:
            code_word, code_text = a, t[2:]
            rest = args[i + 1:]
            break
        if t == "-m":
            module = args[i + 1].text if i + 1 < len(args) else ""
            rest = args[i + 2:]
            break
        if t == "-":
            stdin_code = True
            rest = args[i + 1:]
            break
        if t.startswith("-"):
            i += 2 if t in ("-W", "-X", "-Q") else 1
            continue
        script = a
        rest = args[i + 1:]
        break
    else:
        stdin_code = True
        rest = []

    if not ctx.protect:
        return None
    if code_word is not None:
        if code_word.expansion:
            return "python -c code contains a variable or substitution and cannot be checked"
        problems = check_python_readonly(code_text)
        return ("inline Python is not verifiably read-only: " + "; ".join(problems[:3])) if problems else None
    if stdin_code:
        if heredoc is not None:
            if not heredoc_quoted and ("$" in heredoc or "`" in heredoc):
                return "an unquoted heredoc may be changed by shell expansion; quote the delimiter (<<'EOF')"
            problems = check_python_readonly(heredoc)
            return ("inline Python is not verifiably read-only: " + "; ".join(problems[:3])) if problems else None
        if here_string is not None:
            if here_string.expansion:
                return "Python code in a here-string contains a variable or substitution"
            problems = check_python_readonly(here_string.text)
            return ("inline Python is not verifiably read-only: " + "; ".join(problems[:3])) if problems else None
        if stdin_redirected:
            return "Python code read from a redirected file cannot be checked"
        return "Python code read from standard input (for example a pipe) cannot be checked"
    if script is not None:
        abs_script = th.to_abs(script.text, ctx.cwd) if ctx.cwd or os.path.isabs(script.text) else None
        if ctx.cfg.is_allowed_script(abs_script):
            return None
        return generic_args(ctx, "python " + script.raw, rest)
    return generic_args(ctx, "python -m " + (module or ""), rest)


# --------------------------------------------------------------------------- Bash

def analyse_bash(ctx, command, depth=0):
    if depth > MAX_DEPTH:
        return "the command is nested too deeply to check"
    try:
        cmds = parse_bash(command)
    except ParseError as e:
        return "the command could not be parsed ({})".format(e)
    for c in cmds:
        if c.boundary:
            ctx.cwd = None  # a subshell may have changed folder
            continue
        reason = analyse_simple(ctx, c, depth)
        if reason:
            return reason
    return None


def analyse_simple(ctx, cmd, depth):
    for w in cmd.words + [r.target for r in cmd.redirects]:
        for sub in w.subs:
            reason = analyse_bash(ctx.copy(), sub, depth + 1)
            if reason:
                return "inside a substitution: " + reason

    here_string = None
    stdin_redirected = False
    for r in cmd.redirects:
        if r.op in (">", ">>", ">|", "&>", "&>>", "<>"):
            reason = check_targets(ctx, [r.target], "output redirection")
            if reason:
                return reason
        elif r.op in (">&", "<&"):
            if not (r.target.text.isdigit() or r.target.text == "-"):
                reason = check_targets(ctx, [r.target], "output redirection")
                if reason:
                    return reason
        elif r.op == "<<<":
            here_string = r.target
        elif r.op == "<":
            stdin_redirected = True

    words = list(cmd.words)
    while words and not words[0].expansion and words[0].text in SKIP_KEYWORDS:
        words = words[1:]
    if words and not words[0].expansion and words[0].text in NON_COMMAND_KEYWORDS:
        return None
    words = strip_wrappers(words)
    if not words:
        return None
    first = words[0]
    if first.expansion:
        if ctx.protect or ctx.cfg.block_test_commands:
            return "the program name '{}' contains a variable or substitution".format(first.raw)
        return None
    test = test_match(ctx, words)
    if test:
        return "'{}' runs tests; test commands are blocked (block_test_commands)".format(test)

    name = os.path.basename(first.text).lower()
    for ext in (".exe", ".cmd", ".bat"):
        if name.endswith(ext):
            name = name[: -len(ext)]
    args = words[1:]

    if name in ("cd", "pushd"):
        targets = non_options(args)
        if not targets:
            ctx.cwd = os.path.expanduser("~") if name == "cd" else None
        elif targets[-1].expansion or targets[-1].glob:
            ctx.cwd = None
        else:
            ctx.cwd = th.to_abs(targets[-1].text, ctx.cwd)
        return None
    if name == "popd":
        ctx.cwd = None
        return None
    if name in ("[", "[[", "test", "echo", "printf") or name in READ_ONLY:
        return None
    if not ctx.protect and name not in SHELLS | POWERSHELLS | {"eval"}:
        return None  # only test blocking is active; nested shells may still hide a test run
    if re.match(r"^python(\d+(\.\d+)*)?w?$|^py$", name):
        return check_python(ctx, cmd, args, cmd.heredoc, cmd.heredoc_quoted, stdin_redirected, here_string)
    if name == "sed":
        if any(a.text in ("-i", "--in-place") or a.text.startswith(("-i", "--in-place")) for a in args):
            return check_targets(ctx, non_options(args)[1:], "sed -i edits files in place")
        scripts = [a.text for a in non_options(args)[:1]]
        if ctx.protect and any(re.search(r"(^|[;{}\n/])\s*[wW]\s|/[wWe]\b", s) for s in scripts):
            return "the sed script may write to a file (w command)"
        return None
    if name == "sort":
        for k, a in enumerate(args):
            if a.text == "-o" and k + 1 < len(args):
                return check_targets(ctx, [args[k + 1]], "sort -o")
            if a.text.startswith("--output="):
                status, detail = classify(ctx, a, text=a.text.split("=", 1)[1])
                if ctx.protect and status != "ok":
                    return "sort --output: " + detail
        return None
    if name == "uniq":
        files = non_options(args)
        return check_targets(ctx, files[1:2], "uniq writes its second file argument")
    if name in ("awk", "gawk", "mawk", "nawk"):
        if not ctx.protect:
            return None
        if any(a.text in ("-i", "-f") or a.text.startswith("--include") for a in args):
            return "awk with -i or -f cannot be checked"
        prog = non_options(args)[:1]
        if prog and (prog[0].expansion or re.search(r"system\s*\(|>|\|", prog[0].text)):
            return "the awk program may write files or run commands"
        return None
    if name == "find":
        if ctx.protect and any(a.text in ("-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint",
                                          "-fprint0", "-fprintf", "-fls") for a in args):
            return "find with -delete, -exec or -fprint can change or write files"
        return None
    if name == "tee":
        return check_targets(ctx, non_options(args), "tee writes to")
    if name == "dd":
        outs = [a for a in args if a.text.startswith("of=") or a.expansion]
        for a in outs:
            if a.expansion:
                return check_targets(ctx, [a], "dd")
            status, detail = classify(ctx, a, text=a.text[3:])
            if ctx.protect and status != "ok":
                return "dd of=: " + detail
        return None
    if name in WRITE_ALL:
        return check_targets(ctx, non_options(args), "'{}' changes".format(name))
    if name == "mv":
        files = non_options(args)
        if len(files) < 2:
            return check_targets(ctx, files, "mv moves")
        reason = check_targets(ctx, files[:-1], "mv moves")
        return reason or check_dest(ctx, files[-1], files[:-1], "mv")
    if name in COPY_LIKE:
        dest = None
        for k, a in enumerate(args):
            if a.text in ("-t", "--target-directory") and k + 1 < len(args):
                dest = args[k + 1]
            elif a.text.startswith("--target-directory="):
                return check_targets(ctx, [a], "{} target".format(name)) if a.expansion else None
        files = non_options(args)
        if dest is None:
            if len(files) < 2:
                return generic_args(ctx, name, args)
            dest, sources = files[-1], files[:-1]
        else:
            sources = files
        return check_dest(ctx, dest, sources, "'{}'".format(name))
    if name == "git":
        sub = next((a for a in args if not a.text.startswith("-")), None)
        if sub is None or sub.expansion:
            return None if sub is None else "the git subcommand contains a variable"
        if sub.text in GIT_TREE:
            if ctx.protect:
                return "'git {}' can change files in the working tree, including protected inputs".format(sub.text)
            return None
        if sub.text in GIT_READ:
            return None
        return generic_args(ctx, "git " + sub.text, args)
    if name in SHELLS:
        for k, a in enumerate(args):
            if a.text == "-c" or (a.text.startswith("-") and "c" in a.text[1:] and not a.text.startswith("--")):
                if k + 1 >= len(args):
                    return "{} -c without a command".format(name)
                inner = args[k + 1]
                if inner.expansion:
                    return "{} -c command contains a variable or substitution".format(name)
                return analyse_bash(ctx.copy(), inner.text, depth + 1)
        script_args = non_options(args)
        if not script_args:
            if cmd.heredoc is not None:
                if not cmd.heredoc_quoted and ("$" in cmd.heredoc or "`" in cmd.heredoc):
                    return "an unquoted heredoc may be changed by shell expansion"
                return analyse_bash(ctx.copy(), cmd.heredoc, depth + 1)
            if here_string is not None:
                return analyse_bash(ctx.copy(), here_string.text, depth + 1)
            if ctx.protect:
                return "commands read by {} from standard input cannot be checked".format(name)
            return None
        return generic_args(ctx, name, args)
    if name in POWERSHELLS:
        for k, a in enumerate(args):
            t = a.text.lower()
            if t in ("-command", "-c") and k + 1 < len(args):
                inner = " ".join(x.text for x in args[k + 1:])
                if any(x.expansion for x in args[k + 1:]):
                    return "the PowerShell command contains a variable or substitution"
                return analyse_powershell(ctx.copy(), inner, depth + 1)
            if t in ("-encodedcommand", "-enc", "-e", "-ec"):
                return "encoded PowerShell commands cannot be checked"
        return generic_args(ctx, name, args)
    if name == "eval":
        if any(a.expansion for a in args):
            return "eval of text containing a variable or substitution cannot be checked"
        return analyse_bash(ctx.copy(), " ".join(a.text for a in args), depth + 1)
    if name == "xargs":
        rest = [a for a in args if not a.text.startswith("-")]
        prog = os.path.basename(rest[0].text).lower() if rest else "echo"
        if prog in READ_ONLY or not ctx.protect:
            return None
        return "xargs passes unchecked arguments to '{}'".format(prog)
    if name in INLINE_INTERPRETERS:
        flags = INLINE_INTERPRETERS[name]
        if ctx.protect and any(a.text in flags or (name == "perl" and a.text.startswith("-i")) for a in args):
            return "inline {} code cannot be checked".format(name)
        return generic_args(ctx, name, args)
    if name == "certutil":
        if args and args[0].text.lower() in ("-hashfile", "/hashfile"):
            return None
        return generic_args(ctx, name, args)
    return generic_args(ctx, name, args)


# --------------------------------------------------------------------------- PowerShell

def _ps_targets(stmt_words, name):
    """Return (path-like words, has_path) for a write cmdlet."""
    targets, positional = [], []
    k = 1
    while k < len(stmt_words):
        w = stmt_words[k]
        t = w.text.lower()
        if not w.expansion and t.startswith("-") and len(t) > 1 and not re.match(r"^-\d", t):
            pname = t.split(":", 1)[0]
            if ":" in t:
                val = w.text.split(":", 1)[1]
                if pname in PS_PATH_PARAMS or pname == "-newname":
                    fake = type("W", (), {})()
                    fake.text, fake.raw, fake.expansion, fake.glob = val, w.raw, False, False
                    targets.append(fake)
                k += 1
                continue
            if pname in PS_SWITCHES:
                k += 1
                continue
            if k + 1 < len(stmt_words):
                if pname in PS_PATH_PARAMS or pname == "-newname":
                    targets.append(stmt_words[k + 1])
                k += 2
                continue
            k += 1
            continue
        positional.append(w)
        k += 1
    if name in ("copy-item", "move-item", "rename-item"):
        targets.extend(positional[:2])
    else:
        targets.extend(positional[:1])
    return targets


def analyse_powershell(ctx, code, depth=0):
    if depth > MAX_DEPTH:
        return "the command is nested too deeply to check"
    try:
        stmts = parse_powershell(code)
    except ParseError as e:
        return "the PowerShell command could not be parsed ({})".format(e)
    if not th.IS_WINDOWS:
        # PowerShell accepts "\" as a path separator on every platform, but Python on
        # Linux/macOS treats it as an ordinary filename character. Convert it so that
        # "input\results.csv" is recognised as the protected input/results.csv.
        # (PowerShell's escape character is the backtick, so "\" is never an escape.)
        for st in stmts:
            for w in st.words + [r.target for r in st.redirects]:
                w.text = w.text.replace("\\", "/")
    for st in stmts:
        reason = analyse_ps_statement(ctx, st, depth)
        if reason:
            return reason
    return None


def analyse_ps_statement(ctx, st, depth):
    for w in st.words + [r.target for r in st.redirects]:
        for sub in w.subs:
            reason = analyse_powershell(ctx.copy(), sub, depth + 1)
            if reason:
                return "inside a sub-expression: " + reason
    for r in st.redirects:
        reason = check_targets(ctx, [r.target], "output redirection")
        if reason:
            return reason
    if st.stop_parsing and ctx.protect:
        return "the --% stop-parsing token prevents checking the arguments"
    if not st.words:
        return None
    if ctx.protect:
        for w in st.words:
            if PS_WRITE_METHOD.search(w.raw):
                return "the .NET method call '{}' may change files".format(w.raw)
    first = st.words[0]
    if first.expansion:
        if ctx.protect or ctx.cfg.block_test_commands:
            return "the program name '{}' contains a variable or sub-expression".format(first.raw)
        return None
    test = test_match(ctx, st.words)
    if test:
        return "'{}' runs tests; test commands are blocked (block_test_commands)".format(test)
    name = first.text.lower()
    name = PS_ALIASES.get(name, name)
    base = os.path.basename(name.replace("\\", "/"))
    for ext in (".exe", ".cmd", ".bat"):
        if base.endswith(ext):
            base = base[: -len(ext)]
    args = st.words[1:]
    if name in ("set-location", "push-location"):
        pos = [a for a in args if not a.text.startswith("-")]
        if not pos or pos[-1].expansion:
            ctx.cwd = None
        else:
            ctx.cwd = th.to_abs(pos[-1].text, ctx.cwd)
        return None
    if name == "pop-location":
        ctx.cwd = None
        return None
    if name in PS_READ:
        return None
    if name in PS_WRITE:
        if not ctx.protect:
            return None
        targets = _ps_targets(st.words, name)
        if not targets:
            return "'{}' has no explicit path, so its target (for example from the pipeline) cannot be checked".format(first.text)
        if name == "rename-item" and len(targets) >= 2 and not targets[0].expansion:
            base_dir = os.path.dirname(th.to_abs(targets[0].text, ctx.cwd) or "")
            nn = targets[1]
            if not nn.expansion and base_dir:
                status, detail = classify(ctx, nn, text=os.path.join(base_dir, nn.text))
                if status != "ok":
                    return "Rename-Item new name: " + detail
        return check_targets(ctx, targets, "'{}' changes".format(first.text))
    if name == "invoke-expression":
        if any(a.expansion for a in args):
            return "Invoke-Expression of text containing a variable cannot be checked"
        return analyse_powershell(ctx.copy(), " ".join(a.text for a in args), depth + 1)
    if re.match(r"^python(\d+(\.\d+)*)?w?$|^py$", base):
        return check_python(ctx, None, args, None, False, False, None)
    if base in ("bash", "sh"):
        for k, a in enumerate(args):
            if a.text == "-c" and k + 1 < len(args):
                if args[k + 1].expansion:
                    return "bash -c command contains a variable"
                return analyse_bash(ctx.copy(), args[k + 1].text, depth + 1)
    if base in POWERSHELLS:
        for k, a in enumerate(args):
            t = a.text.lower()
            if t in ("-command", "-c") and k + 1 < len(args):
                if any(x.expansion for x in args[k + 1:]):
                    return "the PowerShell command contains a variable"
                return analyse_powershell(ctx.copy(), " ".join(x.text for x in args[k + 1:]), depth + 1)
            if t in ("-encodedcommand", "-enc", "-e", "-ec"):
                return "encoded PowerShell commands cannot be checked"
    if base in INLINE_INTERPRETERS and ctx.protect and any(a.text in INLINE_INTERPRETERS[base] for a in args):
        return "inline {} code cannot be checked".format(base)
    if base == "git":
        sub = next((a for a in args if not a.text.startswith("-")), None)
        if sub is not None and not sub.expansion and sub.text in GIT_TREE and ctx.protect:
            return "'git {}' can change files in the working tree, including protected inputs".format(sub.text)
        if sub is not None and not sub.expansion and sub.text in GIT_READ:
            return None
    if base in READ_ONLY and base not in ("echo",):
        return None
    if base == "certutil" and args and args[0].text.lower() in ("-hashfile", "/hashfile"):
        return None
    return generic_args(ctx, first.text, args)


# --------------------------------------------------------------------------- main

def main():
    try:
        hook_input = th.read_hook_input()
    except ValueError as e:
        th.pre_tool_deny("team-qa guard_bash could not read the hook input ({}); the command was "
                         "denied. {}".format(e, th.GUARDRAIL_NOTE))
        return
    root = th.project_root(hook_input)
    try:
        cfg = th.load_config(root)
    except th.ConfigError as e:
        th.pre_tool_deny("team-qa guard_bash: configuration error ({}). All shell commands are denied "
                         "until the configuration is fixed by the user. {}".format(e, th.GUARDRAIL_NOTE))
        return
    if cfg is None:
        return
    if not cfg.protection_configured and not cfg.block_test_commands:
        return
    tool_input = hook_input.get("tool_input") or {}
    command = tool_input.get("command")
    if not isinstance(command, str):
        th.pre_tool_deny("team-qa guard_bash: the command text is missing, so it was denied. "
                         + th.GUARDRAIL_NOTE)
        return
    cwd = os.path.realpath(hook_input.get("cwd") or root)
    ctx = Ctx(cfg, root, cwd)
    if hook_input.get("tool_name") == "PowerShell":
        reason = analyse_powershell(ctx, command)
    else:
        reason = analyse_bash(ctx, command)
    if reason:
        th.pre_tool_deny("team-qa guard_bash denied this command: {}. Protected paths: {}. "
                         "{}".format(reason, ", ".join(cfg.protected.patterns) or "none", th.GUARDRAIL_NOTE))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # fail closed
        th.pre_tool_deny("team-qa guard_bash failed ({}: {}); the command was denied. {}".format(
            type(e).__name__, e, th.GUARDRAIL_NOTE))
