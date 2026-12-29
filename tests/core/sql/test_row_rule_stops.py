"""Stops and refusals that keep a hidden row hidden: names in any case, conversions, windows."""

import sqlite3
from pathlib import Path

import duckdb
import pytest

from incognito_sql.core.config import ColumnClass, Declaration
from incognito_sql.core.config.row_rules import RowRule
from incognito_sql.core.db import make_engine
from incognito_sql.core.errors import Reason
from incognito_sql.core.sql.catalog import Catalog, reflect
from incognito_sql.core.sql.row_mask import unruled_readers

from .conftest import DECL, PolicyRun

DDL = [
    "CREATE TABLE People (ID INTEGER PRIMARY KEY, city TEXT)",
    "CREATE VIEW V_People AS SELECT * FROM People",
]
OPENED = {"id": ColumnClass.OPEN, "city": ColumnClass.OPEN}
CITY = RowRule(table="people", hide=["city"], where="id = 1")
DROPPED = RowRule(table="orders", hide="*", where="amount = 7")
WINDOW = (
    "SELECT x.id FROM (SELECT id, MAX(note) OVER (PARTITION BY id) AS w FROM orders) x"
    " WHERE x.w = {}"
)


def _reflected(dialect: str, path: Path) -> Catalog:
    con = sqlite3.connect(path) if dialect == "sqlite" else duckdb.connect(str(path))
    for statement in DDL:
        con.execute(statement)
    con.close()
    engine = make_engine(f"{dialect}:///{path.as_posix()}", dialect)
    try:
        return reflect(engine, dialect)
    finally:
        engine.dispose()


def _dropping(dialect: str, protection: str) -> Declaration:
    update = {"row_rules": [DROPPED], "dialect": dialect, "protection": protection}
    return DECL.model_copy(update=update)


@pytest.mark.parametrize("dialect", ["sqlite", "duckdb"])
def test_a_view_created_with_capitals_is_still_a_view(dialect: str, tmp_path: Path) -> None:
    catalog = _reflected(dialect, tmp_path / "w.db")
    columns = {"people": OPENED, "v_people": OPENED}
    decl = DECL.model_copy(update={"dialect": dialect, "columns": columns, "row_rules": [CITY]})
    assert unruled_readers(decl, catalog) == ["v_people"]  # it shows the city the rule hides


def test_a_key_created_with_capitals_is_still_the_key(tmp_path: Path) -> None:
    assert _reflected("sqlite", tmp_path / "w.db").keys == {"people": ("id",)}


def test_columns_with_and_without_a_dot_are_different_rules() -> None:
    columns = {"id": ColumnClass.OPEN, "i": ColumnClass.OPEN, "ı": ColumnClass.OPEN}  # noqa: RUF001
    rules = [
        RowRule(table="base", hide=["i"], where="id = 1"),
        RowRule(table="part", hide=["ı"], where="id = 1"),  # noqa: RUF001
    ]
    update = {"columns": {"base": columns, "part": columns}, "row_rules": rules}
    types = dict.fromkeys(columns, "TEXT")
    catalog = Catalog(columns={"base": types, "part": types}, parents={"part": frozenset({"base"})})
    assert unruled_readers(DECL.model_copy(update=update), catalog) == ["base", "part"]


@pytest.mark.parametrize("protection", ["strict", "balanced", "permissive"])
def test_text_met_with_a_computed_number_is_refused(policy: PolicyRun, protection: str) -> None:
    decl = _dropping("duckdb", protection)
    sql = "SELECT id FROM orders WHERE note = STRPOS(note, 'q')"
    assert policy(sql, "duckdb", decl=decl) == Reason.HIDDEN_ROWS


def test_text_met_with_a_computed_number_inside_exists_is_refused(policy: PolicyRun) -> None:
    sql = (
        "SELECT id FROM people p WHERE EXISTS"
        " (SELECT 1 FROM orders o WHERE o.note = STRPOS(o.note, 'q'))"
    )
    decl = DECL.model_copy(update={"dialect": "duckdb"})
    assert policy(sql, "duckdb", decl=decl) == Reason.FALLIBLE_SUBQUERY


@pytest.mark.parametrize("dialect", ["duckdb", "tsql"])
def test_the_value_of_a_window_is_text_whatever_its_key(policy: PolicyRun, dialect: str) -> None:
    decl = _dropping(dialect, "permissive")
    assert policy(WINDOW.format("1"), dialect, decl=decl) == Reason.HIDDEN_ROWS
    assert not isinstance(policy(WINDOW.format("'a'"), dialect, decl=decl), Reason)
