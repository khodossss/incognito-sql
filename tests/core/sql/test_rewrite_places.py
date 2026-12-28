"""The regenerated SQL keeps every name, cut, literal and origin where the query put it."""

import pytest

from incognito_sql.core.config import ColumnClass
from incognito_sql.core.sql.catalog import Catalog

from .conftest import CATALOG, DECL, DIALECTS, PrepareRun

ORDERS = ("orders.id", "orders.customer_name", "orders.note", "orders.amount")


def test_a_nested_offset_of_sql_server_stays(prepare_sql: PrepareRun) -> None:
    sql = "SELECT id FROM (SELECT id FROM orders ORDER BY id OFFSET 2 ROWS) t"
    out = prepare_sql(sql, "tsql").sql
    assert "ORDER BY id, NEWID() OFFSET 2 ROWS" in out
    assert "OFFSET 0" not in out


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_name_made_from_a_value_is_replaced_after_a_plain_one(
    prepare_sql: PrepareRun, dialect: str
) -> None:
    sql = "SELECT city AS town, CAST(id AS TEXT), 'abc' AS abc FROM people"
    out = prepare_sql(sql, dialect).sql
    assert "people.city AS town, CAST(people.id AS TEXT) AS _col_1, :p0 AS abc" in out


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_window_does_not_hide_the_column_after_it(prepare_sql: PrepareRun, dialect: str) -> None:
    permissive = DECL.model_copy(update={"protection": "permissive"})
    sql = "SELECT COALESCE(COUNT(*) OVER (PARTITION BY id), COALESCE(city, 'x')) FROM people"
    assert prepare_sql(sql, dialect, permissive).output_classes == [ColumnClass.QUASI]


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_star_adds_its_origins_to_those_before_it(prepare_sql: PrepareRun, dialect: str) -> None:
    assert prepare_sql("SELECT id, * FROM orders", dialect).origins == ("orders.id", *ORDERS)
    assert prepare_sql("SELECT *, id FROM orders", dialect).origins == (*ORDERS, "orders.id")


def test_a_star_writes_a_folded_name_in_quotes(prepare_sql: PrepareRun) -> None:
    catalog = Catalog(columns={**CATALOG.columns, "orders": {"id": "INTEGER", "Rate": "INTEGER"}})
    opened = {"id": ColumnClass.OPEN, "rate": ColumnClass.OPEN}
    decl = DECL.model_copy(update={"columns": {**DECL.columns, "orders": opened}})
    assert 'orders."Rate"' in prepare_sql("SELECT * FROM orders", "postgres", decl, catalog).sql
    assert "orders.`Rate`" in prepare_sql("SELECT * FROM orders", "mysql", decl, catalog).sql


@pytest.mark.parametrize(("dialect", "written"), [("mysql", "`order`"), ("duckdb", '"order"')])
def test_a_star_quotes_a_reserved_word(prepare_sql: PrepareRun, dialect: str, written: str) -> None:
    catalog = Catalog(columns={**CATALOG.columns, "orders": {"id": "INTEGER", "order": "INTEGER"}})
    opened = {"id": ColumnClass.OPEN, "order": ColumnClass.OPEN}
    decl = DECL.model_copy(update={"columns": {**DECL.columns, "orders": opened}})
    out = prepare_sql("SELECT * FROM orders", dialect, decl, catalog).sql
    assert f"orders.id, orders.{written} FROM" in out


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_literal_on_the_left_of_in_is_rewritten_after_another_list(
    prepare_sql: PrepareRun, dialect: str
) -> None:
    sql = "SELECT id FROM people WHERE id IN (1, 2) AND 'Ivan Petrov' IN (full_name)"
    out = prepare_sql(sql, dialect)
    assert "people.full_name IN (:p0" in out.sql
    assert "Ivan Petrov" in out.params.values()


def test_a_double_quoted_string_is_bound_as_written(prepare_sql: PrepareRun) -> None:
    out = prepare_sql('SELECT id FROM orders WHERE note = "Zq Note"', "sqlite")
    assert list(out.params.values()) == ["Zq Note"]
