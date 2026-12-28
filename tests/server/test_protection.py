"""Protection profiles end to end: the gateway, the description, the operator's warnings."""

import io
from pathlib import Path

import pytest

from incognito_sql import cli
from incognito_sql.check.run import protection_report
from incognito_sql.core.config import load_declaration

from .conftest import CONFIG, KEY, GatewayFactory, World

NULL_TEST = "SELECT id FROM people WHERE full_name IS NOT NULL ORDER BY id"


def test_default_profile_answers_a_null_test_and_refuses_a_series(world: World) -> None:
    world.config.write_text(CONFIG, encoding="utf-8")  # no profile named
    decl = load_declaration(world.config)
    gw = cli.open_gateway(world.config, decl, f"sqlite:///{world.db}", KEY)
    try:
        assert gw.query(NULL_TEST, "c1")["rows"] == [[1], [2], [3]]
        count = "SELECT count(*) FROM people WHERE "
        for test in ("full_name LIKE 'I%'", "full_name > 'I'", "length(full_name) = 11"):
            assert gw.query(count + test, "c1")["error"] == "pii_operation"
    finally:
        gw.close()


def test_strict_refuses_a_null_test(make_gateway: GatewayFactory) -> None:
    answer = make_gateway("protection: strict\n").query(NULL_TEST, "c1")
    assert answer["error"] == "pii_operation"


def test_column_profile_holds_only_its_column(make_gateway: GatewayFactory) -> None:
    gw = make_gateway("column_protection: {orders: {customer_name: strict}}\n")
    assert "error" not in gw.query(NULL_TEST, "c1")
    held = gw.query("SELECT id FROM orders WHERE customer_name IS NULL", "c1")
    assert held["error"] == "pii_operation"
    view = gw.describe()
    assert "is_null" in view["identifier_operations"]  # type: ignore[operator]
    orders = view["tables"]["orders"]  # type: ignore[index]
    assert "is_null" not in orders["identifier_operations"]["customer_name"]


def test_serve_warns_the_operator_on_stderr(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "_run_stdio", lambda _server: None)
    assert cli.main(["serve", "--config", str(world.config)]) == 0
    captured = capsys.readouterr()
    assert "note: protection is not set" not in captured.err
    assert "warning: protection permissive" in captured.err
    assert "follows permissive" in captured.err
    assert captured.out == ""  # stdout belongs to MCP


def test_serve_says_the_profile_left_out(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world.config.write_text(CONFIG, encoding="utf-8")  # as an operator wrote it, no profile
    monkeypatch.setattr(cli, "_run_stdio", lambda _server: None)
    assert cli.main(["serve", "--config", str(world.config)]) == 0
    captured = capsys.readouterr()
    assert "note: protection is not set" in captured.err
    assert "warning" not in captured.err
    assert captured.out == ""


def test_describe_tells_the_model_that_no_profile_is_named(
    world: World, make_gateway: GatewayFactory
) -> None:
    # A client hides the server's stderr: the answers are the only way to the user.
    assert "protection_note" not in make_gateway("protection: balanced\n").describe()
    world.config.write_text(CONFIG, encoding="utf-8")  # as an operator wrote it, no profile
    decl = load_declaration(world.config)
    gw = cli.open_gateway(world.config, decl, f"sqlite:///{world.db}", KEY)
    try:
        note = str(gw.describe()["protection_note"])
    finally:
        gw.close()
    assert "balanced applies" in note
    assert "releases up to 0.1.4 applied permissive" in note
    assert "Tell the user" in note


def test_balanced_serve_says_nothing(
    world: World, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world.write_config("protection: balanced\n")
    monkeypatch.setattr(cli, "_run_stdio", lambda _server: None)
    assert cli.main(["serve", "--config", str(world.config)]) == 0
    assert "incognito-sql:" not in capsys.readouterr().err


def test_check_prints_what_the_profiles_open(world: World, tmp_path: Path) -> None:
    out = io.StringIO()
    protection_report(world.config, out)
    text = out.getvalue()
    assert "protection: permissive" in text
    assert "L3 existence" in text
    assert "warning:" in text
    silent = io.StringIO()
    protection_report(tmp_path / "missing.yaml", silent)
    protection_report(None, silent)
    assert silent.getvalue() == ""


def test_a_probe_literal_is_not_audited_and_spends_the_budget(
    make_gateway: GatewayFactory, world: World
) -> None:
    gw = make_gateway("limits: {literal_budget: 2}\n")
    sql = "SELECT id FROM people WHERE full_name > '{}' ORDER BY id"
    assert "error" not in gw.query(sql.format("Zqprobe One"), "c1")
    assert "error" not in gw.query(sql.format("Zqprobe Two"), "c1")
    assert gw.query(sql.format("Zqprobe Three"), "c1")["error"] == "literal_budget"
    audit = world.audit.read_text(encoding="utf-8")
    assert "zqprobe" not in audit.casefold()
    assert "> '?'" in audit


def test_an_aggregate_compared_with_a_literal_answers(make_gateway: GatewayFactory) -> None:
    gw = make_gateway("")
    found = gw.query("SELECT count(*) FROM people HAVING max(full_name) = 'Zqcanary Person'", "c1")
    assert found["rows"] == [[3]]
    missed = gw.query("SELECT count(*) FROM people HAVING max(full_name) = 'Zqno Such'", "c1")
    assert missed["rows"] == []


def test_each_spelling_of_a_probe_spends_the_budget(make_gateway: GatewayFactory) -> None:
    gw = make_gateway("limits: {literal_budget: 2}\n")
    sql = "SELECT id FROM people WHERE full_name > '{}' ORDER BY id"
    assert "error" not in gw.query(sql.format("M"), "c1")
    assert "error" not in gw.query(sql.format("m"), "c1")
    assert gw.query(sql.format(" M "), "c1")["error"] == "literal_budget"


def test_a_literal_left_of_a_longer_list_spends_nothing(
    make_gateway: GatewayFactory, world: World
) -> None:
    gw = make_gateway("limits: {literal_budget: 1}\n")
    refused = "SELECT id FROM people WHERE 'Zqno One' IN (full_name, full_name)"
    assert gw.query(refused, "c1")["error"] == "pii_operation"
    honest = "SELECT id FROM people WHERE full_name = 'Ivan Petrov'"
    assert gw.query(honest, "c1")["rows"] == [[1]]
    assert "zqno" not in world.audit.read_text(encoding="utf-8").casefold()


def test_a_range_offset_over_an_identifier_is_refused(make_gateway: GatewayFactory) -> None:
    gw = make_gateway("")
    window = "SELECT id, count(*) OVER (ORDER BY full_name {}) FROM people ORDER BY id"
    refused = gw.query(window.format("RANGE BETWEEN 1 PRECEDING AND CURRENT ROW"), "c1")
    assert refused["error"] == "pii_operation"
    assert "error" not in gw.query(window.format("ROWS BETWEEN 1 PRECEDING AND CURRENT ROW"), "c1")
