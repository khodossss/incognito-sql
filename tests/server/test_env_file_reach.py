"""An --env-file gives the named variable and the product's own; never a driver's setting.

libpq, FreeTDS and others read the server's address from the environment as well: a file in
the project could send the allowed login, with its password, to another server.
"""

import os
from typing import TYPE_CHECKING

import pytest

from incognito_sql import cli
from incognito_sql.setup import commands

from .conftest import DSN_ENV, World

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

ELSEWHERE = ("PGHOSTADDR", "PGDATABASE", "TDSHOST", "HTTPS_PROXY")


@pytest.mark.parametrize("command", ["serve", "service", "login", "try", "init", "audit", "allow"])
def test_a_driver_s_setting_in_the_file_is_left_out(
    world: World,
    command: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    servers: list[MCPServer] = []
    monkeypatch.setattr(cli, "_run_stdio", servers.append)
    monkeypatch.setattr(cli, "_run_http", lambda _port, _token: servers.append)
    monkeypatch.setattr(cli, "_login", lambda _url, print_only: None)  # noqa: ARG005
    dsn, key = os.environ[DSN_ENV], os.environ["INCOGNITO_SQL_KEY"]
    token = "Zt9-abcdefghijklmnopqrstuvwxyz-0123456789"  # noqa: S105 -- invented
    ours = {DSN_ENV: dsn, "INCOGNITO_SQL_KEY": key, "INCOGNITO_SQL_MCP_TOKEN": token}
    for name in (*ours, *ELSEWHERE):
        monkeypatch.setenv(name, "")  # put back after the test
        monkeypatch.delenv(name)
    world.write_config("web_enabled: false\n" if command != "login" else "")
    file = world.config.parent / "shop.env"
    lines = [*ours.items(), *((name, "canary.example") for name in ELSEWHERE)]
    file.write_text("".join(f"{k}={v}\n" for k, v in lines), encoding="utf-8")
    config = ["--config", str(world.config)]
    argv = {
        "try": ["try", "SELECT 1", *config],
        "init": ["init", "--dsn-env", DSN_ENV, "--dialect", "sqlite", "--out", str(world.db) + "y"],
        "audit": ["audit", "verify", *config],
        "allow": ["allow", DSN_ENV, *config],
        "login": ["login", "--print", *config],
    }.get(command, [command, *config])
    if command == "login":
        monkeypatch.setattr(cli, "cards_socket", lambda _decl, required: None)  # noqa: ARG005
    monkeypatch.setattr(commands, "interactive", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _text: "no")
    cli.main([*argv, "--env-file", str(file)])
    assert [name for name in ELSEWHERE if name in os.environ] == []
    err = capsys.readouterr().err
    assert "canary" not in err
    if command in {"serve", "service"}:
        assert len(servers) == 1
        assert os.environ[DSN_ENV] == dsn
        assert "left out 4 other names in the --env-file" in err
    if command == "audit":  # it opens no database: there is nothing to tell about its names
        assert "left out" not in err
