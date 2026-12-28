"""Key grouping holds for the table it names, and no star or nested query passes it."""

from types import MappingProxyType

import pytest

from incognito_sql.core.config import Declaration, Operation
from incognito_sql.core.config.protection import CustomProfile
from incognito_sql.core.config.row_rules import RowRule
from incognito_sql.core.errors import Reason
from incognito_sql.core.sql.catalog import Catalog

from .conftest import CATALOG, DECL, DIALECTS, PolicyRun

NNA = Reason.NODE_NOT_ALLOWED
KEYS = MappingProxyType({"people": ("id",), "orders": ("id",)})
SAFE = Catalog(columns=CATALOG.columns, keys=KEYS, null_free=frozenset({"people", "orders"}))
LOOSE = Catalog(columns=CATALOG.columns, keys=KEYS, null_free=frozenset())
BY_KEY = "SELECT id, city FROM people GROUP BY id"


def _with(**update: object) -> Declaration:
    return DECL.model_copy(update=update)


@pytest.mark.parametrize("dialect", ["duckdb", "tsql"])
def test_these_dbms_never_group_through_a_key(policy: PolicyRun, dialect: str) -> None:
    assert policy(BY_KEY, dialect, decl=_with(dialect=dialect), catalog=SAFE) == NNA


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_custom_profile_takes_the_forms_of_its_preset(policy: PolicyRun, dialect: str) -> None:
    for preset, admitted in (("permissive", True), ("balanced", False), ("strict", False)):
        profiles = {"own": CustomProfile(extends=preset, deny=[Operation.LENGTH])}
        decl = _with(dialect=dialect, protection="own", protections=profiles)
        refused = policy(BY_KEY, dialect, decl=decl, catalog=LOOSE) == NNA
        assert refused != admitted, preset


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_rule_on_another_table_leaves_the_key(policy: PolicyRun, dialect: str) -> None:
    rule = RowRule(table="orders", hide=["id"], where="amount = 1")
    decl = _with(dialect=dialect, row_rules=[rule])
    assert not isinstance(policy(BY_KEY, dialect, decl=decl, catalog=SAFE), Reason)
    by_order = "SELECT id, amount FROM orders GROUP BY id"
    assert policy(by_order, dialect, decl=decl, catalog=SAFE) == NNA


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT *, COUNT(*) FROM orders GROUP BY id",
        "SELECT *, COUNT(*) FROM orders",
        "SELECT d.id, d.city FROM (SELECT id, city FROM people) d GROUP BY d.id",
        (
            "SELECT note, SUM(COUNT(*)) OVER (PARTITION BY"
            " (SELECT MAX(p.id) FROM people p WHERE p.id = orders.amount))"
            " FROM orders GROUP BY note"
        ),
    ],
)
def test_an_arbitrary_row_of_a_group_shows_nowhere(
    policy: PolicyRun, sql: str, dialect: str
) -> None:
    assert policy(sql, dialect, decl=_with(dialect=dialect, protection="permissive")) == NNA
