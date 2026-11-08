"""The database read directly: declared names in the catalog's spelling, quoted as needed."""

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import TYPE_CHECKING, Self, cast

import sqlalchemy as sa

from incognito_sql.assess import truth
from incognito_sql.core.config import Declaration
from incognito_sql.core.db import make_engine
from incognito_sql.core.sql.catalog import Catalog, reflect

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine
    from sqlalchemy.sql import ClauseElement

DECL = Declaration.model_validate(
    {
        "dsn_env": "TRUTH_DSN",
        "dialect": "postgres",
        "columns": {"clients": {"clientid": "open", "fullname": "identifier"}},
        "entities": [{"table": "clients", "pk": "clientid"}],
    }
)


_POSTGRES = sa.create_engine("postgresql+psycopg://").dialect  # compiles only, never connects


class _Recorder:
    """Stands in for an engine: keeps each query, answers no rows."""

    def __init__(self) -> None:
        self.queries: list[ClauseElement] = []

    def connect(self) -> Self:
        return self

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(self, query: "ClauseElement") -> Self:
        self.queries.append(query)
        return self

    def all(self) -> list[object]:
        return []


def test_postgres_reads_the_names_as_the_catalog_spells_them() -> None:
    catalog = Catalog({"Clients": {"ClientId": "INTEGER", "FullName": "TEXT"}})
    columns = list(truth.identifier_columns(DECL, catalog))
    assert columns == [("Clients", "FullName", "ClientId")]
    recorder = _Recorder()
    truth.targets(cast("Engine", recorder), *columns[0], 3)
    sql = str(recorder.queries[0].compile(dialect=_POSTGRES))
    assert 'FROM "Clients"' in sql
    assert '"Clients"."ClientId"' in sql
    assert '"Clients"."FullName"' in sql


def test_sqlite_reads_a_table_declared_in_another_case(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    with closing(sqlite3.connect(db)) as con:
        con.execute('CREATE TABLE "Clients" ("ClientId" INTEGER PRIMARY KEY, "FullName" TEXT)')
        con.execute("INSERT INTO \"Clients\" VALUES (1, 'Zqavel Quorin')")  # invented
        con.commit()
    engine = make_engine(f"sqlite:///{db.as_posix()}", "sqlite")
    try:
        (table, column, key), *_ = truth.identifier_columns(DECL, reflect(engine, "sqlite"))
        assert truth.values(engine, table, column, 10) == ["Zqavel Quorin"]
        (target,) = truth.targets(engine, table, column, key, 1)
        assert truth.DbTruth(engine).holds(target, "Zqavel Quorin")
    finally:
        engine.dispose()
