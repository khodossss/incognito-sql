"""The default log line: a query's shape with nothing its author typed, in every dialect."""

import re
from datetime import UTC, datetime

import pytest
from sqlglot import exp

from incognito_sql.core.audit_sql import logged_sql
from incognito_sql.core.config import AuditSql, Limits
from incognito_sql.core.sql.catalog import Catalog
from incognito_sql.core.sql.parse import parse
from incognito_sql.core.sql.policy import PolicyResult, enforce
from incognito_sql.core.sql.resolve import qualify_tree
from incognito_sql.core.tokens.store import TokenStore

from .conftest import DECL

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
CATALOG = Catalog(columns={"people": {"id": "INTEGER", "full_name": "TEXT", "city": "TEXT"}})
OPEN = DECL.model_copy(
    update={"protection": "permissive", "columns": {"people": {**DECL.columns["people"]}}}
)
OPEN.columns["people"]["city"] = OPEN.columns["people"]["id"]
DIALECTS = ["postgres", "sqlite", "mysql", "duckdb", "tsql"]
NAME = "Zqivan"
PHONE = "972501234567"
# Every place of a query where its author can type a name or a number.
PLACES = [
    "SELECT id FROM people WHERE city = 'Zqivan'",
    "SELECT id FROM people WHERE city LIKE '%Zqivan%' OR city IN ('Zqivan', 'b')",
    "SELECT id FROM people WHERE full_name = 'Zqivan'",
    "SELECT id FROM people WHERE full_name LIKE 'Zqivan%'",
    "SELECT 'Zqivan' AS x, 972501234567 AS y FROM people",
    "SELECT id AS Zqivan FROM people",
    "SELECT Zqivan.id FROM people AS Zqivan",
    "SELECT Zqivan.id FROM (SELECT id FROM people) AS Zqivan",
    "WITH Zqivan AS (SELECT id AS xZqivan FROM people) SELECT xZqivan FROM Zqivan",
    "SELECT id FROM people WHERE id = 972501234567 OR id = -972501234567 OR id > 972501234567.5",
    "SELECT CASE WHEN city = 'Zqivan' THEN 'Zqivan' ELSE 'Zqivan2' END FROM people",
    "SELECT COALESCE(city, 'Zqivan'), CAST('Zqivan' AS CHAR(10)) FROM people",
    "SELECT COUNT(*) AS n FROM people GROUP BY city HAVING COUNT(*) > 972501234567",
    "SELECT id FROM people UNION ALL SELECT id FROM people WHERE city = 'Zqivan'",
    "SELECT id FROM people WHERE city = 'tk_zqivanaaaaaaaaaa'",
]


def _passed(sql: str, dialect: str) -> tuple[exp.Expr, PolicyResult]:
    tree = qualify_tree(parse(sql, dialect, Limits()), CATALOG, dialect)
    return tree, enforce(tree, CATALOG, OPEN)


def _logged(
    sql: str,
    dialect: str = "postgres",
    store: TokenStore | None = None,
    mode: AuditSql = AuditSql.REDACTED,
) -> str | None:
    tree, policy = _passed(sql, dialect)
    before = tree.sql(dialect=dialect)
    out = logged_sql(mode, tree, policy, store, CATALOG, now=NOW, dialect=dialect)
    assert tree.sql(dialect=dialect) == before  # the query that runs is not touched
    return out


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize("sql", PLACES)
@pytest.mark.parametrize("spent", [True, False])
def test_nothing_typed_stays(store: TokenStore, sql: str, dialect: str, spent: bool) -> None:  # noqa: FBT001
    out = _logged(sql, dialect, store if spent else None)
    assert out is not None
    assert NAME.lower() not in out.lower()
    assert PHONE not in out
    assert not re.search(r"\d{3}", re.sub(r"tk_[a-z2-7]{16}", "", out))
    assert "people" in out


def test_the_shape_and_the_schema_stay() -> None:
    sql = "SELECT p.id, COUNT(*) AS n FROM people p WHERE p.city = 'Haifa' GROUP BY p.id LIMIT 5"
    assert _logged(sql) == (
        "SELECT alias_2.id AS id, COUNT(*) AS alias_1 FROM people AS alias_2 "
        "WHERE alias_2.city = '?' GROUP BY alias_2.id LIMIT ?"
    )


def test_tokens_stay_and_a_literal_of_an_identifier_becomes_one(store: TokenStore) -> None:
    known = store.tokenize("Zq One", NOW)
    sql = f"SELECT id FROM people WHERE full_name IN ('{known}', 'Zq Two')"  # noqa: S608
    out = _logged(sql, store=store)
    assert out is not None
    assert known in out
    assert store.tokenize("Zq Two", NOW) in out
    unspent = _logged(sql)
    assert unspent is not None
    assert known in unspent
    assert "'?'" in unspent


def test_an_alias_never_takes_the_name_of_a_column() -> None:
    catalog = Catalog(columns={"people": {**CATALOG.columns["people"], "alias_2": "TEXT"}})
    for sql, logged in (  # one alias first: a search that goes past a free name ends on it
        ("SELECT id AS x FROM people", "SELECT people.id AS alias_1 FROM people AS people"),
        (
            "SELECT id AS x, city AS y FROM people",
            "SELECT people.id AS alias_1, people.city AS alias_3 FROM people AS people",
        ),
    ):
        tree, policy = _passed(sql, "postgres")
        out = logged_sql(
            AuditSql.REDACTED, tree, policy, None, catalog, now=NOW, dialect="postgres"
        )
        assert out == logged


def test_what_is_not_known_to_be_safe_logs_no_sql() -> None:
    tree, policy = _passed("SELECT id FROM people", "postgres")
    for odd in (
        exp.Var(this=NAME),  # a node the allowlist does not hold
        exp.Column(this=NAME),  # a bare string where a node belongs
        exp.Anonymous(this=NAME, expressions=[]),  # a value outside its closed set
        exp.WindowSpec(kind="ROWS", start=NAME),
    ):
        clone = tree.copy()
        next(iter(clone.find_all(exp.Column))).replace(odd)
        out = logged_sql(
            AuditSql.REDACTED, clone, policy, None, CATALOG, now=NOW, dialect="postgres"
        )
        assert out is None, odd


def test_a_failure_to_write_the_sql_logs_none(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_: object, **__: object) -> str:
        raise ValueError(NAME)

    tree, policy = _passed("SELECT id FROM people", "postgres")
    monkeypatch.setattr(exp.Select, "sql", broken)
    assert (
        logged_sql(AuditSql.REDACTED, tree, policy, None, CATALOG, now=NOW, dialect="postgres")
        is None
    )


def test_the_other_choices(store: TokenStore) -> None:
    sql = "SELECT id AS n FROM people WHERE city = 'Zqivan' AND full_name = 'Zq Two'"
    assert _logged(sql, store=store, mode=AuditSql.NONE) is None
    full = _logged(sql, store=store, mode=AuditSql.FULL)
    assert full is not None
    assert NAME in full
    assert " AS n" in full
    assert "Zq Two" not in full  # a literal of an identifier is a token there too
