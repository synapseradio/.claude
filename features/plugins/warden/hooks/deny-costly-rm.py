#!/usr/bin/env python3
"""PreToolUse hook for the Bash tool: refuse a recursive rm that reaches a costly folder.

It reads the hook's JSON envelope on stdin and prints a deny decision, or nothing. It knows the
common ways to write an rm; Claude Code's own permission check judges every command it lets by.
"""

import json
import os
import re
import sys

# Private-use characters stand for text an expansion leaves unknown: a value the command never
# sets, one it sets to something unreadable, and a wildcard that a loop already expanded.
UNSET, OPAQUE, WILDCARD = "\ue100", "\ue101", "\ue102"
# Quoting shifts a special character into the private-use area, which hides it from expansion.
QUOTE = {ord(c): 0xE000 + ord(c) for c in "*?[~"}
UNQUOTE = {shifted: plain for plain, shifted in QUOTE.items()}
SETTLED = dict.fromkeys(map(ord, "*?["), WILDCARD) | {ord(UNSET): OPAQUE}

NAME = r"[A-Za-z_]\w*"
ASSIGNMENT = re.compile(rf"({NAME})(?:\[[^]]*\])?(\+?)=(.*)", re.DOTALL)
PLAIN = re.compile(rf"\$({NAME}|[0-9@*#?$!-])()")
BRACED = re.compile(rf"\$\{{({NAME}|[0-9]+|[@*])(?:\[[^]]*\])?((?:[^{{}}]|\{{[^{{}}]*\}})*)\}}")
ARITHMETIC = re.compile(rf"\(\((?:\s*({NAME})\s*=)?.*?\)\)", re.DOTALL)
SKIPPED = re.compile(r"[ \t]+|\\\n|#.*")
REDIRECT = re.compile(r"\d*(&>>?|<<<|<<-?|[<>]&|>>|>\||<>|[<>])[ \t]*")
SEPARATOR = re.compile(r"&&|\|\||\|&|[;&|\n()]")
UNQUOTED = re.compile(r"'([^']*)'|\\(.?)|([^\s;&|()<>\\'\"$`]+)", re.DOTALL)
DOUBLE_QUOTED = re.compile(r'(?:[^"\\$`]|\\.)+', re.DOTALL)
BACKTICKS = re.compile(r"`((?:[^`\\]|\\.)*)`", re.DOTALL)

LEADERS = {"if", "while", "until", "then", "do", "else", "elif", "{", "!", "time"}
WRAPPERS = {"sudo", "env", "command", "builtin", "exec", "nohup", "nice", "timeout"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}

UNKNOWN = (
    "a folder the guard cannot tell, since the command never sets the variable or substitution "
    "it rests on"
)
EXACT_PATH = "Write out the exact path of the folder to delete in the command"
WORKTREE = "Remove a linked worktree with the tool that made it, such as git worktree remove"


class Refused(Exception):
    """A recursive rm reaches a costly folder."""

    def __init__(self, operand: str, reached: str, act: str = EXACT_PATH) -> None:
        super().__init__(
            f"This recursive rm names {operand}, which reaches {reached}. {act}, or ask the person "
            "at the terminal to run it if that target itself must go."
        )


class Places:
    """The folders an rm operand is compared against, as physical paths."""

    def __init__(self, home: str, tmpdir: str, system_temp: str) -> None:
        self.home, self.tmpdir = os.path.realpath(home), tmpdir
        self.temps = [os.path.realpath(folder) for folder in (system_temp, tmpdir) if folder]

    def beneath_temp(self, path: str) -> bool:
        return any(os.path.realpath(path).startswith(temp + "/") for temp in self.temps)

    def judge(self, operand: str, target: str, cwd: str) -> None:
        if not target.startswith(("/", UNSET, OPAQUE)):
            if not cwd:
                return
            target = f"{cwd.translate(QUOTE)}/{target}"
        target = re.sub("/+", "/", target)
        known, unset, rest = target.translate(UNQUOTE).partition(UNSET)
        if unset and (known[:1] != "/" or not self.beneath_temp(known) or "/../" in rest + "/"):
            raise Refused(operand, UNKNOWN)
        if unset or OPAQUE in target:
            return
        for wildcard in re.finditer(rf"[^/]*[*?\[{WILDCARD}]", target):
            folder = os.path.realpath(target[: wildcard.start()].translate(UNQUOTE))
            if folder in ("/", "/private", self.home, *self.temps):
                raise Refused(operand, f"every match directly inside {folder}")
        folder, name = os.path.split(known.rstrip("/"))
        if name in ("", ".", "..") or known.endswith("/"):
            self.judge_path(operand, os.path.realpath(known))
        self.judge_path(operand, os.path.join(os.path.realpath(folder), name))

    def judge_path(self, operand: str, path: str) -> None:
        parent, inside = os.path.dirname(path), path + "/"
        holds_temp = any((t + "/").startswith((inside, f"/private{inside}")) for t in self.temps)
        for costly, reached in (
            (path == "/", "/, the whole disk"),
            (holds_temp, f"{path}, which is or holds a whole temp folder"),
            (f"{self.home}/".startswith(inside), f"{path}, which is or holds the home directory"),
            (parent == self.home, f"{path}, directly inside the home directory"),
            (parent in ("/", "/private"), f"{path}, directly inside {parent}"),
        ):
            if costly:
                raise Refused(operand, reached)
        if os.path.isfile(f"{path}/.git") and not os.path.islink(path):
            raise Refused(operand, f"{path}, the root of a linked git worktree", WORKTREE)
        if os.path.isdir(f"{path}/.git") and not (os.path.islink(path) or self.beneath_temp(path)):
            raise Refused(operand, f"{path}, the root of a git repository", WORKTREE)


class Shell:
    """Follows command text in order, with the variables and directory each part leaves behind."""

    def __init__(self, places: Places, cwd: str) -> None:
        self.places, self.cwd = places, cwd
        self.variables: dict[str, list[str]] = {}

    def run(self, text: str, i: int = 0, closer: str = "") -> int:
        """Judge each part from i on, and return the index past the closer."""
        part, heredocs = [], []
        while i < len(text):
            if skipped := SKIPPED.match(text, i):
                i = skipped.end()
            elif arithmetic := ARITHMETIC.match(text, i):
                self.variables[arithmetic[1] or ""] = [OPAQUE]
                i = arithmetic.end()
            elif redirect := REDIRECT.match(text, i):
                i = self.word(text, redirect.end())[1]
                if redirect[1] in ("<<", "<<-"):
                    heredocs.append(re.sub(r"[\\'\"]", "", text[redirect.end() : i]))
            elif separator := SEPARATOR.match(text, i):
                self.finish(part)
                part, i = [], separator.end()
                if separator[0] == ")" and closer:
                    return i
                if separator[0] == "(":
                    i = self.subshell(text, i, ")")
                while separator[0] == "\n" and heredocs:
                    ending = re.compile(rf"^\t*{re.escape(heredocs.pop(0))}$", re.MULTILINE)
                    body = ending.search(text, i)
                    i = body.end() if body else len(text)
            else:
                values, end = self.word(text, i)
                operand = re.sub(r"[\\'\"]", "", text[i:end])
                part, i = part + [(operand, value) for value in values], end
        if closer:
            raise ValueError
        self.finish(part)
        return i

    def subshell(self, text: str, i: int = 0, closer: str = "") -> int:
        kept = dict(self.variables), self.cwd
        i = self.run(text, i, closer)
        self.variables, self.cwd = kept
        return i

    def word(self, text: str, i: int) -> tuple[list[str], int]:
        """Return each text the word at i may expand to, and the index past it."""
        values, quoted = [""], False
        while i < len(text) and (quoted or text[i] not in " \t\n;&|()<>"):
            more = [""]
            if text[i] == '"':
                quoted, i = not quoted, i + 1
            elif text[i] in "$`":
                more, i = self.expansion(text, i)
                more = [value.translate(QUOTE) for value in more] if quoted else more
            elif quoted:
                run = DOUBLE_QUOTED.match(text, i)
                more, i = [re.sub(r"\\([\\$`\"])", r"\1", run[0]).translate(QUOTE)], run.end()
            elif literal := UNQUOTED.match(text, i):
                hidden = literal[1] or (literal[2] or "").strip("\n")
                more, i = [literal[3] or hidden.translate(QUOTE)], literal.end()
            else:
                raise ValueError
            values = [a + b for a in values for b in more] if len(values) < 99 else [OPAQUE]
        if quoted:
            raise ValueError
        tilde = re.compile(rf"^({NAME}=)?~(?=/|$)")
        return [tilde.sub(lambda m: (m[1] or "") + self.places.home, value) for value in values], i

    def expansion(self, text: str, i: int) -> tuple[list[str], int]:
        if arithmetic := ARITHMETIC.match(text, i + 1):
            return [OPAQUE], arithmetic.end()
        if text.startswith("$(", i):
            return [UNSET], self.subshell(text, i + 2, ")")
        if backticks := BACKTICKS.match(text, i):
            self.subshell(backticks[1])
            return [UNSET], backticks.end()
        if parameter := PLAIN.match(text, i) or BRACED.match(text, i):
            return self.parameter(parameter[1], parameter[2]), parameter.end()
        return ([OPAQUE], text.index("}", i) + 1) if text.startswith("${", i) else (["$"], i + 1)

    def parameter(self, name: str, operation: str) -> list[str]:
        known = {"HOME": self.places.home, "TMPDIR": self.places.tmpdir, "PWD": self.cwd or OPAQUE}
        values = self.variables.get(name) or [known.get(name, UNSET)]
        if re.match(":?[-=]", operation):
            default = self.word(operation.lstrip(":")[1:], 0)[0]
            return [v for value in values for v in ([value] if value else default)]
        if re.fullmatch(r"%[^%*?\[$`]+", operation):
            return [value.removesuffix(operation[1:]) for value in values]
        if operation and not re.match(r":?\?", operation):
            return [OPAQUE if name in self.variables else UNSET]
        return values

    def finish(self, part: list[tuple[str, str]]) -> None:
        """Judge one simple command, or learn what it does to the parts after it."""
        words = [value.translate(UNQUOTE) for _, value in part]
        skipped = (w in LEADERS or ASSIGNMENT.match(w) for w in words)
        start = next((n for n, skip in enumerate(skipped) if not skip), len(words))
        if words[start:] and words[start] in WRAPPERS:
            wrapped = (n for n, w in enumerate(words) if os.path.basename(w) in {"rm", *SHELLS})
            start = next(wrapped, start)
        program = os.path.basename(words[start]) if words[start:] else ""
        args = words[start + 1 :]
        if program == "rm":
            options = [arg for arg in args if arg.startswith("-")]
            if any(re.match("--r|-[A-Za-z]*[rR]", option) for option in options):
                for operand, value in part[start + 1 :]:
                    if value and value not in options:
                        self.places.judge(operand, value, self.cwd)
        elif program in ("cd", "pushd", "popd"):
            targets = [arg for arg in args if not re.match("-.", arg)] or [self.places.home]
            target = os.path.join(self.cwd, targets[0])
            literal = re.fullmatch(rf"/[^*?\[{UNSET}{OPAQUE}{WILDCARD}]*", target)
            followed = literal and len(targets) == 1 and targets != ["-"] and program != "popd"
            self.cwd = os.path.realpath(target) if followed else ""
        elif program in SHELLS:
            for flag in [arg for arg in args[:-1] if re.fullmatch("-[a-z]*c", arg)][:1]:
                self.subshell(args[args.index(flag) + 1])
        elif program == "for" and args:
            listed = part[start + 3 :] or [("", OPAQUE)]
            self.variables[args[0]] = [v.translate(SETTLED).translate(UNQUOTE) for _, v in listed]
        elif program in ("", "export", "local", "declare", "typeset", "readonly"):
            fresh: dict[str, list[str]] = {}
            for name, plus, value in (m.groups() for m in map(ASSIGNMENT.match, words) if m):
                fresh.setdefault(name, []).append(OPAQUE if plus or UNSET in value else value)
            self.variables.update(fresh)
        elif program in ("read", "mapfile", "readarray"):
            self.variables.update({arg: [OPAQUE] for arg in args})


def main() -> None:
    """Judge the envelope on stdin; an argument stands in for the system's temp folder."""
    envelope = json.load(sys.stdin.buffer)
    home, tmpdir = os.environ.get("HOME", "/"), os.environ.get("TMPDIR", "")
    places = Places(home, tmpdir, "".join(sys.argv[1:]) or "/tmp")
    try:
        Shell(places, envelope.get("cwd") or "").run(envelope["tool_input"]["command"])
    except ValueError:
        return
    except Refused as refused:
        decision = {"hookEventName": "PreToolUse", "permissionDecision": "deny"}
        decision["permissionDecisionReason"] = str(refused)
        print(json.dumps({"hookSpecificOutput": decision}))


if __name__ == "__main__":
    main()
