"""A query refused by either check logs no SQL: what its literals meet is not settled yet."""

import json
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from incognito_sql.cli import open_gateway
from incognito_sql.core.config import load_declaration
from incognito_sql.core.pipeline import Gateway
from incognito_sql.wiring import audit_path

NAME = "Zq Canary"
CONFIG = """
dsn_env: UNUSED
dialect: sqlite
protection: permissive
columns:
  clients: {id: open, name: identifier, city: open}
  products: {id: open, name: open, client_id: open}
entities:
  - {table: clients, pk: id}
"""
JOIN = "FROM clients c JOIN products p ON p.client_id = c.id"
# `name` comes twice: from an identifier behind the star and from an open column.
TWICE = [f"SELECT c.*, p.name {JOIN}", f"SELECT p.name, c.* {JOIN}"]
USES = [
    "x.name = '{}'",
    "x.name IN ('{}', 'q')",
    "x.name LIKE '%{}%'",
    "x.name < '{}'",
    "x.name <> '{}'",
]


@pytest.fixture
def config(tmp_path: Path) -> Path:
    path = tmp_path / "shop.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


@pytest.fixture
def shop(tmp_path: Path, config: Path) -> Iterator[Gateway]:
    """Clients and products: `name` is an identifier in one table and open in the other."""
    db = tmp_path / "shop.db"
    con = sqlite3.connect(db)
    con.executescript(
        """
        CREATE TABLE clients (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
        INSERT INTO clients VALUES (1, 'Zq Canary', 'Haifa');
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, client_id INTEGER);
        INSERT INTO products VALUES (1, 'Lamp', 1);
        """
    )
    con.close()
    gw = open_gateway(config, load_declaration(config), f"sqlite:///{db}", bytes(range(32)))
    yield gw
    gw.close()


def _refused(shop: Gateway, config: Path, sql: str) -> dict[str, object]:
    """Send a query that must be refused; return its audit line, checked for the name."""
    answer = shop.query(sql, "c1")
    assert "error" in answer, answer
    log = audit_path(config).read_text(encoding="utf-8")
    assert NAME not in log
    line: dict[str, object] = json.loads(log.splitlines()[-1])
    assert line["reason"] == answer["error"]
    return line


@pytest.mark.parametrize("use", USES)
@pytest.mark.parametrize("inner", TWICE)
@pytest.mark.parametrize("form", ["SELECT x.id FROM ({}) x", "WITH x AS ({}) SELECT x.id FROM x"])
def test_a_name_that_comes_twice_logs_no_sql(
    shop: Gateway, config: Path, form: str, inner: str, use: str
) -> None:
    sql = f"{form.format(inner)} WHERE {use.format(NAME)}"
    line = _refused(shop, config, sql)
    assert (line["reason"], line["sql_tokenized"]) == ("ambiguous_column", None)
    assert line["tables"] == ["clients", "products"]  # what it touched is still told


def test_a_refusal_before_the_second_check_logs_no_sql_either(shop: Gateway, config: Path) -> None:
    # The first check passes it, `NAME` meets an open column, and the token is unknown.
    sql = f"SELECT id FROM clients WHERE city = '{NAME}' AND name = 'tk_aaaaaaaaaaaaaaaa'"  # noqa: S608
    line = _refused(shop, config, sql)
    assert (line["reason"], line["sql_tokenized"]) == ("invalid_token", None)


def test_an_answered_query_still_logs_its_sql_with_a_token(shop: Gateway, config: Path) -> None:
    assert "rows" in shop.query("SELECT id FROM clients WHERE name = 'Zq Canary'", "c1")
    log = audit_path(config).read_text(encoding="utf-8")
    assert NAME not in log
    assert "clients.name = 'tk_" in json.loads(log)["sql_tokenized"]
