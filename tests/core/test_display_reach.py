"""A label finds its keys in every entity table, whatever stands before it."""

import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import Engine

from incognito_sql.core.config import ColumnClass, Declaration, Entity
from incognito_sql.core.db import make_engine
from incognito_sql.core.display import MAX_IDS, DisplayIds, remember_forms
from incognito_sql.core.exec.run import Rows
from incognito_sql.core.sql.catalog import Catalog, reflect
from incognito_sql.core.tokens.crypto import Cipher
from incognito_sql.core.tokens.store import TokenStore

ID, OPEN = ColumnClass.IDENTIFIER, ColumnClass.OPEN
NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
DECL = Declaration(
    dsn_env="DSN",
    dialect="sqlite",
    columns={
        "crowd": {"id": OPEN, "mood": ID, "phone": ID, "full_name": ID},
        "staff": {"id": OPEN, "full_name": ID},
    },
    entities=[Entity(table="crowd", pk="id"), Entity(table="staff", pk="id")],
)


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    path = tmp_path / "p.db"
    con = sqlite3.connect(path)
    con.executescript(
        "CREATE TABLE crowd (id INTEGER PRIMARY KEY, mood GEOMETRY, phone BIGINT, full_name TEXT);"
        "CREATE TABLE staff (id INTEGER PRIMARY KEY, full_name TEXT);"
        "CREATE TABLE births (id INTEGER PRIMARY KEY, sex ENUM, born TIMESTAMP);"
        "INSERT INTO births VALUES (5, 'x', '1990-01-02T10:30:00');"
        "INSERT INTO staff VALUES (7, 'Ivan Petrov'), (8, 'Zq Lone');"
    )
    con.executemany(
        "INSERT INTO crowd VALUES (?, NULL, NULL, 'Ivan Petrov')", [(i,) for i in range(30)]
    )
    con.commit()
    con.close()
    eng = make_engine(f"sqlite:///{path}", "sqlite")
    yield eng
    eng.dispose()


@pytest.fixture
def store(tmp_path: Path) -> Iterator[TokenStore]:
    s = TokenStore(tmp_path / "t.db", Cipher(bytes(range(32))), "db:x", ttl_s=None)
    yield s
    s.close()


def test_a_full_table_does_not_end_the_search(engine: Engine, store: TokenStore) -> None:
    decl = DECL.model_copy(
        update={"columns": {**DECL.columns, "crowd": {"id": OPEN, "full_name": ID, "phone": ID}}}
    )
    catalog = Catalog(
        columns={
            "crowd": {"id": "INTEGER", "full_name": "TEXT", "phone": "BIGINT"},
            "staff": {"id": "INTEGER", "full_name": "TEXT"},
        }
    )
    found = DisplayIds(decl, catalog, store, engine).find("Ivan Petrov")
    assert found == {"crowd": list(range(MAX_IDS)), "staff": [7]}


def test_a_column_that_cannot_hold_the_value_does_not_end_the_search(
    engine: Engine, store: TokenStore
) -> None:
    ids = DisplayIds(DECL, reflect(engine, "sqlite"), store, engine)
    assert ids.find("Zq Lone") == {"staff": [8]}
    assert set(ids.find("Ivan Petrov")) == {"crowd", "staff"}


def test_a_moment_is_found_past_an_enumerated_column(engine: Engine, store: TokenStore) -> None:
    decl = DECL.model_copy(
        update={
            "columns": {"births": {"id": OPEN, "sex": ID, "born": ID}},
            "entities": [Entity(table="births", pk="id")],
        }
    )
    catalog = Catalog(columns={"births": {"id": "INTEGER", "sex": "ENUM", "born": "TIMESTAMP"}})
    assert DisplayIds(decl, catalog, store, engine).find("1990-01-02T10:30:00") == {"births": [5]}


def test_only_identifier_cells_reach_the_token_store(store: TokenStore) -> None:
    rows = Rows(columns=["name", "city"], rows=[("Ivan Petrov", "Zqtown")], truncated=False)
    remember_forms(rows, [ID, OPEN], store, NOW)
    # A stored value answers any spelling of itself; an unknown one only as written.
    assert store.variants_for_literal("IVAN PETROV") != ["IVAN PETROV"]
    assert store.variants_for_literal("ZQTOWN") == ["ZQTOWN"]
