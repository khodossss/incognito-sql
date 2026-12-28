"""A refusal of the query's form names its cause; the decision and the other refusals stay."""

import ast
import json
import sqlite3
from pathlib import Path

import pytest

from incognito_sql.cli import open_gateway
from incognito_sql.core.config import load_declaration
from incognito_sql.core.errors import Cause, Reason
from incognito_sql.core.pipeline import Gateway
from incognito_sql.mcp.refusals import CAUSES, GUIDE, explained

from .conftest import CANARY, KEY, GatewayFactory, World

SRC = Path(__file__).parents[2] / "src" / "incognito_sql"
FORM = Reason.NODE_NOT_ALLOWED.value
CARRIERS = {Reason.NODE_NOT_ALLOWED.name, Reason.AMBIGUOUS_COLUMN.name}

RUNNING_TOTAL = (
    "SELECT p.person_id, SUM(o.amount) AS total FROM (SELECT DISTINCT person_id FROM orders) p "
    "JOIN orders o ON o.person_id <= p.person_id GROUP BY p.person_id ORDER BY p.person_id"
)

# Cause -> a refused query and a rewrite its hint leads to, both under `balanced`.
PAIRS: list[tuple[Cause, str, str]] = [
    (
        Cause.COMPUTED_AGGREGATE,
        "SELECT person_id, SUM(amount * id) FROM orders GROUP BY person_id",
        "SELECT person_id, amount * SUM(id) FROM orders GROUP BY person_id, amount",
    ),
    (
        Cause.COMPUTED_AGGREGATE,
        "SELECT person_id, SUM(amount - id) FROM orders GROUP BY person_id",
        "SELECT person_id, SUM(amount) - SUM(id) FROM orders GROUP BY person_id",
    ),
    (
        Cause.COMPUTED_AGGREGATE,
        "SELECT SUM(CASE WHEN person_id = 3 THEN amount ELSE 0 END) FROM orders",
        "SELECT (SELECT SUM(o1.amount) FROM orders o1 WHERE o1.person_id = 3) AS part",
    ),
    (
        Cause.COMPUTED_AGGREGATE,
        "SELECT SUM(amount * 2) FROM orders",
        "SELECT SUM(amount) * 2 FROM orders",
    ),
    (
        Cause.WINDOW_FUNCTION,
        "SELECT person_id, amount, SUM(amount) OVER (ORDER BY id) FROM orders",
        RUNNING_TOTAL,
    ),
    (
        Cause.WINDOW_FUNCTION,
        "SELECT id, amount - LAG(amount) OVER (ORDER BY id) FROM orders",
        (
            "SELECT (SELECT SUM(o1.amount) FROM orders o1 WHERE o1.person_id = 3) - "
            "(SELECT SUM(o2.amount) FROM orders o2 WHERE o2.person_id = 1) AS change"
        ),
    ),
    (
        Cause.WINDOW_FUNCTION,
        "SELECT person_id, SUM(amount) / SUM(SUM(amount)) OVER () FROM orders GROUP BY person_id",
        (
            "SELECT person_id, SUM(amount) * 1.0 / (SELECT SUM(o2.amount) FROM orders o2) AS share "
            "FROM orders GROUP BY person_id"
        ),
    ),
    (
        Cause.UNGROUPED_COLUMN,
        "SELECT person_id, id, SUM(amount) FROM orders GROUP BY person_id",
        "SELECT person_id, id, SUM(amount) FROM orders GROUP BY person_id, id",
    ),
    (
        Cause.UNGROUPED_COLUMN,
        "SELECT id, MAX(amount) FROM orders",
        "SELECT id, amount FROM orders ORDER BY amount DESC LIMIT 1",
    ),
    (
        Cause.ORDER_BY_EXPRESSION,
        "SELECT person_id FROM orders GROUP BY person_id ORDER BY SUM(amount) / COUNT(id)",
        "SELECT person_id, SUM(amount) / COUNT(id) AS r FROM orders GROUP BY person_id ORDER BY r",
    ),
    (
        Cause.ORDER_BY_EXPRESSION,
        "SELECT DISTINCT person_id FROM orders ORDER BY amount",
        "SELECT DISTINCT person_id, amount FROM orders ORDER BY amount",
    ),
    (
        Cause.UNSUPPORTED_FUNCTION,
        "SELECT amount / NULLIF(person_id, 0) FROM orders",
        "SELECT CASE WHEN person_id <> 0 THEN amount / person_id END FROM orders",
    ),
    (
        Cause.UNSUPPORTED_SYNTAX,
        "SELECT o.amount FROM orders o JOIN people p USING (id)",
        "SELECT o.amount FROM orders o JOIN people p ON o.id = p.id",
    ),
    (
        Cause.STAR_PLACE,
        "SELECT * FROM (SELECT id, amount FROM orders) t",
        "SELECT t.id, t.amount FROM (SELECT id, amount FROM orders) t",
    ),
    (
        Cause.STAR_PLACE,
        "SELECT * FROM orders ORDER BY 1",
        "SELECT id, amount FROM orders ORDER BY 1",
    ),
    (
        Cause.ROW_LIMIT,
        "SELECT id FROM orders LIMIT 1 + 1",
        "SELECT id FROM orders LIMIT 2",
    ),
    (
        Cause.ROW_LIMIT,
        "SELECT id FROM orders LIMIT -1 OFFSET 1",
        "SELECT id FROM orders LIMIT 5 OFFSET 1",
    ),
    (
        Cause.REPEATED_ALIAS,
        (
            "SELECT (SELECT SUM(o.amount) FROM orders o WHERE o.id = 10) - "
            "(SELECT SUM(o.amount) FROM orders o WHERE o.id = 11) AS d"
        ),
        (
            "SELECT (SELECT SUM(o1.amount) FROM orders o1 WHERE o1.id = 10) - "
            "(SELECT SUM(o2.amount) FROM orders o2 WHERE o2.id = 11) AS d"
        ),
    ),
    (Cause.NOT_A_SELECT, "DELETE FROM orders", "SELECT id FROM orders"),
]

# Refusals about personal data, tokens and names: the code alone, as before.
BARE: list[tuple[Reason, str]] = [
    (Reason.HIDDEN_COLUMN, "SELECT secret_note FROM people"),
    (Reason.HIDDEN_COLUMN, "SELECT COUNT(secret_note) FROM people"),
    (Reason.PII_OPERATION, "SELECT id FROM people ORDER BY full_name"),
    (Reason.PII_OPERATION, "SELECT id FROM people WHERE full_name LIKE 'Zq%'"),
    (Reason.PII_OPERATION, "SELECT UPPER(full_name) FROM people"),
    (Reason.PII_JOIN_WITH_OPEN, "SELECT id FROM people WHERE full_name = city"),
    (Reason.INVALID_TOKEN, "SELECT id FROM people WHERE full_name = 'tk_aaaaaaaaaaaaaaaa'"),
    (Reason.UNKNOWN_COLUMN, "SELECT no_such FROM people"),
    # The alias repeats a hidden column's name: no cause may point at it.
    (Reason.AMBIGUOUS_COLUMN, "SELECT id AS secret_note FROM people"),
    (Reason.PARSE_ERROR, "SELEC 1"),
]


@pytest.fixture
def balanced(make_gateway: GatewayFactory) -> Gateway:
    return make_gateway("protection: balanced\n")


@pytest.mark.parametrize(("cause", "refused", "rewrite"), PAIRS)
def test_the_cause_is_named_and_its_hint_leads_to_an_accepted_query(
    balanced: Gateway, cause: Cause, refused: str, rewrite: str
) -> None:
    answer = balanced.query(refused, "c")
    reason = "ambiguous_column" if cause is Cause.REPEATED_ALIAS else FORM
    assert answer == {"error": reason, "sqlstate": None, "cause": cause.value}
    assert explained(answer) == {**answer, "retry": "rewrite", "hint": CAUSES[cause.value]}
    assert "error" not in balanced.query(rewrite, "c")


def test_every_cause_has_a_hint_and_a_worked_pair() -> None:
    assert {c.value for c in Cause} == set(CAUSES) == {c.value for c, _, _ in PAIRS}


def test_the_running_total_of_the_hint_is_right(balanced: Gateway) -> None:
    assert balanced.query(RUNNING_TOTAL, "c")["rows"] == [[1, 100], [3, 355]]


@pytest.mark.parametrize(
    "form",
    [
        "ROUND(SUM(amount), 2)",
        "SUM(amount) * 2",
        "100.0 * SUM(amount) / COUNT(*)",
        "SUM(amount) - SUM(id)",
        "SUM(CASE WHEN person_id = 3 THEN 1 ELSE 0 END)",
    ],
)
def test_the_sums_the_hint_names_are_accepted(balanced: Gateway, form: str) -> None:
    assert "error" not in balanced.query(f"SELECT {form} AS v FROM orders", "c")  # noqa: S608


def test_no_hint_sends_the_agent_to_calculate_from_rows() -> None:
    # A model that totals rows itself may be wrong and nobody sees it.
    for hint in (*CAUSES.values(), *(hint for _, hint in GUIDE.values())):
        for advice in ("from the rows", "from them", "select the plain columns"):
            assert advice not in hint.casefold(), hint


@pytest.mark.parametrize(("reason", "sql"), BARE)
def test_a_refusal_about_personal_data_or_a_name_carries_no_cause(
    balanced: Gateway, reason: Reason, sql: str
) -> None:
    answer = balanced.query(sql, "c")
    assert answer == {"error": reason.value, "sqlstate": None}
    assert explained(answer)["hint"] == GUIDE[reason.value][1]


def test_only_refusals_of_the_form_are_raised_with_a_cause() -> None:
    # A new `cause=` beside another reason would make its refusals tell more.
    raised = [
        call
        for path in (SRC / "core").rglob("*.py")
        for call in ast.walk(ast.parse(path.read_text("utf-8")))
        if isinstance(call, ast.Call) and any(k.arg == "cause" for k in call.keywords)
    ]
    reasons = {a.attr for c in raised for a in c.args if isinstance(a, ast.Attribute)}
    assert len(raised) >= len(Cause)
    assert reasons == CARRIERS


@pytest.mark.parametrize(("cause", "sql", "_rewrite"), PAIRS)
def test_the_answer_does_not_depend_on_hidden_columns_or_data(
    world: World, tmp_path: Path, balanced: Gateway, cause: Cause, sql: str, _rewrite: str
) -> None:
    # The same tables with no hidden column and no row: the refusal reads the same.
    bare = tmp_path / "bare.db"
    con = sqlite3.connect(bare)
    con.executescript(
        "CREATE TABLE people (id INTEGER PRIMARY KEY, full_name TEXT, city TEXT, bio TEXT);"
        "CREATE TABLE orders (id INTEGER PRIMARY KEY, person_id INTEGER, customer_name TEXT,"
        " amount NUMERIC);"
        "CREATE TABLE cards (card_no TEXT PRIMARY KEY, holder TEXT);"
    )
    con.close()
    other = open_gateway(world.config, load_declaration(world.config), f"sqlite:///{bare}", KEY)
    try:
        assert other.query(sql, "c") == balanced.query(sql, "c")
    finally:
        other.close()
    assert cause.value in json.dumps(balanced.query(sql, "c"))


@pytest.mark.parametrize("cause", list(Cause))
def test_a_hint_names_no_value_and_no_way_to_weaken_the_protection(cause: Cause) -> None:
    hint = CAUSES[cause.value].casefold()
    assert CANARY not in hint
    for word in ("tk_", "profile", "permissive", "strict", "operator", "config", "identifier"):
        assert word not in hint, word
    assert len(hint) < 600  # an agent pays for it on every refusal


@pytest.mark.parametrize(
    "call",
    [
        "COUNT(amount)",
        "SUM(amount)",
        "AVG(amount)",
        "MIN(amount)",
        "MAX(amount)",
        "ROUND(amount, 1)",
        "ABS(amount)",
        "COALESCE(amount, 0)",
        "CAST(amount AS INTEGER)",
        "LOWER(city)",
        "UPPER(city)",
        "LENGTH(city)",
        "TRIM(city)",
        "SUBSTRING(city, 1, 2)",
    ],
)
def test_the_functions_the_hint_names_are_accepted(balanced: Gateway, call: str) -> None:
    assert call.split("(", maxsplit=1)[0] in CAUSES["unsupported_function"]
    table = "people" if "city" in call else "orders"
    sql = f"SELECT {call} AS v FROM {table}"  # noqa: S608 -- fixed text
    assert "error" not in balanced.query(sql, "c")


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT o.id FROM orders o NATURAL JOIN people p",
        "SELECT city || 'x' FROM people",
        "SELECT id % 2 FROM orders",
        "SELECT COUNT(*) FILTER (WHERE id > 1) FROM orders",
        "SELECT city COLLATE NOCASE FROM people",
        "SELECT COUNT(DISTINCT id, person_id) FROM orders",
        "WITH RECURSIVE n AS (SELECT 1 AS x UNION ALL SELECT x + 1 FROM n) SELECT x FROM n",
    ],
)
def test_the_syntax_the_hint_names_is_refused(balanced: Gateway, sql: str) -> None:
    assert balanced.query(sql, "c")["cause"] == Cause.UNSUPPORTED_SYNTAX.value
