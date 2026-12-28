"""Keys and inherited tables outside SQLite, and SQLite tables with unusual names."""

from pathlib import Path
from types import MappingProxyType

import pytest
import sqlalchemy as sa

from incognito_sql.core.sql import catalog as catalog_module
from incognito_sql.core.sql.catalog import reflect


def _engine(path: Path, *ddl: str) -> sa.Engine:
    engine = sa.create_engine(f"sqlite:///{path / 'o.db'}")
    with engine.begin() as con:
        for line in ddl:
            con.exec_driver_sql(line)
    return engine


def test_a_declared_key_outside_sqlite_holds_no_null(tmp_path: Path) -> None:
    # The inspector is what every other DBMS is read through; SQLite stands in for one.
    engine = _engine(
        tmp_path,
        "CREATE TABLE people (id INT PRIMARY KEY, x TEXT)",
        "CREATE TABLE pair (a INT, b INT, PRIMARY KEY (b, a))",
        "CREATE TABLE nokey (x TEXT)",
    )
    catalog = reflect(engine, "mysql")
    engine.dispose()
    assert catalog.keys == {"people": ("id",), "pair": ("b", "a")}
    assert catalog.null_free == {"people", "pair"}


def test_a_child_table_is_tied_to_the_parents_in_reach(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = _engine(
        tmp_path,
        "CREATE TABLE base (id INT)",
        "CREATE TABLE other (id INT)",
        "CREATE TABLE part (id INT)",
        "CREATE TABLE links (child TEXT, parent TEXT)",
        "INSERT INTO links VALUES ('part', 'base'), ('part', 'other'),"
        " ('part', 'unseen'), ('unseen', 'base')",
    )
    monkeypatch.setattr(catalog_module, "_PG_PARENTS", sa.text("SELECT child, parent FROM links"))
    found = reflect(engine, "postgres").parents
    assert found == MappingProxyType({"part": frozenset({"base", "other"})})
    assert reflect(engine, "mysql").parents == {}
    engine.dispose()


def test_a_key_is_found_under_any_table_name(tmp_path: Path) -> None:
    engine = _engine(
        tmp_path,
        'CREATE TABLE "order" (id INT NOT NULL PRIMARY KEY)',
        'CREATE TABLE "zq orders" (id INTEGER PRIMARY KEY)',
    )
    catalog = reflect(engine, "sqlite")
    engine.dispose()
    assert catalog.keys == {"order": ("id",), "zq orders": ("id",)}
    assert catalog.null_free == {"order", "zq orders"}
