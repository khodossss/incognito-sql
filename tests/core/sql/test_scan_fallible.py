"""Each operand of a comparison or a branch counts when a text column may be converted."""

import pytest

from incognito_sql.core.config import Declaration
from incognito_sql.core.errors import Reason

from .conftest import DECL, DIALECTS, PolicyRun

EXISTS = "SELECT id FROM people p WHERE EXISTS (SELECT 1 FROM orders o WHERE {})"
CONVERTING = ["duckdb", "tsql"]


def _on(dialect: str) -> Declaration:
    return DECL.model_copy(update={"dialect": dialect})


@pytest.mark.parametrize("dialect", CONVERTING)
@pytest.mark.parametrize(
    "condition",
    [
        "IIF(o.id = 1, o.note, 1) = 1",
        "IIF(o.id = 1, 1, o.note) = 1",
        "o.note BETWEEN 1 AND 'b'",
        "o.note BETWEEN 'a' AND 2",
        "o.note IN ('a', 2)",
        "o.note = (SELECT 1 UNION SELECT 2)",
        "COALESCE(o.note, 1) = 1",
    ],
)
def test_a_number_in_any_place_beside_a_text_column_is_refused(
    policy: PolicyRun, condition: str, dialect: str
) -> None:
    sql = EXISTS.format(condition)
    assert policy(sql, dialect, decl=_on(dialect)) == Reason.FALLIBLE_SUBQUERY


@pytest.mark.parametrize("dialect", CONVERTING)
@pytest.mark.parametrize(
    "condition",
    [
        "IIF(o.id = 1, o.note, 'x') = 'x'",
        "o.note BETWEEN 'a' AND 'b'",
        "o.note IN ('a', 'b')",
        "COALESCE(o.note, 'x') = 'x'",
        "COALESCE(o.note, NULL) = 'x'",
    ],
)
def test_text_in_every_place_converts_nothing(
    policy: PolicyRun, condition: str, dialect: str
) -> None:
    result = policy(EXISTS.format(condition), dialect, decl=_on(dialect))
    assert not isinstance(result, Reason), result


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize(
    "subquery",
    [
        "SELECT COUNT(*) FROM orders o WHERE o.id + 1 > 2 GROUP BY o.id",  # a row per group
        "SELECT o.id + 1 FROM orders o UNION SELECT 1",  # may stop inside its first branch
        "SELECT COUNT(o.id + 1) FROM orders o UNION ALL SELECT 1",
    ],
)
def test_a_subquery_with_many_rows_may_stop_early(
    policy: PolicyRun, subquery: str, dialect: str
) -> None:
    sql = f"SELECT id FROM people p WHERE EXISTS ({subquery})"  # noqa: S608 -- invented
    assert policy(sql, dialect) == Reason.FALLIBLE_SUBQUERY


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_constant_every_row_evaluates_tells_nothing_of_the_order(
    policy: PolicyRun, dialect: str
) -> None:
    assert not isinstance(policy(EXISTS.format("o.id = 1 / 0"), dialect), Reason)


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize(
    "constant", ["1 / (1 + -1)", "CAST('2020-01-01' AS INTEGER)", "CAST(1 + 1 AS INTEGER)"]
)
def test_a_constant_that_may_fail_on_some_rows_only_is_refused(
    policy: PolicyRun, constant: str, dialect: str
) -> None:
    sql = EXISTS.format(f"o.id = 1 AND {constant} = 1")
    assert policy(sql, dialect) == Reason.FALLIBLE_SUBQUERY


@pytest.mark.parametrize("dialect", DIALECTS)
def test_exists_over_an_expression_may_stop_early(policy: PolicyRun, dialect: str) -> None:
    # No SELECT between the division and EXISTS says that every row is read.
    result = policy("SELECT id FROM orders WHERE EXISTS(id / id)", dialect)
    assert result == Reason.FALLIBLE_SUBQUERY
