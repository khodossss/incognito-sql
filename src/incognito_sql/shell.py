"""Commands printed for the operator to paste, quoted for the shell they type into.

On Windows that is PowerShell; elsewhere a POSIX shell. A path is quoted so that Git Bash on
Windows reads the same line; only a word that holds both an apostrophe and a character that
double quotes would change (``$``, a backtick, ``"``, ``!``, a doubled or a last backslash) keeps
the form of PowerShell alone.
"""

import os
import re
import shlex
from collections.abc import Iterable

WINDOWS = os.name == "nt"
_PLAIN = re.compile(r"[\w./:=-]+")  # a word PowerShell and bash pass on as typed
_QUOTES = frozenset(map(chr, (0x27, 0x2018, 0x2019, 0x201A, 0x201B)))  # each ends a '...'
# Inside "..." PowerShell or bash would read these as more than themselves.
_UNSAFE = re.compile(r'["$`!\u201c\u201d\u201e\r\n]|\\\\|\\$')


def powershell(word: str) -> str:
    """Return ``word`` as PowerShell reads it back: bare or quoted, for Git Bash too if it can."""
    if word != "--" and _PLAIN.fullmatch(word):  # a bare `--` is PowerShell's own token
        return word
    if not _QUOTES.isdisjoint(word) and not _UNSAFE.search(word):
        return f'"{word}"'  # bash knows no doubled apostrophe
    return literal(word)


def literal(word: str) -> str:
    """Return ``word`` as a PowerShell string: an expression, unlike an argument, needs quotes."""
    return "'" + "".join(c * 2 if c in _QUOTES else c for c in word) + "'"


def quote(word: str) -> str:
    """Return ``word`` quoted for the operator's shell."""
    return powershell(word) if WINDOWS else shlex.quote(word)


def join(words: Iterable[str]) -> str:
    """Return a command line of ``words`` for the operator's shell."""
    return " ".join(map(quote, words))
