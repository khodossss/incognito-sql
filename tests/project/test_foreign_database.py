"""A database the human did not allow stays shut, whichever way the agent names it."""

import json
import os
import sqlite3
from functools import partial
from pathlib import Path

import pytest

from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants
from incognito_sql.project import actions, dsn
from incognito_sql.project.live import Live
from incognito_sql.project.place import Place
from incognito_sql.project.tools import Tools

KEY = bytes(range(32))
CANARY = "Zqcanary"
OPEN = (
    "dialect: sqlite\nweb_enabled: false\n"
    "columns:\n  payroll:\n    id: open\n    note: open\nentities: []\n"
)
ASKED = ("SELECT note FROM payroll", "SELECT COUNT(*) AS n FROM payroll")


@pytest.fixture
def payroll(tmp_path: Path) -> str:
    """Return the DSN of another project's database."""
    db = tmp_path / "elsewhere" / "payroll.db"
    db.parent.mkdir()
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE payroll (id INTEGER PRIMARY KEY, note TEXT)")
        con.execute("INSERT INTO payroll (note) VALUES (?)", (f"{CANARY} salary",))
    con.close()
    return f"sqlite:///{db.as_posix()}"


def _grants(root: Path) -> Grants:
    return Grants(root.parent / "home" / "allowed.json")


def _tools(root: Path, environ: dict[str, str]) -> tuple[Tools, Live, Place]:
    root.mkdir(exist_ok=True)
    place, grants = Place(root), _grants(root)
    live = Live(place, lambda n, f: dsn.find(n, f, environ, lambda _: None), lambda: KEY, grants)
    return Tools(place, live, "9.9.9", open_browser=lambda _: True), live, place


def _shut(tools: Tools) -> None:
    said = "".join([*(tools.query(sql, "c1") for sql in ASKED), tools.describe(), tools.status()])
    assert CANARY not in said
    assert '"rows"' not in said
    assert '"ready": true' not in said


def test_a_draft_of_another_variable_shows_no_schema(tmp_path: Path, payroll: str) -> None:
    tools, live, place = _tools(tmp_path / "shop", {"PAYROLL_DSN": payroll})
    said = tools.draft("sqlite", dsn_env="PAYROLL_DSN")
    # On Linux and macOS the human's command also names a file after the agent's own variable.
    named = said.replace("PAYROLL_DSN", "").replace("/payroll_dsn.env", "")
    assert "payroll" not in named
    assert not place.config.exists()
    live.close()


def test_a_draft_of_another_file_shows_no_schema(tmp_path: Path, payroll: str) -> None:
    tools, live, place = _tools(tmp_path / "shop", {})
    said = tools.draft("sqlite", database_file=payroll.removeprefix("sqlite:///"))
    assert "note" not in said
    assert not place.config.exists()
    live.close()


def test_a_working_project_does_not_follow_an_edited_name(tmp_path: Path, payroll: str) -> None:
    tools, live, place = _tools(tmp_path / "shop", {"PAYROLL_DSN": payroll})
    tools.create_demo()
    assert "rows" in json.loads(tools.query("SELECT COUNT(*) AS n FROM customers", "c1"))
    place.config.write_text(f"dsn_env: PAYROLL_DSN\n{OPEN}", encoding="utf-8")
    _shut(tools)
    live.close()


def test_a_working_project_does_not_follow_an_edited_address(tmp_path: Path, payroll: str) -> None:
    tools, live, place = _tools(tmp_path / "shop", {})
    tools.create_demo()
    dsn.keep(place.env_file, actions.DEMO_DSN, payroll)
    place.config.write_text(f"dsn_env: {actions.DEMO_DSN}\n{OPEN}", encoding="utf-8")
    _shut(tools)
    live.close()


def test_the_answers_do_not_tell_whether_a_variable_is_set(tmp_path: Path, payroll: str) -> None:
    said: list[list[str]] = []
    for environ in ({}, {"PAYROLL_DSN": payroll}):
        tools, live, place = _tools(tmp_path / "shop", environ)
        draft = tools.draft("sqlite", dsn_env="PAYROLL_DSN")
        place.prepare()
        place.config.write_text(f"dsn_env: PAYROLL_DSN\n{OPEN}", encoding="utf-8")
        said.append([draft, tools.status(), tools.query(ASKED[0], "c1"), tools.describe()])
        live.close()
        place.config.unlink()
    assert said[0] == said[1]


def test_the_human_s_permission_opens_it_and_revoke_shuts_an_open_server(
    tmp_path: Path, payroll: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools, live, place = _tools(tmp_path / "shop", {"PAYROLL_DSN": payroll})
    grants = _grants(place.root)
    grants.add(KEY, place.config, "PAYROLL_DSN", address(payroll))
    assert "payroll" in tools.draft("sqlite", dsn_env="PAYROLL_DSN")
    place.config.write_text(f"dsn_env: PAYROLL_DSN\n{OPEN}", encoding="utf-8")
    assert CANARY in tools.query(ASKED[0], "c1")  # so the refusals above have teeth
    gateway = live.gateway()
    closed: list[bool] = []
    monkeypatch.setattr(gateway, "close", lambda: closed.append(True))
    assert grants.revoke(place.config, "PAYROLL_DSN")
    _shut(tools)
    assert closed == [True]  # and the cards with it: a signed-in human reads it no more
    monkeypatch.undo()
    gateway.close()
    live.close()


def test_a_missing_key_does_not_tell_whether_a_variable_is_set(
    tmp_path: Path, payroll: str
) -> None:
    def no_key() -> bytes:
        msg = "no usable OS keyring"
        raise RuntimeError(msg)

    said = set[str]()
    root = tmp_path / "shop"
    root.mkdir()
    for environ in ({}, {"PAYROLL_DSN": payroll}):
        find = partial(dsn.find, environ=environ, user=lambda _: None)
        live = Live(Place(root), find, no_key, _grants(root))
        said.add(Tools(Place(root), live, None).draft("sqlite", dsn_env="PAYROLL_DSN"))
    assert said == {'{"error": "no usable OS keyring"}'}


def test_a_network_path_is_refused_untouched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools, live, _ = _tools(tmp_path / "shop", {})
    touched: list[str] = []
    real = os.stat

    def stat(path: object, *args: object, **kwargs: object) -> os.stat_result:
        if "fileserver" in str(path):
            touched.append(str(path))
        return real(path, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "stat", stat)
    said = tools.draft("sqlite", database_file="//fileserver.test/share/hr.db")
    assert '"not_allowed"' in said
    assert touched == []
    live.close()
