"""Float sums and spelling choices are found through every form and every nesting."""

import pytest

from incognito_sql.core.errors import Reason
from incognito_sql.core.sql.catalog import Catalog

from .conftest import CATALOG, DECL, DIALECTS, PolicyRun

MYSQL = DECL.model_copy(update={"dialect": "mysql"})


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize("aggregate", ["SUM", "AVG"])
@pytest.mark.parametrize("column_type", ["REAL", "BIGREAL", "LONG DOUBLE", "MYFLOATS"])
def test_each_float_aggregate_is_refused_on_its_own(
    policy: PolicyRun, aggregate: str, column_type: str, dialect: str
) -> None:
    # SQLite gives REAL affinity to any type naming REAL, FLOA or DOUB.
    orders = {**CATALOG.columns["orders"], "amount": column_type}
    catalog = Catalog(columns={**CATALOG.columns, "orders": orders})
    sql = f"SELECT {aggregate}(amount) FROM orders"  # noqa: S608 -- a fixed test query
    assert policy(sql, dialect, catalog=catalog) == Reason.FLOAT_AGGREGATE


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT MAX(note) FROM orders",
        # a later nested query does not hide the choice the outer one makes
        "SELECT MIN(note) FROM orders WHERE id IN (SELECT DISTINCT id FROM orders)",
        (
            "SELECT MIN(note) FROM orders"
            " WHERE id IN (SELECT id FROM orders UNION SELECT id FROM people)"
        ),
        # the text is one of several values an inner column may show
        "SELECT MIN(d.x) FROM (SELECT COALESCE(o.note, o.id) AS x FROM orders o) d",
        (
            "SELECT MIN(d.x) FROM"
            " (SELECT COALESCE(o.note, (SELECT MAX(q.id) FROM orders q)) AS x FROM orders o) d"
        ),
    ],
)
def test_a_spelling_choice_is_found_at_any_place(policy: PolicyRun, sql: str) -> None:
    assert policy(sql, "mysql", decl=MYSQL) == Reason.EQUAL_SPELLINGS
