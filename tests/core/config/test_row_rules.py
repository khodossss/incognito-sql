"""Row rules in the declaration: what a condition may read, what hide may name."""

from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError

from incognito_sql.core.config import load_declaration

Writer = Callable[..., Path]
RULE = {"table": "people", "hide": ["city"], "where": "id = 1"}
COLUMNS = {
    "people": {"id": "open", "full_name": "identifier", "city": "quasi", "notes": "free_text"},
    "orders": {"id": "open"},
}


def _rule(**override: object) -> list[dict[str, object]]:
    return [{**RULE, **override}]


def test_a_rule_on_open_columns_loads(write_yaml: Writer) -> None:
    decl = load_declaration(write_yaml(columns=COLUMNS, row_rules=_rule()))
    assert decl.row_rules[0].hide == ["city"]
    whole = load_declaration(
        write_yaml(columns=COLUMNS, row_rules=_rule(hide="*", where="city = 'Haifa'"))
    )
    assert whole.row_rules[0].hide == "*"


@pytest.mark.parametrize(
    ("override", "problem"),
    [
        ({"table": "nowhere"}, "the table is not declared"),
        ({"hide": ["nosuch"]}, "hide names no column the model sees"),
        ({"hide": []}, "hide names no column the model sees"),
        ({"hide": ["notes"]}, "hide names no column the model sees"),
        ({"where": "full_name = 'Zqno'"}, "reads a column that is not open"),
        ({"where": "notes = 'x'"}, "reads a column that is not open"),
        ({"where": "id IN (SELECT id FROM people)"}, "not a plain comparison"),
        ({"where": "lower(city) = 'x'"}, "not a plain comparison"),
        ({"where": "orders.id = 1"}, "reads another table"),
        ({"where": "id = ("}, "does not parse"),
        ({"where": "id"}, "not a plain comparison"),
    ],
)
def test_a_bad_rule_stops_the_load(
    write_yaml: Writer, override: dict[str, object], problem: str
) -> None:
    with pytest.raises(ValidationError) as exc:
        load_declaration(write_yaml(columns=COLUMNS, row_rules=_rule(**override)))
    assert problem in str(exc.value)


def test_a_condition_may_not_read_a_cell_another_rule_hides(write_yaml: Writer) -> None:
    rules = [
        {"table": "people", "hide": ["city"], "where": "id = 1"},
        {"table": "people", "hide": ["id"], "where": "city = 'Haifa'"},
    ]
    with pytest.raises(ValidationError) as exc:
        load_declaration(write_yaml(columns=COLUMNS, row_rules=rules))
    assert "reads a column a row rule hides" in str(exc.value)


@pytest.mark.parametrize(
    ("dialect", "where"),
    [
        ("tsql", "[id] = 1"),
        ("mysql", "`id` = 1"),
        ("postgres", '"id" = 1'),
        ("sqlite", "PEOPLE.id = 1"),  # the rule's own table, in any case
    ],
)
def test_a_condition_is_written_as_the_database_writes_it(
    write_yaml: Writer, dialect: str, where: str
) -> None:
    path = write_yaml(dialect=dialect, columns=COLUMNS, row_rules=_rule(where=where))
    assert load_declaration(path).row_rules[0].where == where


@pytest.mark.parametrize(("dialect", "city"), [("tsql", "[city]"), ("mysql", "`city`")])
def test_a_hidden_cell_in_a_condition_is_found_in_quotes(
    write_yaml: Writer, dialect: str, city: str
) -> None:
    rules = _rule() + _rule(hide="*", where=f"{city} = 'Haifa'")
    with pytest.raises(ValidationError) as exc:
        load_declaration(write_yaml(dialect=dialect, columns=COLUMNS, row_rules=rules))
    assert "reads a column a row rule hides" in str(exc.value)


def test_a_dropped_row_hides_no_column_named_star(write_yaml: Writer) -> None:
    columns = {"people": {"id": "open", "*": "open"}}
    rules = _rule(hide="*", where='"*" = 1')
    path = write_yaml(dialect="postgres", columns=columns, row_rules=rules)
    assert load_declaration(path).row_rules[0].hide == "*"
