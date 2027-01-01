"""open_cards signs the human in only on cards this process serves, at their own port."""

import json
import os
import socket
from pathlib import Path

import pytest
import yaml

from incognito_sql.allow.grants import Grants
from incognito_sql.project import dsn, serve_cards
from incognito_sql.project.live import Live
from incognito_sql.project.place import FOLDER, Place
from incognito_sql.project.tools import Tools
from incognito_sql.serving import StartError
from incognito_sql.web.run import WebParts

KEY = bytes(range(32))


def _demo(root: Path) -> tuple[Tools, Live, list[str]]:
    place, opened = Place(root), list[str]()
    none = Grants(root / "none.json")  # the demo asks for no permission
    live = Live(place, lambda n, f: dsn.find(n, f, {}, lambda _: None), lambda: KEY, none)

    def browser(url: str) -> bool:
        opened.append(url)
        return True

    tools = Tools(place, live, "9.9.9", open_browser=browser)
    tools.create_demo()
    return tools, live, opened


def _port(root: Path) -> int:
    decl = yaml.safe_load((root / FOLDER / "config.yaml").read_text(encoding="utf-8"))
    return int(decl["web_port"])


def test_a_port_held_elsewhere_opens_nothing(tmp_path: Path) -> None:
    tools, live, opened = _demo(tmp_path)
    live.close()
    with socket.socket() as held:
        held.bind(("127.0.0.1", _port(tmp_path)))
        held.listen()
        answer = json.loads(tools.open_cards())
    assert answer["error"] == "not_set_up"
    assert "held by another program" in answer["hint"]
    assert opened == []
    live.close()


def test_a_port_freed_later_serves_the_cards_without_an_edit(tmp_path: Path) -> None:
    tools, live, opened = _demo(tmp_path)
    with socket.socket() as held:
        held.bind(("127.0.0.1", _port(tmp_path)))
        held.listen()
        assert json.loads(tools.status())["human_sees_more"] is False
    assert json.loads(tools.status())["human_sees_more"] is True
    assert json.loads(tools.open_cards())["opened"] is True
    assert opened[0].startswith(f"http://127.0.0.1:{_port(tmp_path)}/login/")
    live.close()


def test_cards_that_cannot_open_leave_the_gateway_working(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools, live, opened = _demo(tmp_path)

    def broken(*_: object) -> WebParts:
        msg = "cannot open the database (OperationalError)"
        raise StartError(msg)

    monkeypatch.setattr(serve_cards, "open_cards", broken)
    status = json.loads(tools.status())
    assert status["ready"] is True
    assert status["human_sees_more"] is False
    answer = json.loads(tools.query("SELECT COUNT(*) AS n FROM customers", "c1"))
    assert answer["rows"] == [[4]]
    refused = json.loads(tools.open_cards())
    assert refused["error"] == "not_set_up"
    assert "the cards cannot open: cannot open the database" in refused["hint"]
    assert opened == []
    live.close()


def test_the_link_takes_the_port_of_the_cards_it_signs_into(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Another call may reopen the setup between two reads of Live; the port must come
    # from the same look as the cards, never from a second one that finds none.
    tools, live, opened = _demo(tmp_path)
    monkeypatch.setattr(live, "served", lambda: None)
    assert json.loads(tools.open_cards())["opened"] is True
    assert opened[0].startswith(f"http://127.0.0.1:{_port(tmp_path)}/login/")
    live.close()


def test_cards_turned_off_are_named_as_off(tmp_path: Path) -> None:
    tools, live, opened = _demo(tmp_path)
    config = tmp_path / FOLDER / "config.yaml"
    stamp = config.stat().st_mtime_ns
    with config.open("a", encoding="utf-8") as out:
        out.write("web_enabled: false\n")
    os.utime(config, ns=(stamp + 10**9, stamp + 10**9))
    answer = json.loads(tools.open_cards())
    assert "web_enabled is false" in answer["hint"]
    assert "held by another program" not in answer["hint"]
    assert opened == []
    live.close()
