"""Which names a query may repeat, quote or miss, and what each refusal says."""

import pytest

from incognito_sql.core.config import ColumnClass, Limits
from incognito_sql.core.errors import Cause, Reason, Rejection
from incognito_sql.core.sql.allowlist import check_nodes
from incognito_sql.core.sql.catalog import Catalog
from incognito_sql.core.sql.parse import parse
from incognito_sql.core.sql.resolve import qualify_tree

from .conftest import CATALOG, DECL, DIALECTS, PolicyRun, PrepareRun

PERMISSIVE = DECL.model_copy(update={"protection": "permissive"})


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize(
    "sql",
    [
        # the outer query encloses both branches: they are not apart from it
        (
            "SELECT p.id FROM people p WHERE p.id IN"
            " (SELECT p.id FROM orders p UNION SELECT q.id FROM people q)"
        ),
        (
            "SELECT p.id FROM people p WHERE p.id IN"
            " (SELECT q.id FROM people q UNION SELECT p.id FROM orders p)"
        ),
        # twice inside the middle branch of three
        (
            "SELECT o.id FROM orders o UNION SELECT q.id FROM people q JOIN orders q ON q.id = 1"
            " UNION SELECT z.id FROM people z"
        ),
    ],
)
def test_an_alias_repeated_within_one_reach_is_ambiguous(
    policy: PolicyRun, sql: str, dialect: str
) -> None:
    assert policy(sql, dialect) == Reason.AMBIGUOUS_COLUMN


@pytest.mark.parametrize(
    "sql",
    [
        'SELECT id AS "label" FROM people ORDER BY "LABEL"',  # an alias, in any case
        'SELECT id AS Label FROM people ORDER BY "label"',
    ],
)
def test_a_quoted_alias_is_a_name_on_sqlite(policy: PolicyRun, sql: str) -> None:
    assert not isinstance(policy(sql, "sqlite"), Reason)


@pytest.mark.parametrize(
    "sql",
    [
        'SELECT "p" FROM people p',
        'SELECT "P" FROM people p',
        'WITH w AS (SELECT id FROM orders) SELECT "w" FROM w',
        'SELECT "w" FROM (SELECT id FROM orders) AS w',
    ],
)
def test_a_quoted_source_name_is_never_a_string_on_sqlite(policy: PolicyRun, sql: str) -> None:
    assert policy(sql, "sqlite") == Reason.UNKNOWN_COLUMN


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_missing_name_and_a_name_held_twice_are_told_apart(
    policy: PolicyRun, dialect: str
) -> None:
    joined = "(SELECT id FROM people) a JOIN (SELECT id FROM orders) b ON a.id = b.id"
    assert policy(f"SELECT nosuch FROM {joined}", dialect) == Reason.UNKNOWN_COLUMN  # noqa: S608
    assert policy(f"SELECT id FROM {joined}", dialect) == Reason.AMBIGUOUS_COLUMN  # noqa: S608


@pytest.mark.parametrize("dialect", DIALECTS)
def test_union_branches_of_different_width_are_refused(policy: PolicyRun, dialect: str) -> None:
    sql = "SELECT id, city FROM people UNION SELECT id FROM orders"
    assert isinstance(policy(sql, dialect), Reason)


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_window_frame_ends_at_a_fixed_row(policy: PolicyRun, dialect: str) -> None:
    over = "SELECT id, SUM(amount) OVER (ORDER BY id ROWS BETWEEN 1 PRECEDING AND {}) FROM orders"
    assert not isinstance(policy(over.format("2 FOLLOWING"), dialect, decl=PERMISSIVE), Reason)
    for computed in ("(1 + 1) FOLLOWING", "id FOLLOWING"):
        assert policy(over.format(computed), dialect, decl=PERMISSIVE) == Reason.NODE_NOT_ALLOWED


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_window_may_sort_by_a_constant(policy: PolicyRun, dialect: str) -> None:
    sql = "SELECT ROW_NUMBER() OVER (ORDER BY 1) FROM orders"
    assert not isinstance(policy(sql, dialect, decl=PERMISSIVE), Reason)


@pytest.mark.parametrize(
    ("sql", "dialect", "cause"),
    [
        ("SELECT id FROM people FOR UPDATE", "postgres", Cause.UNSUPPORTED_SYNTAX),
        (
            "SELECT p.id FROM people p LEFT SEMI JOIN orders o ON o.id = p.id",
            "duckdb",
            Cause.UNSUPPORTED_SYNTAX,
        ),
        ("SELECT id FROM people OFFSET 1", "mysql", Cause.ROW_LIMIT),
        ("SELECT id FROM people OFFSET 1", "sqlite", Cause.ROW_LIMIT),
        ("SELECT * FROM people GROUP BY 1", "postgres", Cause.STAR_PLACE),
        ("SELECT * FROM people GROUP BY (1)", "sqlite", Cause.STAR_PLACE),
        ("SELECT COUNT(p.*) FROM people p", "postgres", Cause.STAR_PLACE),
    ],
)
def test_the_cause_names_the_refused_form(sql: str, dialect: str, cause: Cause) -> None:
    with pytest.raises(Rejection) as raised:
        _qualified(sql, dialect)
    assert (raised.value.reason, raised.value.cause) == (Reason.NODE_NOT_ALLOWED, cause)


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize("items", ["p.*, o.full_name", "o.full_name, p.*"])
@pytest.mark.parametrize(
    "outer", ["SELECT x.full_name FROM ({}) x", "SELECT x.id FROM ({}) x WHERE x.full_name = 'a'"]
)
def test_a_name_a_star_brings_twice_is_refused(
    prepare_sql: PrepareRun, outer: str, items: str, dialect: str
) -> None:
    # Personal in one table, open in the other: the database may read either.
    columns = {**CATALOG.columns, "orders": {"id": "INTEGER", "full_name": "TEXT"}}
    decl = DECL.model_copy(
        update={
            "columns": {
                **DECL.columns,
                "orders": dict.fromkeys(("id", "full_name"), ColumnClass.OPEN),
            }
        }
    )
    inner = f"SELECT {items} FROM orders o JOIN people p ON p.id = o.id"  # noqa: S608
    with pytest.raises(Rejection) as raised:
        prepare_sql(outer.format(inner), dialect, decl, Catalog(columns=columns))
    assert raised.value.reason == Reason.AMBIGUOUS_COLUMN


def _qualified(sql: str, dialect: str) -> None:
    tree = parse(sql, dialect, Limits())
    check_nodes(tree)
    qualify_tree(tree, CATALOG, dialect)
