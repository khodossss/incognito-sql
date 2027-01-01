"""A permission holds for one project, one name, one database, and only as it was signed."""

import json
import os
import sqlite3
import sys
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

from incognito_sql.allow import grants as grants_module
from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants, allowed
from incognito_sql.demo import holds_only_the_demo, write_shop
from incognito_sql.project.dsn import of_file
from incognito_sql.project.place import FOLDER, Place

KEY = bytes(range(32))
SHOP, HR = "mysql+pymysql://u:p@db/shop", "mysql+pymysql://u:p@db/hr"


def link(place: Path, target: Path) -> None:
    """Make ``place`` lead to a folder: a junction on Windows, which any account may make."""
    if sys.platform == "win32":
        import _winapi  # noqa: PLC0415 -- Windows only

        _winapi.CreateJunction(str(target), str(place))
    else:
        place.symlink_to(target, target_is_directory=True)


@pytest.fixture
def grants(tmp_path: Path) -> Grants:
    return Grants(tmp_path / "home" / "allowed.json")


def _may(grants: Grants, config: Path, name: str = "SHOP_DSN", dsn: str = SHOP) -> bool:
    return allowed(grants, KEY, config, name, "mysql", dsn) is not None


def test_it_binds_the_project_the_name_and_the_address(grants: Grants, tmp_path: Path) -> None:
    config = tmp_path / "shop.yaml"
    grants.add(KEY, config, "SHOP_DSN", address(SHOP))
    assert _may(grants, config)
    assert _may(grants, config, dsn=SHOP.replace(":p@", ":rotated@"))
    assert not _may(grants, config, dsn=HR)
    assert not _may(grants, config, name="HR_DSN")
    assert not _may(grants, tmp_path / "other.yaml")
    assert not allowed(grants, KEY, config, "SHOP_DSN", "sqlite", SHOP)  # declared as another
    assert not allowed(grants, bytes(32), config, "SHOP_DSN", "mysql", SHOP)


def test_an_edited_copied_or_damaged_record_allows_nothing(grants: Grants, tmp_path: Path) -> None:
    config, other = tmp_path / "shop.yaml", tmp_path / "other.yaml"
    grants.add(KEY, config, "SHOP_DSN", address(SHOP))
    data = json.loads(grants.path.read_text("utf-8"))
    [entry] = data["allowed"]
    entry["config"] = os.path.normcase(other)
    grants.path.write_text(json.dumps(data), "utf-8")
    assert not _may(grants, other)
    for text in ("", "[]", '{"allowed": 1}', '{"allowed": [1, {"signature": "\u0131"}]}'):
        grants.path.write_text(text, "utf-8")
        assert not _may(grants, config)


def test_a_new_permission_replaces_the_old_and_revoke_takes_it(
    grants: Grants, tmp_path: Path
) -> None:
    config = tmp_path / "shop.yaml"
    grants.add(KEY, config, "SHOP_DSN", address(SHOP))
    grants.add(KEY, tmp_path / "other.yaml", "SHOP_DSN", address(SHOP))
    grants.add(KEY, config, "SHOP_DSN", address(HR))
    assert not _may(grants, config)  # the first address went with the second word
    assert grants.revoke(config, "SHOP_DSN")
    assert not _may(grants, config, dsn=HR)
    assert not grants.revoke(config, "SHOP_DSN")
    assert _may(grants, tmp_path / "other.yaml")  # another project keeps its own
    assert [p.name for p in grants.path.parent.iterdir()] == ["allowed.json"]


def test_a_linked_folder_does_not_pass_for_another_project(grants: Grants, tmp_path: Path) -> None:
    mine, theirs = Place(tmp_path / "mine"), Place(tmp_path / "theirs")
    mine.root.mkdir()
    theirs.prepare()
    link(mine.root / FOLDER, theirs.folder)
    grants.add(KEY, theirs.config, "SHOP_DSN", address(SHOP))
    assert _may(grants, theirs.config)
    assert not _may(grants, mine.config)


def test_a_link_put_in_later_needs_a_new_permission(grants: Grants, tmp_path: Path) -> None:
    config, data = tmp_path / "shop.yaml", tmp_path / "data"
    data.mkdir()
    for folder in (data, tmp_path / "private"):
        folder.mkdir(exist_ok=True)
        (folder / "x.db").write_bytes(b"")
    dsn = f"sqlite:///{(data / 'x.db').as_posix()}"
    grants.add(KEY, config, "SHOP_DSN", address(dsn))
    assert allowed(grants, KEY, config, "SHOP_DSN", "sqlite", dsn)
    opens = allowed(grants, KEY, config, "SHOP_DSN", "sqlite", dsn)
    assert opens == address(dsn).opens  # the server opens what was checked, not the text given
    (data / "x.db").unlink()
    data.rmdir()
    link(data, tmp_path / "private")
    assert not allowed(grants, KEY, config, "SHOP_DSN", "sqlite", dsn)
    assert any("leads to:" in line and "private" in line for line in address(dsn).shown)


def test_the_demo_is_looked_for_in_the_file_that_would_open(
    grants: Grants, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[Path] = []
    monkeypatch.setattr(grants_module, "holds_only_the_demo", seen.append)
    (tmp_path / "Real").mkdir()
    link(tmp_path / "Link", tmp_path / "Real")
    dsn = f"sqlite:///{(tmp_path / 'Link' / 'X.db').as_posix()}"
    assert allowed(grants, KEY, tmp_path / "shop.yaml", "SHOP_DSN", "sqlite", dsn) is None
    # In its own case: a Windows folder can be marked to tell `x.db` from `X.db`.
    assert [str(p) for p in seen] == [str((tmp_path / "Real").resolve() / "X.db")]


def test_a_file_named_with_a_percent_sign_is_that_file(tmp_path: Path) -> None:
    file = tmp_path / "a%20b.db"
    assert Path(make_url(address(of_file("sqlite", file)).opens).database or "").name == file.name


def test_only_the_invented_shop_needs_no_permission(grants: Grants, tmp_path: Path) -> None:
    config, shop = tmp_path / "shop.yaml", tmp_path / "any name.db"
    write_shop(shop)
    dsn = f"sqlite:///{shop.as_posix()}"
    assert allowed(grants, KEY, config, "X_DSN", "sqlite", dsn)
    assert not allowed(grants, KEY, config, "X_DSN", "tsql", f"{dsn}?uri=true")
    with sqlite3.connect(shop) as con:
        con.execute("CREATE TABLE payroll (note TEXT)")
    con.close()
    assert not allowed(grants, KEY, config, "X_DSN", "sqlite", dsn)


@pytest.mark.parametrize("change", ["DELETE FROM orders", "UPDATE customers SET city = 'x'"])
def test_a_changed_shop_is_no_demo(tmp_path: Path, change: str) -> None:
    shop = tmp_path / "shop.db"
    write_shop(shop)
    assert holds_only_the_demo(shop)
    with sqlite3.connect(shop) as con:
        con.execute(change)
    con.close()
    assert not holds_only_the_demo(shop)
    shop.write_bytes(b"no database at all, only text of some length")
    assert not holds_only_the_demo(shop)
    assert not holds_only_the_demo(tmp_path / "none.db")
