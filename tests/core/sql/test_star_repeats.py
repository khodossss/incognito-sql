"""A name that both a `*` and a named column bring is ambiguous to the first check already."""

import pytest

from incognito_sql.core.config import ColumnClass, Declaration, Entity
from incognito_sql.core.errors import Reason
from incognito_sql.core.sql.catalog import Catalog

from .conftest import DIALECTS, PolicyRun, summary

SHOP = Catalog(
    columns={
        "clients": {"id": "INTEGER", "name": "TEXT", "city": "TEXT", "note": "TEXT"},
        "products": {"code": "INTEGER", "name": "TEXT", "client_id": "INTEGER", "note": "TEXT"},
    }
)
DECL = Declaration(
    dsn_env="DB_DSN",
    dialect="postgres",
    columns={
        "clients": {  # `note` is not declared: hidden
            "id": ColumnClass.OPEN,
            "name": ColumnClass.IDENTIFIER,
            "city": ColumnClass.OPEN,
        },
        "products": {
            "code": ColumnClass.OPEN,
            "name": ColumnClass.OPEN,
            "client_id": ColumnClass.OPEN,
            "note": ColumnClass.OPEN,
        },
    },
    entities=[Entity(table="clients", pk="id")],
    protection="permissive",
)
JOIN = "FROM clients c JOIN products p ON p.client_id = c.id"
AMB = Reason.AMBIGUOUS_COLUMN


@pytest.mark.parametrize("dialect", DIALECTS)
@pytest.mark.parametrize("items", ["c.*, p.name", "p.name, c.*", "p.*, c.name", "c.name, p.*"])
@pytest.mark.parametrize(
    "form",
    [
        "SELECT x.name FROM ({}) x",
        "SELECT x.code FROM ({}) x WHERE x.name = 'Zq Canary'",
        "SELECT x.code FROM ({}) x ORDER BY x.name",
        "WITH x AS ({}) SELECT x.code FROM x WHERE x.name LIKE 'Zq%'",
    ],
)
def test_a_name_from_a_star_and_a_named_column_is_ambiguous(
    policy: PolicyRun, dialect: str, form: str, items: str
) -> None:
    inner = f"SELECT p.code, {items} {JOIN}" if "p.*" not in items else f"SELECT {items} {JOIN}"
    assert policy(form.format(inner), dialect, decl=DECL, catalog=SHOP) == AMB


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_name_no_star_repeats_is_traced(policy: PolicyRun, dialect: str) -> None:
    sql = f"SELECT x.code, x.name FROM (SELECT c.*, p.code {JOIN}) x"  # noqa: S608
    assert summary(policy(sql, dialect, decl=DECL, catalog=SHOP)) == ([1], 0, 0)


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_hidden_column_behind_the_star_is_not_told(policy: PolicyRun, dialect: str) -> None:
    # The star leaves `clients.note` out, so one `note` is left; refusing it as ambiguous
    # would tell the model the name of a hidden column.
    sql = f"SELECT x.note FROM (SELECT c.*, p.note {JOIN}) x"  # noqa: S608
    assert summary(policy(sql, dialect, decl=DECL, catalog=SHOP)) == ([], 0, 0)
