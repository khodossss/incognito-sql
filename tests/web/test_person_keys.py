"""A person card opens from its link whatever its key holds: a slash, dots, a dash."""

import re
import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime
from html import unescape
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from incognito_sql.core.budget import LiteralBudget
from incognito_sql.core.config import ColumnClass, Declaration, Entity
from incognito_sql.core.db import make_engine
from incognito_sql.core.tokens.crypto import Cipher
from incognito_sql.core.tokens.store import TokenStore
from incognito_sql.web.app import build_app
from incognito_sql.web.session import Sessions, cookie_name

PORT = 8766
OWNERS = {"A/1": "Wren Talloway", "..": "Pell Ostrander", "B-2": "Juno Farrimond"}
DECL = Declaration(
    dsn_env="DSN",
    dialect="sqlite",
    columns={"parcels": {"code": ColumnClass.OPEN, "owner": ColumnClass.IDENTIFIER}},
    entities=[Entity(table="parcels", pk="code")],
    web_port=PORT,
)


@pytest.fixture
def web(tmp_path: Path) -> Iterator[tuple[TestClient, TokenStore, dict[str, str]]]:
    db = tmp_path / "parcels.db"
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE parcels (code TEXT PRIMARY KEY, owner TEXT)")
        con.executemany("INSERT INTO parcels VALUES (?, ?)", OWNERS.items())
    con.close()
    cipher, tokens = Cipher(bytes(range(32))), tmp_path / "field.tokens.db"
    store = TokenStore(tokens, cipher, "db:test", ttl_s=60)
    sessions = Sessions(tokens, cipher)
    budget = LiteralBudget(tokens, cipher, DECL.limits)
    engine = make_engine(f"sqlite:///{db}", "sqlite")
    cookie = {"cookie": f"{cookie_name(PORT)}={sessions.exchange(sessions.issue_code())}"}
    app = build_app(DECL, store, engine, sessions, budget)
    with TestClient(app, base_url=f"http://127.0.0.1:{PORT}", follow_redirects=False) as client:
        yield client, store, cookie
    for opened in (store, sessions, budget):
        opened.close()
    engine.dispose()


@pytest.mark.parametrize("key", list(OWNERS))
def test_the_link_of_a_value_card_opens_its_person(
    web: tuple[TestClient, TokenStore, dict[str, str]], key: str
) -> None:
    client, store, cookie = web
    token = store.tokenize(OWNERS[key], datetime.now(UTC))
    value = client.get(f"/v/{token}", headers=cookie)
    [href] = re.findall(r'href="([^"]+)"', value.text)
    person = client.get(unescape(href), headers=cookie)
    assert person.status_code == 200, href
    assert OWNERS[key] in person.text


def test_a_key_with_a_slash_opens_as_the_model_writes_it(
    web: tuple[TestClient, TokenStore, dict[str, str]],
) -> None:
    client, _, cookie = web
    assert OWNERS["A/1"] in client.get("/p/parcels/A/1", headers=cookie).text
    assert client.get("/p/parcels/A/1/..", headers=cookie).status_code == 404
