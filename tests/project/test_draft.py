"""draft_declaration over an existing declaration only lists contradictions: it changes nothing."""

import json
import sqlite3
from pathlib import Path

from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants
from incognito_sql.project import actions, dsn
from incognito_sql.project.live import Live
from incognito_sql.project.place import Place
from incognito_sql.project.tools import Tools

KEY = bytes(range(32))


def test_a_draft_over_a_declaration_leaves_the_project_s_dsn(tmp_path: Path) -> None:
    place = Place(tmp_path)
    grants = Grants(tmp_path / "home" / "allowed.json")
    other = address(dsn.of_file("sqlite", tmp_path / "other.db"))
    grants.add(KEY, place.config, actions.DEMO_DSN, other)
    live = Live(place, lambda n, f: dsn.find(n, f, {}, lambda _: None), lambda: KEY, grants)
    tools = Tools(place, live, "9.9.9", open_browser=lambda _: True)
    tools.create_demo()
    with sqlite3.connect(tmp_path / "other.db") as con:
        con.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)")
    con.close()
    env = place.env_file.read_text(encoding="utf-8")
    draft = json.loads(tools.draft("sqlite", dsn_env=actions.DEMO_DSN, database_file="other.db"))
    assert draft["written"] is False
    assert place.env_file.read_text(encoding="utf-8") == env
    answer = json.loads(tools.query("SELECT COUNT(*) AS n FROM customers", "c1"))
    assert answer["rows"] == [[4]], answer
    live.close()
