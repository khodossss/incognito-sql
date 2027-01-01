"""The check of the built archives: an extra, missing or changed file is found."""

import io
import tarfile
import zipfile
from pathlib import Path

import pytest

from tests.support.packages import MADE, PAPERS, check, main

TRACKED = ["src/incognito_sql/__init__.py", "src/incognito_sql/data.sql", "docs/setup.md"]


@pytest.fixture
def root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for path in [*TRACKED, *PAPERS, "pyproject.toml"]:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(path.encode())
    return root


def build(root: Path, *, wheel: dict[str, bytes], sdist: dict[str, bytes]) -> Path:
    """Build both archives as they should be, with the given files put over them."""
    dist = root.parent / "dist"
    dist.mkdir()
    package = {p: p.encode() for p in TRACKED if p.startswith("src/")}
    info = "incognito_sql-1.0.dist-info"
    whole = {p.removeprefix("src/"): data for p, data in package.items()}
    whole |= {f"{info}/licenses/{p}": p.encode() for p in ("LICENSE", "NOTICE")}
    whole |= {f"{info}/{p}": b"made" for p in MADE}
    with zipfile.ZipFile(dist / "incognito_sql-1.0-py3-none-any.whl", "w") as out:
        for name, data in (whole | wheel).items():
            out.writestr(name, data)
    source = package | {p: p.encode() for p in (*PAPERS, "pyproject.toml")} | {"PKG-INFO": b"made"}
    with tarfile.open(dist / "incognito_sql-1.0.tar.gz", "w:gz") as tar:
        for name, data in (source | sdist).items():
            member = tarfile.TarInfo(f"incognito_sql-1.0/{name}")
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))
    return dist


def test_the_package_and_its_papers_pass(root: Path) -> None:
    assert check(build(root, wheel={}, sdist={}), root, TRACKED) == []


def test_a_file_that_is_no_part_of_the_package_is_found(root: Path) -> None:
    dist = build(root, wheel={"notes/plan.md": b"x"}, sdist={"docs/setup.md": b"x"})
    assert check(dist, root, TRACKED) == [
        "notes/plan.md: must not be there",
        "incognito_sql-1.0/docs/setup.md: must not be there",
    ]


def test_a_changed_and_a_missing_file_are_found(root: Path) -> None:
    dist = build(root, wheel={"incognito_sql/data.sql": b"other"}, sdist={})
    tracked = [*TRACKED, "src/incognito_sql/new.py"]
    (root / "src/incognito_sql/new.py").write_bytes(b"new")
    assert check(dist, root, tracked) == [
        "incognito_sql/new.py: is missing",
        "incognito_sql/data.sql: differs from src/incognito_sql/data.sql",
        "incognito_sql-1.0/src/incognito_sql/new.py: is missing",
    ]


def test_two_builds_in_one_folder_are_refused(root: Path) -> None:
    dist = build(root, wheel={}, sdist={})
    (dist / "incognito_sql-0.9.tar.gz").write_bytes(b"")
    assert check(dist, root, TRACKED) == [f"{dist}: expected one wheel and one source archive"]


def test_the_command_takes_one_folder(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err
