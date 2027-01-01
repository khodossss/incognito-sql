"""The second check knows the type of a value the server bound: text meets text and stays text."""

import pytest

from incognito_sql.core.config import Declaration
from incognito_sql.core.config.row_rules import RowRule
from incognito_sql.core.errors import Reason, Rejection

from .conftest import DECL, PrepareRun

CONVERTING = ["duckdb", "tsql"]
DROPPED = RowRule(table="orders", hide="*", where="amount = 7")
PLAIN = "SELECT o.id FROM orders o WHERE {}"
EXISTS = "SELECT p.id FROM people p WHERE EXISTS (SELECT 1 FROM orders o WHERE {})"
TEXTS = [
    "o.note = 'a'",
    "'a' = o.note",
    "o.note <> 'a'",
    "o.note < 'b'",
    "o.note IN ('a', 'b')",
    "o.note BETWEEN 'a' AND 'b'",
    "o.note = ('1')",
    "COALESCE(o.note, 'x') = 'x'",
    "CASE WHEN o.id = 1 THEN o.note ELSE 'x' END = 'x'",
    "o.note = 'a' AND o.id = 1",
]
MIXED = [
    "o.note = 1",
    "o.note <> 1.5",
    "o.note IN ('a', 2)",
    "o.note BETWEEN 'a' AND 2",
    "COALESCE(o.note, 1) = 1",
    "o.note = -1",
    "o.note = CAST('a' AS INT)",
]


def _ruled(protection: str) -> Declaration:
    return DECL.model_copy(update={"row_rules": [DROPPED], "protection": protection})


def _reason(prepare_sql: PrepareRun, sql: str, dialect: str, decl: Declaration) -> Reason | None:
    try:
        prepare_sql(sql, dialect, decl)
    except Rejection as exc:
        return exc.reason
    return None


@pytest.mark.parametrize("dialect", CONVERTING)
@pytest.mark.parametrize("protection", ["strict", "balanced", "permissive"])
@pytest.mark.parametrize("condition", TEXTS)
def test_text_with_text_is_answered_beside_a_rule_on_whole_rows(
    prepare_sql: PrepareRun, condition: str, protection: str, dialect: str
) -> None:
    assert _reason(prepare_sql, PLAIN.format(condition), dialect, _ruled(protection)) is None


@pytest.mark.parametrize("dialect", CONVERTING)
@pytest.mark.parametrize("condition", TEXTS)
def test_text_with_text_is_answered_in_a_subquery_under_strict(
    prepare_sql: PrepareRun, condition: str, dialect: str
) -> None:
    assert _reason(prepare_sql, EXISTS.format(condition), dialect, DECL) is None


@pytest.mark.parametrize("dialect", CONVERTING)
@pytest.mark.parametrize("condition", ["o.customer_name = 'Zq'", "o.customer_name IN ('Z', 'Q')"])
def test_so_is_an_identifier_met_with_its_literal(
    prepare_sql: PrepareRun, condition: str, dialect: str
) -> None:
    assert _reason(prepare_sql, PLAIN.format(condition), dialect, _ruled("balanced")) is None
    assert _reason(prepare_sql, EXISTS.format(condition), dialect, DECL) is None


@pytest.mark.parametrize("dialect", CONVERTING)
@pytest.mark.parametrize("condition", MIXED)
def test_a_text_column_met_with_a_number_is_still_refused(
    prepare_sql: PrepareRun, condition: str, dialect: str
) -> None:
    ruled = _reason(prepare_sql, PLAIN.format(condition), dialect, _ruled("permissive"))
    assert ruled is Reason.HIDDEN_ROWS
    assert _reason(prepare_sql, EXISTS.format(condition), dialect, DECL) is Reason.FALLIBLE_SUBQUERY
