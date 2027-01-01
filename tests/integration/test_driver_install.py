"""The line a missing driver's message gives, run as printed in the human's own shells.

Two versions of the package are built, so an update of the plugin is an update for uv too.
No DBMS is needed: DuckDB is a file, and a MySQL nobody serves tells a driver from none.
"""

import base64
import json
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import duckdb
import pytest

from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants, user_file
from incognito_sql.project import dsn as dsns
from incognito_sql.project.actions import FILE_DSN
from incognito_sql.project.place import Place

from .conftest import KEY
from .test_plugin_drivers import REPO, Plugin, launched

pytestmark = pytest.mark.integration
OLD, NEW = "9.9.1", "9.9.2"
SECRET = "Qz7-hunter"  # noqa: S105 -- an invented password no message may repeat
SHELLS = {"bash": ["-c"], "powershell": ["-NoProfile", "-Command"]}


def _shell(name: str) -> str | None:
    if name == "bash" and os.name == "nt":  # the PATH may name WSL's bash: take Git's
        above = Path(shutil.which("git") or "git").parents
        return next((str(b) for p in above if (b := p / "bin/bash.exe").exists()), None)
    return shutil.which(name)


@pytest.fixture(scope="session")
def dist(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out, uv = tmp_path_factory.mktemp("versions"), shutil.which("uv")
    assert uv is not None
    for version in (OLD, NEW):
        tree = tmp_path_factory.mktemp("tree")
        shutil.copytree(REPO / "src", tree / "src")
        for name in ("README.md", "LICENSE", "NOTICE"):
            shutil.copy(REPO / name, tree)
        project = (REPO / "pyproject.toml").read_text("utf-8")
        project = re.sub(r'(?m)^version = ".*"$', f'version = "{version}"', project, count=1)
        (tree / "pyproject.toml").write_text(project, "utf-8")
        subprocess.run([uv, "build", "--wheel", "-o", str(out)], cwd=tree, check=True)  # noqa: S603
    return out


@contextmanager
def _client(kind: str, version: str, home: Path, env: dict[str, str]) -> Iterator[Plugin]:
    """Start the plugin as the client does: Claude Code its launcher, Codex the server."""
    if kind == "codex":
        entry = json.loads((REPO / "plugin/codex.mcp.json").read_text("utf-8"))
        server = entry["mcpServers"]["incognito-sql"]
        command = [server["command"], *server["args"]]
    else:
        command = json.loads((REPO / "plugin/launch.json").read_text("utf-8"))["command"]
    command = [re.sub(r"==.*", f"=={version}", word) for word in command]
    with launched(command, home, env, direct=kind == "codex") as plugin:
        yield plugin


def _line(answer: str, version: str) -> str:
    assert SECRET not in answer
    found = re.search(r"`(uv tool install [^`]+)`", json.loads(answer)["error"])
    assert found is not None, answer
    assert f"=={version}" in found[1]
    return found[1]


@pytest.mark.parametrize("shell", SHELLS)
def test_the_printed_line_adds_a_driver_keeps_the_others_and_survives_an_update(
    shell: str, dist: Path, tmp_path: Path
) -> None:
    program = _shell(shell)
    if program is None:
        pytest.skip(f"no {shell} here")
    with duckdb.connect(str(tmp_path / "shop.duckdb")) as db:
        db.execute("CREATE TABLE people (id INTEGER, full_name VARCHAR)")
    server = f"mysql+pymysql://ann:{SECRET}@127.0.0.1:1/shop"
    home, uv = tmp_path / "home", shutil.which("uv")
    assert uv is not None
    cache = subprocess.run([uv, "cache", "dir"], capture_output=True, text=True, check=True)  # noqa: S603
    grants = Grants(home / user_file().relative_to(Path.home()))  # the human allowed both
    file = dsns.of_file("duckdb", tmp_path / "shop.duckdb")
    for name, where in (("SHOP_DSN", server), (FILE_DSN, file)):
        grants.add(KEY, Place(tmp_path).config, name, address(where))
    env = os.environ | {
        "HOME": str(home),
        "USERPROFILE": str(home),
        "UV_CACHE_DIR": cache.stdout.strip(),
        "INCOGNITO_SQL_KEY": base64.b64encode(KEY).decode(),
        "CLAUDE_PROJECT_DIR": str(tmp_path),
        "UV_TOOL_DIR": str(tmp_path / "tools"),
        "UV_TOOL_BIN_DIR": str(tmp_path / "bin"),
        "UV_FIND_LINKS": str(dist),
        "SHOP_DSN": server,
    }

    def mysql(plugin: Plugin) -> str:
        return plugin.call("draft_declaration", dialect="mysql", dsn_env="SHOP_DSN")

    def duck(plugin: Plugin) -> str:
        return plugin.call(
            "draft_declaration", dialect="duckdb", database_file=str(tmp_path / "shop.duckdb")
        )

    def run(line: str) -> None:
        subprocess.run([program, *SHELLS[shell], line], env=env, check=True)  # noqa: S603

    with _client("claude", OLD, tmp_path, env) as plugin:
        first = _line(mysql(plugin), OLD)
    assert "[mcp,mysql]" in first
    run(first)
    with _client("codex", OLD, tmp_path, env) as plugin:
        assert "OperationalError" in mysql(plugin)
        second = _line(duck(plugin), OLD)
    assert "[mcp,mysql,duckdb]" in second
    run(second)
    with _client("claude", OLD, tmp_path, env) as plugin:
        assert "OperationalError" in mysql(plugin)
        assert json.loads(duck(plugin))["written"] is True
    (tmp_path / ".incognito-sql/config.yaml").unlink()

    with _client("codex", NEW, tmp_path, env) as plugin:  # the update leaves the drivers behind
        updated = _line(duck(plugin), NEW)
    assert "[mcp,mysql,duckdb]" in updated
    run(updated)
    with _client("claude", NEW, tmp_path, env) as plugin:
        assert "OperationalError" in mysql(plugin)
        assert json.loads(duck(plugin))["written"] is True
