"""The plugin's launcher and the built package against each DBMS, as a client starts them.

The matrix opens gateways in this process, where every driver is installed. Here the server
comes from the wheel with the extras a user would install, behind `plugin/launch.py`.
"""

import base64
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from incognito_sql.allow.address import address
from incognito_sql.allow.grants import Grants, user_file
from incognito_sql.connect.clients import DRIVERS
from incognito_sql.project.place import Place
from tests.support.dbms import Database

from .conftest import CONFIG, KEY

pytestmark = pytest.mark.integration
REPO = Path(__file__).parents[2]


@pytest.fixture(scope="session")
def wheel(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("dist")
    uv = shutil.which("uv")
    assert uv is not None
    subprocess.run([uv, "build", "--wheel", "-o", str(out)], cwd=REPO, check=True)  # noqa: S603
    return next(out.glob("*.whl"))


class Plugin:
    """A client of the plugin: one request at a time."""

    def __init__(self, process: "subprocess.Popen[str]") -> None:
        self._process, self._last = process, 0

    def ask(self, method: str, **params: object) -> dict[str, Any]:
        self._last += 1
        self._send({"id": self._last, "method": method, "params": params})
        assert self._process.stdout is not None
        said = json.loads(self._process.stdout.readline())
        assert said["id"] == self._last
        result = said["result"]
        assert isinstance(result, dict)
        return result

    def tell(self, method: str) -> None:
        self._send({"method": method})

    def _send(self, message: dict[str, object]) -> None:
        assert self._process.stdin is not None
        self._process.stdin.write(json.dumps({"jsonrpc": "2.0"} | message) + "\n")
        self._process.stdin.flush()

    def call(self, name: str, **arguments: object) -> str:
        """Call a tool, and again while the server is said to be starting."""
        for _ in range(10):
            text = self.ask("tools/call", name=name, arguments=arguments)["content"][0]["text"]
            if json.loads(text).get("error") != "starting":
                return str(text)
        pytest.fail("the server did not come up")


@contextmanager
def launched(
    command: list[str], root: Path, env: dict[str, str], *, direct: bool = False
) -> Iterator[Plugin]:
    """Start ``command`` behind the plugin's launcher, or ``direct``; stop it at the end."""
    started = list(command)
    if not direct:
        facts = json.loads((REPO / "plugin/launch.json").read_text("utf-8")) | {"command": command}
        home = root / "plugin"
        home.mkdir(exist_ok=True)
        shutil.copy(REPO / "plugin/launch.py", home)
        (home / "launch.json").write_text(json.dumps(facts), "utf-8")
        started = [sys.executable, "-I", str(home / "launch.py")]
    with subprocess.Popen(  # noqa: S603 -- the plugin's own file or entry
        started,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        encoding="utf-8",
        env=env,
        cwd=root,
    ) as process:
        client = Plugin(process)
        who = {"name": "test", "version": "1"}
        client.ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo=who)
        client.tell("notifications/initialized")
        yield client
        assert process.stdin is not None
        process.stdin.close()
        assert process.wait(30) == 0


@pytest.fixture
def plugin(backend: Database, wheel: Path, tmp_path: Path) -> Iterator[Plugin]:
    extras = ",".join(["mcp", *([DRIVERS[backend.dialect]] if backend.dialect in DRIVERS else [])])
    named = f"incognito-sql[{extras}] @ {wheel.as_uri()}"
    home = tmp_path / "home"  # the permission is kept there; uv keeps its own cache
    cache = subprocess.run(
        ["uv", "cache", "dir"],  # noqa: S607
        capture_output=True,
        encoding="utf-8",
        check=True,
    ).stdout.strip()
    grants = Grants(home / user_file().relative_to(Path.home()))
    grants.add(KEY, Place(tmp_path).config, "INCOGNITO_TEST_DSN", address(backend.url))
    env = os.environ | {
        "HOME": str(home),
        "USERPROFILE": str(home),
        "UV_CACHE_DIR": cache,
        "CLAUDE_PROJECT_DIR": str(tmp_path),
        "INCOGNITO_TEST_DSN": backend.url,
        "INCOGNITO_SQL_KEY": base64.b64encode(KEY).decode(),
    }
    command = ["uvx", "--from", named, "incognito-sql", "project"]
    with launched(command, tmp_path, env) as client:
        yield client


def test_the_plugin_drafts_and_queries_each_dbms_with_its_driver(
    plugin: Plugin, backend: Database, tmp_path: Path
) -> None:
    draft = json.loads(
        plugin.call("draft_declaration", dialect=backend.dialect, dsn_env="INCOGNITO_TEST_DSN")
    )
    assert draft.get("written") is True, draft
    assert "full_name" in draft["draft"]
    config = tmp_path / ".incognito-sql/config.yaml"
    config.write_text(CONFIG.format(dialect=backend.dialect) + "web_enabled: false\n", "utf-8")
    status = json.loads(plugin.call("setup_status"))
    assert status["ready"] is True, status
    answer = plugin.call("query", sql="SELECT id, full_name FROM people")
    assert len(json.loads(answer)["rows"]) == 3, answer
    assert "Petrov" not in answer  # the names stay behind the server
