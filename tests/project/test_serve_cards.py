"""ServedCards: the cards beside one open gateway, served when they can be, or why not."""

import socket
from pathlib import Path

import httpx2
import pytest

from incognito_sql.core.config import Declaration, load_declaration
from incognito_sql.project import actions, serve_cards
from incognito_sql.project.place import Place
from incognito_sql.project.serve_cards import ServedCards
from incognito_sql.web.run import WebParts

KEY = bytes(range(32))


def _parts(root: Path, extra: str = "") -> tuple[Path, Declaration, str, bytes]:
    place = Place(root)
    config = actions.create_demo(place, actions.free_port(place))
    with config.open("a", encoding="utf-8") as out:
        out.write(extra)
    return config, load_declaration(config), f"sqlite:///{place.demo.resolve().as_posix()}", KEY


def _cards(root: Path, extra: str = "") -> ServedCards:
    return ServedCards(*_parts(root, extra))


def test_free_port_serves_the_cards_until_stopped(tmp_path: Path) -> None:
    cards = ServedCards.started(*_parts(tmp_path))
    assert cards.parts is not None
    port = cards.port()
    assert port == cards.decl.web_port
    host = {"host": f"127.0.0.1:{port}"}
    assert httpx2.get(f"http://127.0.0.1:{port}/", headers=host).status_code == 401
    cards.stop()


def test_a_held_port_is_tried_again(tmp_path: Path) -> None:
    cards = _cards(tmp_path)
    with socket.socket() as held:
        held.bind(("127.0.0.1", cards.decl.web_port))
        held.listen()
        cards.serve()
        assert cards.parts is None
        assert "is held by another program" in str(cards.port())
    cards.serve()
    assert cards.parts is not None
    cards.stop()


def test_cards_turned_off_are_never_served(tmp_path: Path) -> None:
    cards = _cards(tmp_path, "web_enabled: false\n")
    cards.serve()
    assert cards.parts is None
    assert "web_enabled is false" in cards.unserved()


def test_cards_that_cannot_open_say_why_in_one_safe_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cards = _cards(tmp_path)

    def broken(*_: object) -> WebParts:
        msg = "driver text naming sqlite:///secret.db"
        raise RuntimeError(msg)

    monkeypatch.setattr(serve_cards, "open_cards", broken)
    cards.serve()
    assert cards.parts is None
    assert cards.unserved() == "the cards cannot open: cannot open the database (RuntimeError)"
    monkeypatch.undo()
    cards.serve()  # the port was given back: a later call serves them
    assert cards.parts is not None
    assert cards.problem is None
    cards.stop()


def test_stop_without_a_server_does_nothing(tmp_path: Path) -> None:
    cards = _cards(tmp_path, "web_enabled: false\n")
    cards.stop()
    assert cards.web is None
