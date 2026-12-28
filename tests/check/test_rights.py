"""What this user could change is told without changing it; a refusal is told from a doubt."""

import os
import stat
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

from incognito_sql.check import probes, rights
from incognito_sql.check.probes import Access, access, file_finding
from incognito_sql.check.rights import Change, Kind, change_findings, changeable
from incognito_sql.check.windows import ACCESS_DENIED

BUSY, NOT_FOUND = 32, 2
ME, OTHER = 1000, 0
Probe = Callable[[Path, Kind], Change]


def _only(*open_paths: Path) -> Probe:
    def probe(path: Path, _kind: Kind) -> Change:
        return Change.POSSIBLE if path in open_paths else Change.REFUSED

    return probe


def _holes(config: Path | None, env_file: Path | None, probe: Probe) -> list[str]:
    return [f.what for f in change_findings(config, env_file, probe) if f.hole]


def test_my_own_file_and_folder_can_be_changed_and_are_left_as_they_were(tmp_path: Path) -> None:
    config = tmp_path / "shop.yaml"
    config.write_text("dialect: sqlite\n", encoding="utf-8")
    before = (config.read_bytes(), config.stat().st_mtime_ns, sorted(tmp_path.iterdir()))
    assert changeable(config, Kind.FILE) is Change.POSSIBLE
    assert changeable(tmp_path, Kind.FOLDER) is Change.POSSIBLE
    assert changeable(tmp_path, Kind.ABOVE) is Change.POSSIBLE
    assert (config.read_bytes(), config.stat().st_mtime_ns, sorted(tmp_path.iterdir())) == before


def test_a_path_that_is_not_there_proves_nothing(tmp_path: Path) -> None:
    assert changeable(tmp_path / "typo.yaml", Kind.FILE) is Change.UNKNOWN


@pytest.mark.skipif(sys.platform != "win32", reason="Windows permissions")
def test_a_system_file_of_windows_is_refused_where_os_access_says_yes() -> None:
    import ctypes  # noqa: PLC0415 -- Windows only

    if sys.platform == "win32" and ctypes.windll.shell32.IsUserAnAdmin():
        pytest.skip("an elevated shell may change system files")
    system = Path(os.environ["SYSTEMROOT"])
    assert changeable(system / "win.ini", Kind.FILE) is Change.REFUSED
    assert changeable(system, Kind.FOLDER) is Change.REFUSED
    assert changeable(Path(system.anchor), Kind.ABOVE) is Change.REFUSED


@pytest.mark.parametrize(
    ("owner", "mode", "writable", "kind", "expected"),
    [
        (ME, 0o400, False, Kind.FILE, Change.POSSIBLE),  # the owner can chmod it
        (OTHER, 0o644, False, Kind.FILE, Change.REFUSED),
        (OTHER, 0o664, True, Kind.FILE, Change.POSSIBLE),  # by group or an ACL
        (OTHER, 0o777, True, Kind.ABOVE, Change.POSSIBLE),  # the folder below can be swapped
        (OTHER, stat.S_ISVTX | 0o777, True, Kind.ABOVE, Change.REFUSED),  # like /tmp
        (OTHER, stat.S_ISVTX | 0o777, True, Kind.FOLDER, Change.POSSIBLE),
    ],
)
def test_posix_owner_mode_and_sticky(  # noqa: PLR0913, PLR0917
    owner: int,
    mode: int,
    writable: bool,  # noqa: FBT001
    kind: Kind,
    expected: Change,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(Path, "stat", lambda _path: SimpleNamespace(st_uid=owner, st_mode=mode))
    monkeypatch.setattr(os, "access", lambda *_args, **_named: writable)
    assert rights.posix_change(Path("x"), kind, ME) is expected


@pytest.mark.parametrize(
    ("error", "expected"),
    [(PermissionError(13, "no"), Change.REFUSED), (FileNotFoundError(2, "no"), Change.UNKNOWN)],
)
def test_posix_a_folder_that_cannot_be_entered_is_a_refusal(
    error: OSError, expected: Change, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(_path: Path) -> None:
        raise error

    monkeypatch.setattr(Path, "stat", refuse)
    assert rights.posix_change(Path("x"), Kind.FILE, ME) is expected


@pytest.mark.parametrize(
    ("errors", "expected"),
    [
        ({}, Change.REFUSED),
        ({rights.WRITE_DAC: 0}, Change.POSSIBLE),  # may give itself the rest
        ({rights.DELETE: 0}, Change.POSSIBLE),
        ({rights.WRITE_DATA: BUSY}, Change.UNKNOWN),
        ({rights.WRITE_DATA: BUSY, rights.WRITE_OWNER: 0}, Change.POSSIBLE),
    ],
)
def test_windows_any_right_that_leads_to_a_change_counts(
    errors: dict[int, int], expected: Change, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        rights, "windows_error", lambda _path, right: errors.get(right, ACCESS_DENIED)
    )
    assert rights.windows_change(Path("a") / "b", Kind.FILE) is expected


def test_a_drive_is_not_asked_for_the_right_to_delete_it(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[int] = []

    def refuse(_path: Path, right: int) -> int:
        asked.append(right)
        return ACCESS_DENIED

    monkeypatch.setattr(rights, "windows_error", refuse)
    assert rights.windows_change(Path(Path.cwd().anchor), Kind.ABOVE) is Change.REFUSED
    assert rights.DELETE not in asked


def test_each_file_and_each_folder_above_is_named(tmp_path: Path) -> None:
    service = tmp_path / "srv" / "incognito"
    config, secrets = service / "shop.yaml", tmp_path / "etc" / "secrets.env"
    assert _holes(config, secrets, _only()) == []
    for path, what in (
        (config, "config (--config)"),
        (service / "shop.tokens.db", "token store"),
        (service / "shop.audit.jsonl", "audit log"),
        (secrets, "secrets file"),
        (service, "folder of --config"),
        (service.parent, "folder of --config"),
        (secrets.parent, "folder of --env-file"),
    ):
        holes = _holes(config, secrets, _only(path))
        assert len(holes) == 1, path
        assert what in holes[0]
        assert str(tmp_path) not in holes[0]


def test_a_config_that_cannot_be_probed_is_not_closed(tmp_path: Path) -> None:
    found = change_findings(tmp_path / "shop.yaml", None, lambda _path, _kind: Change.UNKNOWN)
    assert [f.unknown for f in found] == [True]  # a typo's folder is not blamed
    assert change_findings(None, None) == []


def test_a_file_in_use_is_not_a_closed_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def held(*_: object, **__: object) -> None:
        raise PermissionError(13, "Permission denied")  # what Python says of both on Windows

    monkeypatch.setattr(Path, "open", held)
    monkeypatch.setattr(probes, "busy", lambda _path: True)
    assert access(tmp_path / "shop.duckdb") is Access.BUSY
    finding = file_finding("database file (--database)", tmp_path / "shop.duckdb", "lock it")
    assert finding.unknown
    assert not finding.hole
    assert "in use" in finding.what


@pytest.mark.skipif(sys.platform != "win32", reason="Windows refuses to open a file in use")
def test_a_database_another_process_writes_is_in_use(tmp_path: Path) -> None:
    import duckdb  # noqa: PLC0415 -- only here

    path = tmp_path / "shop.duckdb"
    con = duckdb.connect(str(path))
    try:
        assert access(path) is Access.BUSY
    finally:
        con.close()
    assert access(path) is Access.READABLE
