"""Read-only probes of what this user could change: the policy, the log, their folders.

Nothing is written: POSIX is asked who owns a path and whether it may be written; on
Windows, where `os.access` looks at the read-only flag and not at the permissions, a
handle with the right is asked for and closed at once.
"""

import os
import stat
import sys
from collections.abc import Callable
from enum import Enum
from pathlib import Path

from incognito_sql.check.probes import Finding
from incognito_sql.check.windows import ACCESS_DENIED, windows_error

_LOCK = "leave write access only to the service's OS user and administrators"

# Windows access rights.
WRITE_DATA, APPEND = 0x2, 0x4  # of a folder, the first is "add a file"
DELETE_CHILD = 0x40
DELETE, WRITE_DAC, WRITE_OWNER = 0x10000, 0x40000, 0x80000
# `DELETE` last: only its handle can get in the way of another process's open, and the
# first right given ends the probe.
_FILE = (WRITE_DATA, APPEND, WRITE_DAC, WRITE_OWNER, DELETE)
_FOLDER = (WRITE_DATA, DELETE_CHILD, WRITE_DAC, WRITE_OWNER, DELETE)
_ABOVE = (DELETE_CHILD, WRITE_DAC, WRITE_OWNER, DELETE)  # adding a file there is harmless


class Kind(Enum):
    """What is probed: a file, the folder it is in, or a folder above that one."""

    FILE = "file"
    FOLDER = "folder"
    ABOVE = "above"


class Change(Enum):
    """Whether this user could change, replace or unlock a path."""

    POSSIBLE = "possible"
    REFUSED = "refused"
    UNKNOWN = "unknown"


def changeable(path: Path, kind: Kind) -> Change:
    """Tell whether this user could change ``path``, without changing it."""
    if sys.platform == "win32":
        return windows_change(path, kind)
    return posix_change(path, kind, os.geteuid())


def posix_change(path: Path, kind: Kind, uid: int) -> Change:
    """Judge by the owner, the sticky bit and the system's own answer (groups, ACLs)."""
    try:
        seen = path.stat()
    except PermissionError:  # a folder on the way this user cannot enter
        return Change.REFUSED
    except OSError:
        return Change.UNKNOWN
    if seen.st_uid == uid:  # the owner gives itself any permission
        return Change.POSSIBLE
    if kind is Kind.ABOVE and seen.st_mode & stat.S_ISVTX:  # /tmp: others' entries stay
        return Change.REFUSED
    writable = os.access(path, os.W_OK, effective_ids=os.access in os.supports_effective_ids)
    return Change.POSSIBLE if writable else Change.REFUSED


def windows_change(path: Path, kind: Kind) -> Change:
    """Judge by the rights Windows gives: any one of them leads to a change."""
    rights = {Kind.FILE: _FILE, Kind.FOLDER: _FOLDER, Kind.ABOVE: _ABOVE}[kind]
    if path.parent == path:  # a drive is not renamed
        rights = tuple(right for right in rights if right != DELETE)
    unknown = False
    for right in rights:
        error = windows_error(path, right)
        if error == 0:
            return Change.POSSIBLE
        unknown = unknown or error != ACCESS_DENIED
    return Change.UNKNOWN if unknown else Change.REFUSED


def change_findings(
    config: Path | None,
    env_file: Path | None,
    probe: Callable[[Path, Kind], Change] = changeable,
) -> list[Finding]:
    """Probe write access to the config, the secrets, the token store, the log, the folders.

    A file that is not there is said by the probe that reads it; the config, which no
    other probe opens, is said here.
    """
    files: list[tuple[str, Path]] = []
    if config is not None:
        files += [
            ("config (--config)", config),
            ("token store next to --config", config.parent / f"{config.stem}.tokens.db"),
            ("audit log next to --config", config.parent / f"{config.stem}.audit.jsonl"),
        ]
    if env_file is not None:
        files.append(("secrets file (--env-file)", env_file))
    found = []
    missing = set()
    for what, path in files:
        seen = probe(path, Kind.FILE)
        if seen is Change.UNKNOWN:
            missing.add(path)
        if seen is not Change.UNKNOWN or path == config:
            found.append(_finding(what, seen))
    # The folder of a path that is not there may be anyone's: a typo proves nothing.
    found += [
        _finding(f"folder of {name}, or one above it", _folders(file, probe))
        for name, file in (("--config", config), ("--env-file", env_file))
        if file is not None and file not in missing
    ]
    return found


def _finding(what: str, seen: Change) -> Finding:
    if seen is Change.UNKNOWN:
        text = f"write access to the {what} could not be probed"
        return Finding(text, hole=False, fix="check the path", unknown=True)
    return Finding(f"write access to the {what}", hole=seen is Change.POSSIBLE, fix=_LOCK)


def _folders(file: Path, probe: Callable[[Path, Kind], Change]) -> Change:
    """Probe every folder on the way to ``file``, as typed and with its links followed."""
    seen = {
        probe(folder, Kind.ABOVE if depth else Kind.FOLDER)
        for path in {file.absolute(), file.resolve()}
        for depth, folder in enumerate(path.parents)
    }
    for change in (Change.POSSIBLE, Change.UNKNOWN):
        if change in seen:
            return change
    return Change.REFUSED
