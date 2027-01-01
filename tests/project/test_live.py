"""Live opens the project's parts for the setup as it was read, and reopens on a change."""

import json
import os
import sqlite3
from pathlib import Path

from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants
from incognito_sql.project import actions, dsn
from incognito_sql.project.live import Live
from incognito_sql.project.place import Place
from incognito_sql.project.tools import Tools

KEY = bytes(range(32))
DECL = (
    "dsn_env: CLINIC_DSN\ndialect: sqlite\nweb_enabled: false\n"
    "columns:\n  patients:\n    id: open\n    full_name: identifier\n    city: quasi\n"
    "entities:\n  - table: patients\n    pk: id\n"
)


def _clinic(root: Path) -> dict[str, str]:
    db = root / "clinic.db"
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE patients (id INTEGER PRIMARY KEY, full_name TEXT, city TEXT)")
        con.execute("INSERT INTO patients VALUES (1, 'Halvi Elsby', 'Brindle')")
    con.close()
    place = Place(root)
    place.prepare()
    place.config.write_text(DECL, encoding="utf-8")
    return {"CLINIC_DSN": f"sqlite:///{db.as_posix()}"}


def _allowed(place: Place, environ: dict[str, str]) -> Grants:
    """Return the permissions of a human who allowed this project its own database."""
    grants = Grants(place.root / "home" / "allowed.json")
    grants.add(KEY, place.config, "CLINIC_DSN", address(environ["CLINIC_DSN"]))
    return grants


def test_a_save_while_the_setup_is_read_is_taken_by_the_next_call(tmp_path: Path) -> None:
    environ = _clinic(tmp_path)
    place = Place(tmp_path)
    saved: list[bool] = []

    def find(name: str, env_file: Path) -> dsn.Found | None:
        # The human saves after the declaration was read and before the stamp is taken.
        if not saved:
            saved.append(True)
            stamp = place.config.stat().st_mtime_ns
            place.config.write_text(DECL.replace("city: quasi", "city: identifier"), "utf-8")
            os.utime(place.config, ns=(stamp + 10**9, stamp + 10**9))
        return dsn.find(name, env_file, environ, lambda _: None)

    live = Live(place, find, lambda: KEY, _allowed(place, environ))
    tools = Tools(place, live, "9.9.9", open_browser=lambda _: True)
    assert "Brindle" in tools.query("SELECT city FROM patients", "c1")  # read before the save
    again = tools.query("SELECT city FROM patients", "c1")
    assert "Brindle" not in again, json.loads(again)
    live.close()


def test_status_speaks_of_the_setup_it_opened(tmp_path: Path) -> None:
    environ = _clinic(tmp_path)
    place = Place(tmp_path)
    decl = DECL.replace("web_enabled: false", f"web_port: {actions.free_port(place)}")
    place.config.write_text(decl, encoding="utf-8")
    calls: list[str] = []

    def find(name: str, env_file: Path) -> dsn.Found | None:
        calls.append(name)
        if len(calls) == 1:  # status has read the declaration; the human saves before it opens
            opened = decl.replace("full_name: identifier", "full_name: open")
            place.config.write_text(opened, encoding="utf-8")
        return dsn.find(name, env_file, environ, lambda _: None)

    live = Live(place, find, lambda: KEY, _allowed(place, environ))
    status = json.loads(Tools(place, live, "9.9.9", open_browser=lambda _: True).status())
    assert status["ready"] is True
    assert status["human_sees_more"] is False  # the open setup has no identifier column
    live.close()
