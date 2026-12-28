"""Whether this account is an administrator, or in a group that lets it become one."""

import csv
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from incognito_sql.check.probes import Finding

# Each lets a member read or change any file: by sudo, through a container's or a virtual
# machine's mounts, or by the disk itself.
_POSIX = ("sudo", "wheel", "admin", "docker", "lxd", "incus", "disk")
# By SID, since Windows translates the names. An administrator's shell without elevation
# still lists the group ("used for deny only"): one UAC consent away.
_WINDOWS = {"S-1-5-32-544": "Administrators", "S-1-5-32-551": "Backup Operators"}
_DOCKER = "docker-users"  # made by Docker Desktop: no fixed SID


def powers() -> list[str]:
    """Return what makes this account an administrator; raise OSError if it cannot be told."""
    return windows_powers(whoami()) if sys.platform == "win32" else posix_powers()


def posix_powers() -> list[str]:
    """Return root, or the groups of this account that lead to it."""
    if sys.platform == "win32":  # for the type checker
        raise OSError
    import grp  # noqa: PLC0415 -- POSIX only

    if os.geteuid() == 0:
        return ["root"]
    names = set()
    for gid in {os.getegid(), *os.getgroups()}:
        try:
            names.add(grp.getgrgid(gid).gr_name)
        except KeyError:  # a group with no name on this system
            continue
    return [name for name in _POSIX if name in names]


def whoami() -> str:
    """Return the groups of this account as Windows lists them; raise OSError if it fails."""
    tool = Path(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32", "whoami.exe")
    done = subprocess.run(  # noqa: S603 -- fixed command
        [str(tool), "/groups", "/fo", "csv", "/nh"], capture_output=True, check=False, timeout=30
    )
    if done.returncode != 0:
        msg = "whoami"
        raise OSError(msg)
    return done.stdout.decode("ascii", errors="replace")  # the SIDs are ASCII


def windows_powers(table: str) -> list[str]:
    """Read `whoami /groups /fo csv /nh`: name, type, SID, attributes."""
    found = []
    for row in csv.reader(table.splitlines()):
        name, sid = (row[0], row[2]) if len(row) > 2 else ("", "")  # noqa: PLR2004
        if sid in _WINDOWS:
            found.append(_WINDOWS[sid])
        elif name.rpartition("\\")[2].casefold() == _DOCKER:
            found.append(_DOCKER)
    return found


def account_finding(held: Callable[[], list[str]] = powers) -> Finding:
    """Probe this account's groups: an administrator reaches whatever the service holds."""
    what = "administrator rights of this account"
    try:
        names = held()
    except (OSError, subprocess.SubprocessError):
        fix = "look at its groups by hand"
        return Finding(f"{what} could not be probed", hole=False, fix=fix, unknown=True)
    if names:
        what += f" ({', '.join(names)})"
    return Finding(what, hole=bool(names), fix="run the agent under an account without them")
