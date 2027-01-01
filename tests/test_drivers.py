"""A missing database driver is named with the line that installs it and keeps the others."""

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from incognito_sql import drivers
from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants
from incognito_sql.core.db import DriverError, make_engine
from incognito_sql.drivers import EXTRAS, driver_problem
from incognito_sql.init.run import StepError, inspect_database
from incognito_sql.project import dsn
from incognito_sql.project.live import Live
from incognito_sql.project.place import Place
from incognito_sql.project.tools import Tools
from incognito_sql.serving import StartError, opened
from incognito_sql.trial.run import run_try

SECRET = "Qz7-hunter"  # noqa: S105 -- an invented password no message may repeat
DSNS = {
    "postgres": f"postgresql+psycopg://ann:{SECRET}@db.example.test/shop",
    "mysql": f"mysql+pymysql://ann:{SECRET}@db.example.test/shop",
    "tsql": f"mssql+pymssql://ann:{SECRET}@db.example.test/shop",
    "duckdb": f"duckdb:///{(Path.cwd() / SECRET).as_posix()}.duckdb",  # a whole path only
}
type Has = Callable[..., None]


@pytest.fixture
def has(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Has:
    """Pretend this server runs from uvx with these modules; an earlier `uv tool` had extras."""

    def pretend(*modules: str, tool: tuple[str, ...] = (), uvx: bool = True) -> None:
        monkeypatch.setattr(drivers, "_installed", lambda module: module in modules)
        monkeypatch.setattr(drivers, "release", lambda: "9.9.9")
        monkeypatch.setattr(sys, "prefix", str(tmp_path / ("cache/a" if uvx else "venv")))
        monkeypatch.setattr(drivers, "_uv_dir", lambda kind: tmp_path / kind)
        receipt = tmp_path / "tool/incognito-sql/uv-receipt.toml"
        receipt.parent.mkdir(parents=True, exist_ok=True)
        extras = json.dumps(["mcp", *tool])
        receipt.write_text(
            f'[tool]\nrequirements = [{{ name = "incognito-sql", extras = {extras} }}]\n', "utf-8"
        )

    return pretend


def _no_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(*_: object, **__: object) -> None:
        msg = f"No module named 'x' {SECRET}"
        raise ModuleNotFoundError(msg)

    monkeypatch.setattr("incognito_sql.core.db.create_engine", missing)


def _problem(dialect: str, scheme: str | None = None) -> str:
    said = driver_problem(
        DriverError(dialect, scheme or DSNS[dialect].split(":")[0], "ImportError")
    )
    assert said is not None
    return said


@pytest.mark.parametrize(
    ("dialect", "named", "extra"),
    [
        ("postgres", "PostgreSQL driver (psycopg)", "postgres"),
        ("mysql", "MySQL driver (PyMySQL)", "mysql"),
        ("tsql", "SQL Server driver (pymssql)", "mssql"),
        ("duckdb", "DuckDB driver (duckdb, duckdb-engine)", "duckdb"),
    ],
)
def test_each_missing_driver_is_named_with_the_line_that_installs_it(
    has: Has, dialect: str, named: str, extra: str
) -> None:
    has()
    said = _problem(dialect)
    assert f"the {named} is not installed" in said
    assert f'`uv tool install "incognito-sql[mcp,{extra}]==9.9.9"`' in said
    for part in ("PowerShell, bash or zsh", "start it again", "--show-extras", "update"):
        assert part in said
    assert "\n" not in said


def test_the_line_keeps_the_drivers_this_server_has(has: Has) -> None:
    has("pymysql", "duckdb", "duckdb_engine")
    said = _problem("postgres")
    assert "[mcp,postgres,mysql,duckdb]==9.9.9" in said
    assert "replaces" in said


def test_after_an_update_the_line_keeps_the_drivers_of_the_earlier_version(has: Has) -> None:
    # uvx runs the new version in a fresh environment: only uv's receipt knows the old set.
    has(tool=("mysql", "mssql", "unknown"))
    assert "[mcp,postgres,mysql,mssql]==9.9.9" in _problem("postgres")


def test_an_unreadable_receipt_still_gives_the_line(has: Has, tmp_path: Path) -> None:
    has("pymysql")
    (tmp_path / "tool/incognito-sql/uv-receipt.toml").write_text("not [ toml", "utf-8")
    assert "[mcp,postgres,mysql]==9.9.9" in _problem("postgres")


@pytest.mark.parametrize(("pip", "line"), [(True, "`pip install"), (False, "`uv pip install")])
def test_an_installation_in_an_environment_of_its_own_is_added_to(
    has: Has, line: str, *, pip: bool
) -> None:
    has(*(["pip"] if pip else []), "pymysql", uvx=False)
    said = _problem("postgres")
    assert f'{line} "incognito-sql[postgres]==9.9.9"`' in said
    assert "uv tool" not in said


def test_a_checkout_names_the_extra(has: Has, monkeypatch: pytest.MonkeyPatch) -> None:
    has()
    monkeypatch.setattr(drivers, "release", lambda: None)
    said = _problem("mysql")
    assert "the extra `mysql`" in said
    assert "==" not in said


def test_a_connection_string_for_another_driver_is_told_apart(has: Has) -> None:
    has("psycopg", "psycopg_binary")
    said = _problem("postgres", "postgresql")
    assert "begins with `postgresql+psycopg://`" in said
    assert "install" not in said.replace("is installed", "")


def test_both_are_said_at_once(has: Has) -> None:
    has()
    said = _problem("postgres", "postgresql")
    assert "[mcp,postgres]" in said
    assert "begins with `postgresql+psycopg://`" in said


def test_a_driver_that_does_not_load_is_not_called_missing(has: Has) -> None:
    has("psycopg", "psycopg_binary")
    assert _problem("postgres") == (
        "the PostgreSQL driver (psycopg) is installed but does not load (ImportError)"
    )


def test_other_failures_are_left_to_the_caller() -> None:
    assert driver_problem(ValueError(SECRET)) is None


@pytest.mark.parametrize("dialect", EXTRAS)
def test_no_way_in_repeats_the_connection_string(
    has: Has,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
    dialect: str,
) -> None:
    has()
    _no_driver(monkeypatch)
    url = DSNS[dialect]
    said = []
    with pytest.raises(StartError) as start:
        opened(lambda: make_engine(url, dialect))
    said.append(str(start.value))
    with pytest.raises(StepError) as step:
        inspect_database(url, dialect, use_sample=True)
    said.append(str(step.value))

    place = Place(tmp_path)
    env, grants = {"SHOP_DSN": url}, Grants(tmp_path / "home" / "allowed.json")
    grants.add(bytes(32), place.config, "SHOP_DSN", address(url))
    live = Live(place, lambda n, f: dsn.find(n, f, env, lambda _: None), lambda: bytes(32), grants)
    tools = Tools(place, live, "9.9.9")
    said.append(tools.draft(dialect, "SHOP_DSN"))
    place.prepare()
    place.config.write_text(
        f"dsn_env: SHOP_DSN\ndialect: {dialect}\nprotection: balanced\n"
        "columns: {t: {a: open}}\nentities: []\n",
        "utf-8",
    )
    said += [tools.status(), tools.query("SELECT a FROM t", "c"), tools.describe()]
    monkeypatch.setenv("SHOP_DSN", url)
    run_try(place.config, None, "SELECT a FROM t")
    said.append(capsys.readouterr().err)
    for text in said:
        assert "is not installed" in text
        assert "uv tool install" in text
        assert SECRET not in text
        assert "example.test" not in text


def test_uv_says_where_its_folders_are(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("UV_TOOL_DIR", str(tmp_path))
    assert drivers._uv_dir("tool") == tmp_path  # noqa: SLF001
    monkeypatch.setattr(drivers, "which", lambda _: None)
    assert drivers._uv_dir("tool") is None  # noqa: SLF001


def test_a_uv_in_the_current_folder_is_never_run(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[object] = []
    monkeypatch.setattr(drivers, "which", lambda _: ".\\uv.EXE")
    monkeypatch.setattr(subprocess, "run", lambda *a, **_: ran.append(a))
    assert drivers._uv_dir("tool") is None  # noqa: SLF001
    assert ran == []
