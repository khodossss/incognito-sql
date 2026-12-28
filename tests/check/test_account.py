"""An account that is, or can become, an administrator reaches whatever the service holds."""

import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

from incognito_sql.check import account
from incognito_sql.check.account import account_finding, powers

HEAD = '"Everyone","Well-known group","S-1-1-0","Mandatory group, Enabled by default"\r\n'
# A translated Windows, in a shell without elevation.
DENY_ONLY = '"VORDEFINIERT\\Administratoren","Alias","S-1-5-32-544","Group used for deny only"\r\n'
DOCKER = '"PC\\docker-users","Alias","S-1-5-21-1-2-3-1001","Mandatory group"\r\n'


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        (HEAD, []),
        (HEAD + DENY_ONLY, ["Administrators"]),
        (HEAD + DOCKER, ["docker-users"]),
        ("\r\nnot a table\r\n", []),
    ],
)
def test_windows_groups_are_read_by_sid(table: str, expected: list[str]) -> None:
    assert account.windows_powers(table) == expected


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX groups")
def test_posix_root_and_groups(monkeypatch: pytest.MonkeyPatch) -> None:
    import grp  # noqa: PLC0415 -- POSIX only

    names = {5: "docker", 6: "staff"}

    def named(gid: int) -> SimpleNamespace:
        return SimpleNamespace(gr_name=names[gid])  # KeyError: a group with no name

    monkeypatch.setattr(grp, "getgrgid", named)
    monkeypatch.setattr(os, "getegid", lambda: 6)
    monkeypatch.setattr(os, "getgroups", lambda: [5, 7])
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    assert powers() == ["docker"]
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    assert powers() == ["root"]


def test_this_account_can_be_probed() -> None:
    assert not account_finding().unknown


def test_powers_are_a_hole_and_none_are_not() -> None:
    found = account_finding(lambda: ["sudo", "docker"])
    assert found.hole
    assert "sudo, docker" in found.what
    assert not account_finding(list).hole


@pytest.mark.parametrize("error", [OSError("x"), subprocess.TimeoutExpired("whoami", 30)])
def test_groups_that_cannot_be_told_prove_nothing(error: Exception) -> None:
    def broken() -> list[str]:
        raise error

    found = account_finding(broken)
    assert found.unknown
    assert not found.hole


def test_a_failing_whoami_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def failed(*_: object, **__: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=1, stdout=b"")

    monkeypatch.setattr(subprocess, "run", failed)
    with pytest.raises(OSError, match="whoami"):
        account.whoami()
