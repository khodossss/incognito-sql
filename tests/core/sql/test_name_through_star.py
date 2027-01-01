"""A name traced through a derived table or a star, and what each check refuses by itself."""

import pytest

from incognito_sql.core.config import ColumnClass, Declaration, Entity
from incognito_sql.core.errors import Reason, Rejection
from incognito_sql.core.sql.catalog import Catalog
from incognito_sql.core.sql.recheck import recheck

from .conftest import CATALOG, DECL, DIALECTS, PolicyRun, PrepareRun, summary

WIDE = DECL.model_copy(update={"protection": "permissive"})
# A column may really be called "*": the star beside it is still no column.
ODD = Catalog(
    columns={"odd": {"id": "INTEGER", "*": "TEXT"}, "sums": {"id": "INTEGER", "*": "INTEGER"}}
)
ODD_DECL = Declaration(
    dsn_env="DB_DSN",
    dialect="postgres",
    columns={
        "odd": {"id": ColumnClass.OPEN, "*": ColumnClass.IDENTIFIER},
        "sums": {"id": ColumnClass.OPEN, "*": ColumnClass.OPEN},
    },
    entities=[Entity(table="odd", pk="id")],
    protection="strict",
)


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize(
    "inner",
    [
        "SELECT full_name FROM people",
        "SELECT full_name FROM people UNION SELECT customer_name FROM orders",
    ],
)
def test_sorting_by_an_alias_the_derived_table_does_not_have(
    policy: PolicyRun, prepare_sql: PrepareRun, dialect: str, inner: str
) -> None:
    sql = f"SELECT q.full_name AS z FROM ({inner}) q ORDER BY z"  # noqa: S608
    assert policy(sql, dialect) is Reason.PII_OPERATION
    assert "ORDER BY" in prepare_sql(sql, dialect, WIDE).sql


def test_a_column_really_called_star_is_found_behind_a_star(policy: PolicyRun) -> None:
    named = 'SELECT q."*" FROM (SELECT * FROM odd) q'
    assert summary(policy(named, "postgres", decl=ODD_DECL, catalog=ODD)) == ([0], 0, 0)
    summed = 'SELECT SUM(q."*") AS n FROM (SELECT * FROM sums) q'
    assert summary(policy(summed, "postgres", decl=ODD_DECL, catalog=ODD)) == ([], 0, 0)


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_column_really_called_star_keeps_its_type_behind_a_star(
    policy: PolicyRun, dialect: str
) -> None:
    catalog = Catalog(columns={**CATALOG.columns, **ODD.columns})
    columns = {**DECL.columns, **ODD_DECL.columns}
    decl = DECL.model_copy(update={"dialect": dialect, "columns": columns})
    star = "`*`" if dialect == "mysql" else '"*"'
    sql = f"SELECT q.id FROM (SELECT * FROM odd) q JOIN people p ON q.{star} = p.full_name"  # noqa: S608
    assert summary(policy(sql, dialect, decl=decl, catalog=catalog)) == ([], 0, 0)


def test_an_alias_star_takes_no_name_a_star_brings(policy: PolicyRun) -> None:
    named = 'SELECT CAST(COUNT(*) AS TEXT) AS "*" FROM (SELECT * FROM orders) q'
    assert summary(policy(named, "postgres")) == ([], 0, 0)


@pytest.mark.parametrize("sign", ["<", ">=", "<>"])
def test_a_probe_takes_a_placeholder_only_of_the_server(policy: PolicyRun, sign: str) -> None:
    sql = f"SELECT id FROM people WHERE full_name {sign} :x"  # noqa: S608
    assert policy(sql, "postgres", nodes=False, decl=WIDE) is Reason.PII_OPERATION


@pytest.mark.parametrize("pattern", ["people.city", "people.phone", "LOWER(people.city)"])
def test_the_second_check_refuses_a_pattern_out_of_a_column_by_itself(pattern: str) -> None:
    sql = f"SELECT people.id AS id FROM people WHERE people.full_name LIKE {pattern}"  # noqa: S608
    with pytest.raises(Rejection) as info:
        recheck(sql, {}, CATALOG, WIDE)
    assert info.value.reason is Reason.PII_OPERATION


@pytest.mark.parametrize("dialect", ["postgres", "sqlite", "mysql", "duckdb", "tsql"])
def test_distinct_over_the_star_of_one_table(policy: PolicyRun, dialect: str) -> None:
    catalog = Catalog(columns={"nums": {"id": "INTEGER", "qty": "INTEGER"}})
    columns = {"nums": {"id": ColumnClass.OPEN, "qty": ColumnClass.OPEN}}
    decl = ODD_DECL.model_copy(update={"dialect": dialect, "columns": columns, "entities": []})
    found = policy("SELECT DISTINCT n.* FROM nums n", dialect, decl=decl, catalog=catalog)
    assert summary(found) == ([], 0, 0)


def test_a_backslash_in_a_mysql_name_makes_it_no_other_name(policy: PolicyRun) -> None:
    odd = {"n": "INTEGER", "\\city": "TEXT"}
    catalog = Catalog(columns={"people": CATALOG.columns["people"], "odd": odd})
    sql = "SELECT city FROM people JOIN odd ON odd.n = people.id"
    columns = {"people": DECL.columns["people"], "odd": {"n": ColumnClass.OPEN}}
    decl = DECL.model_copy(update={"dialect": "mysql", "columns": columns})
    assert summary(policy(sql, "mysql", decl=decl, catalog=catalog)) == ([], 0, 0)


def test_a_first_check_on_mysql_sees_a_name_with_a_backslash_twice(policy: PolicyRun) -> None:
    columns = {"one": {"a\\b": "TEXT", "a\\\\b": "TEXT"}, "two": {"a\\b": "TEXT"}}
    opened = {t: dict.fromkeys(names, ColumnClass.OPEN) for t, names in columns.items()}
    decl = ODD_DECL.model_copy(update={"dialect": "mysql", "columns": opened, "entities": []})
    sql = "SELECT COUNT(`a\\b`) AS c FROM one, two"
    found = policy(sql, "mysql", decl=decl, catalog=Catalog(columns=columns))
    assert found is Reason.AMBIGUOUS_COLUMN
