"""`serve` and `service` open only a database the human allowed their config."""

from typing import TYPE_CHECKING

import pytest

from incognito_sql import cli
from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants, service_file, user_file

from .conftest import CONFIG, DSN_ENV, KEY, World

if TYPE_CHECKING:
    from mcp.server.mcpserver import MCPServer

SERVICE_TOKEN = "Zt9-abcdefghijklmnopqrstuvwxyz-0123456789"  # noqa: S105 -- invented


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> "list[MCPServer]":
    servers: list[MCPServer] = []
    monkeypatch.setattr(cli, "_run_stdio", servers.append)
    monkeypatch.setattr(cli, "_run_http", lambda _port, _token: servers.append)
    monkeypatch.setenv("INCOGNITO_SQL_MCP_TOKEN", SERVICE_TOKEN)
    return servers


def _run(world: World, command: str) -> int:
    return cli.main([command, "--config", str(world.config)])


def test_a_renamed_variable_does_not_open_another_database(
    world: World,
    started: "list[MCPServer]",
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("HR_DSN", f"sqlite:///{world.db}")
    world.config.write_text(CONFIG.replace(DSN_ENV, "HR_DSN"), "utf-8")
    assert _run(world, "serve") == 2
    assert started == []
    err = capsys.readouterr().err
    assert "allow HR_DSN --config" in err
    assert str(world.db) not in err


def test_the_service_takes_only_its_own_permission(
    world: World, started: "list[MCPServer]", capsys: pytest.CaptureFixture[str]
) -> None:
    world.write_config("web_enabled: false\n")
    Grants(service_file(world.config)).revoke(world.config, DSN_ENV)
    assert _run(world, "service") == 2  # the user's permission is for `serve`
    assert "--service" in capsys.readouterr().err
    where = address(f"sqlite:///{world.db}")
    Grants(service_file(world.config)).add(KEY, world.config, DSN_ENV, where)
    assert _run(world, "service") == 0
    assert len(started) == 1
    Grants(user_file()).revoke(world.config, DSN_ENV)
    assert _run(world, "serve") == 2  # and what lies beside the config is not for `serve`
