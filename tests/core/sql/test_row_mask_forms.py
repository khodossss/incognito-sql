"""Masked copies in every dialect, and families of tables that share their rules."""

import pytest
import sqlglot

from incognito_sql.core.config import ColumnClass
from incognito_sql.core.config.row_rules import RowRule
from incognito_sql.core.errors import Reason
from incognito_sql.core.sql.catalog import Catalog
from incognito_sql.core.sql.row_mask import mask_rows, unruled_readers

from .conftest import CATALOG, DECL, PolicyRun


@pytest.mark.parametrize(
    ("dialect", "where", "expected"),
    [
        ("tsql", "[amount] = 1", "NOT ([amount] = 1)"),
        ("mysql", "`amount` = 1", "NOT (`amount` = 1)"),
        ("postgres", '"amount" = 1', 'NOT ("amount" = 1)'),
    ],
)
def test_a_condition_is_read_in_the_dialect_of_the_database(
    dialect: str, where: str, expected: str
) -> None:
    rule = RowRule(table="orders", hide="*", where=where)
    decl = DECL.model_copy(update={"row_rules": [rule], "dialect": dialect})
    tree = sqlglot.parse_one("SELECT o.id FROM orders AS o", read=dialect)
    assert expected in mask_rows(tree, decl, CATALOG).sql(dialect=dialect)


def test_a_masked_copy_reads_the_schema_the_query_names() -> None:
    rule = RowRule(table="orders", hide=["note"], where="amount = 1")
    decl = DECL.model_copy(update={"row_rules": [rule]})
    tree = sqlglot.parse_one("SELECT o.id FROM public.orders AS o", read="postgres")
    assert "FROM public.orders) AS o" in mask_rows(tree, decl, CATALOG).sql(dialect="postgres")


@pytest.mark.parametrize("dialect", ["duckdb", "tsql"])
@pytest.mark.parametrize("protection", ["strict", "balanced"])
def test_a_conversion_beside_dropped_rows_is_refused(
    policy: PolicyRun, dialect: str, protection: str
) -> None:
    rule = RowRule(table="orders", hide="*", where="amount = 1")
    update = {"row_rules": [rule], "dialect": dialect, "protection": protection}
    decl = DECL.model_copy(update=update)
    assert policy("SELECT id FROM orders WHERE note = 5", dialect, decl=decl) == Reason.HIDDEN_ROWS
    assert not isinstance(policy("SELECT id FROM orders WHERE id = 5", dialect, decl=decl), Reason)


def _family(rules: list[RowRule]) -> list[str]:
    opened = {"id": ColumnClass.OPEN, "note": ColumnClass.OPEN}
    names = ("base", "part", "other", "other_part")
    types = {"id": "INT", "note": "TEXT"}
    decl = DECL.model_copy(update={"columns": dict.fromkeys(names, opened), "row_rules": rules})
    parents = {"part": frozenset({"base"}), "other_part": frozenset({"other"})}
    return unruled_readers(decl, Catalog(columns=dict.fromkeys(names, types), parents=parents))


def test_each_family_answers_for_its_own_rules() -> None:
    base = RowRule(table="base", hide=["note"], where="id = 1")
    other = RowRule(table="other", hide=["note"], where="id = 1")
    assert _family([base]) == ["part"]
    assert _family([base, other]) == ["other_part", "part"]


def test_a_member_needs_every_rule_of_its_family() -> None:
    first = RowRule(table="base", hide=["note"], where="id = 1")
    second = RowRule(table="base", hide=["note"], where="id = 2")
    copied = [
        first.model_copy(update={"table": "part"}),
        second.model_copy(update={"table": "part"}),
    ]
    assert _family([first, second, *copied]) == []
    assert _family([first, second, copied[0]]) == ["part"]
    assert _family([first, second, copied[1]]) == ["part"]


def test_rules_that_hide_different_cells_are_different_rules() -> None:
    note = RowRule(table="base", hide=["note"], where="id = 1")
    row = RowRule(table="base", hide="*", where="id = 1")
    part_id = RowRule(table="part", hide=["id"], where="id = 1")
    part_note = RowRule(table="part", hide=["NOTE"], where="id = 1")
    assert _family([note, part_id]) == ["base", "part"]
    assert _family([row, part_note]) == ["base", "part"]
    assert _family([note, part_note]) == []  # the same column in another case
