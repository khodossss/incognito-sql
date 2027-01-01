"""What each choice of `audit_sql` leaves in the log, and who is told of `full`."""

import json

import pytest

from incognito_sql.core.config import AuditSql, load_declaration
from incognito_sql.core.config.report import protection_lines, protection_warnings
from incognito_sql.diff.changes import changes

from .conftest import GatewayFactory, World

ASKED = "SELECT o.id AS mira FROM orders o WHERE o.amount = 97250123 AND 'Mira Q' <> 'x'"
NOTED = "SELECT id FROM people WHERE city = 'Mira Q'"


def _line(world: World) -> dict[str, object]:
    line: dict[str, object] = json.loads(world.audit.read_text("utf-8").splitlines()[-1])
    return line


@pytest.mark.parametrize("sql", [ASKED, NOTED])
def test_by_default_nothing_typed_is_logged(
    make_gateway: GatewayFactory, world: World, sql: str
) -> None:
    assert "rows" in make_gateway("").query(sql, "c1")
    text = world.audit.read_text("utf-8").lower()
    assert "mira" not in text
    assert "97250123" not in text
    line = _line(world)
    assert str(line["sql_tokenized"]).startswith("SELECT ")
    assert line["tables"]
    assert line["columns"]


def test_the_database_refusing_the_query_changes_nothing(
    make_gateway: GatewayFactory, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    gateway = make_gateway("")
    monkeypatch.setattr("incognito_sql.core.pipeline.execute", lambda *_: 1 / 0)
    assert gateway.query(NOTED, "c1") == {"error": "internal_error"}
    assert str(_line(world)["sql_tokenized"]).endswith("people.city = '?'")


def test_none_keeps_the_rest_of_the_line(make_gateway: GatewayFactory, world: World) -> None:
    assert "rows" in make_gateway("audit_sql: none\n").query(NOTED, "c1")
    line = _line(world)
    assert line["sql_tokenized"] is None
    assert (line["outcome"], line["tables"]) == ("ok", ["people"])


def test_full_keeps_the_literals(make_gateway: GatewayFactory, world: World) -> None:
    assert "rows" in make_gateway("audit_sql: full\n").query(NOTED, "c1")
    assert "Mira Q" in str(_line(world)["sql_tokenized"])


def test_full_alone_is_warned_of(world: World) -> None:
    said = {}
    for mode in AuditSql:
        decl = load_declaration(world.write_config(f"audit_sql: {mode}\n"))
        assert set(protection_warnings(decl)) <= set(protection_lines(decl))
        said[mode] = any("audit_sql is full" in line for line in protection_warnings(decl))
    assert said == {AuditSql.NONE: False, AuditSql.REDACTED: False, AuditSql.FULL: True}


@pytest.mark.parametrize("value", ["", "off", "all"])
def test_another_value_is_refused(world: World, value: str) -> None:
    with pytest.raises(ValueError, match="audit_sql"):
        load_declaration(world.write_config(f"audit_sql: {value}\n"))


def test_diff_names_the_change_and_calls_it_no_widening(world: World) -> None:
    old = load_declaration(world.write_config())
    new = load_declaration(world.write_config("audit_sql: full\n"))
    [change] = changes(old, new)
    assert change.line().startswith("CHANGED audit_sql: redacted -> full")
