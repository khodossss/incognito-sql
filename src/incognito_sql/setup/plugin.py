"""The incognito-sql plugin for Claude Code and Codex: the project server and its skill.

The repository is the plugins' marketplace: `.claude-plugin/marketplace.json` for Claude
Code and `.agents/plugins/marketplace.json` for Codex point at `plugin/`, which holds
both manifests, each client's MCP entry and the skill of `incognito_sql.setup.skill`, all
pinned to this version. Codex starts `incognito-sql project` in every project; Claude Code
starts `launch.py`, which answers it at once and starts that server behind
(`incognito_sql.setup.launcher`). The server finds the project's own setup there, and its
tools make it. `server.json` (`incognito_sql.setup.registry`) is written with them.

``python -m incognito_sql.setup.plugin`` rewrites the files for the installed version;
a test holds them equal to what it writes.
"""

import json
import subprocess
import sys
from functools import cache
from importlib import resources
from importlib.metadata import version
from pathlib import Path

from incognito_sql.setup import cards, registry
from incognito_sql.setup.guide import RULE
from incognito_sql.setup.skill import NAME

ROOT = "plugin"
CODEX_SERVERS = "codex.mcp.json"
CODEX_START_S = 600  # a first start on a slow network
_LISTS = ("ping", "tools/list", "prompts/list", "resources/list", "resources/templates/list")


def files(release: str) -> dict[str, str]:
    """Return the plugin's and the marketplaces' files by their path in the repository."""
    plugin = {
        "name": NAME,
        "version": release,
        "description": cards.DESCRIPTION,
        "author": cards.AUTHOR,
        "homepage": cards.REPOSITORY,
        "repository": cards.REPOSITORY,
        "license": "Apache-2.0",
        "keywords": cards.KEYWORDS,
    }
    claude_market = {
        "name": NAME,
        "description": cards.MARKET,
        "owner": {"name": cards.AUTHOR["name"]},
        "plugins": [
            {
                "name": NAME,
                "source": f"./{ROOT}",
                "description": cards.DESCRIPTION,
                "version": release,
            }
        ],
    }
    codex_market = {
        "name": NAME,
        "interface": {"displayName": cards.TITLE},
        "plugins": [
            {
                "name": NAME,
                "source": {"source": "local", "path": f"./{ROOT}"},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_USE"},
                "category": cards.CATEGORY,
            }
        ],
    }
    return {
        registry.FILE: _json(registry.manifest(release, cards.REPOSITORY)),
        ".claude-plugin/marketplace.json": _json(claude_market),
        ".agents/plugins/marketplace.json": _json(codex_market),
        f"{ROOT}/.claude-plugin/plugin.json": _json(
            {**plugin, "displayName": cards.TITLE, "icon": cards.ICON}
        ),
        f"{ROOT}/.codex-plugin/plugin.json": _json(
            {
                **plugin,
                "skills": "./skills/",
                "mcpServers": f"./{CODEX_SERVERS}",
                "interface": cards.codex_interface(),
            }
        ),
        f"{ROOT}/.mcp.json": _json(entry()),
        f"{ROOT}/{CODEX_SERVERS}": _json(codex_entry(release)),
        f"{ROOT}/launch.py": resources.files("incognito_sql.setup")
        .joinpath("launcher.py")
        .read_text("utf-8"),
        f"{ROOT}/launch.json": _json({"command": server(release), **answers()}),
        f"{ROOT}/skills/{NAME}/SKILL.md": plugin_text(release),
    }


def entry() -> dict[str, object]:
    """Return the MCP entry the client starts in every project: the launcher, with no package.

    `uvx python` takes a Python of the user's, never the project's `.venv`; `-I` keeps the
    project's folder and PYTHONPATH out of its imports.
    """
    launch = "${CLAUDE_PLUGIN_ROOT}/launch.py"
    command = {"command": "uvx", "args": ["--python", ">=3.12", "python", "-I", launch]}
    return {"mcpServers": {NAME: command}}


def codex_entry(release: str) -> dict[str, object]:
    """Return Codex's entry: the server itself, given the time of a first start.

    Codex tells a server nothing of the plugin's folder, and one started in that folder has
    lost the project's: no launcher there. But it offers the tools of a server that comes up
    late in the same session, as long as the server's time to start has not run out.
    """
    uvx, *args = server(release)
    command = {"command": uvx, "args": args, "startup_timeout_sec": CODEX_START_S}
    return {"mcpServers": {NAME: command}}


def server(release: str) -> list[str]:
    """Return the command of this release's project server, which the launcher starts."""
    return ["uvx", "--from", f"incognito-sql[mcp]=={release}", NAME, "project"]


@cache
def answers() -> dict[str, object]:
    """Ask this checkout's project server what the launcher answers in its place.

    The server is started and asked over stdio, so the file holds its words as a client
    reads them. No tool is called: nothing is opened or written. A user's `mcp` may be newer
    than the locked one and word a schema differently; the server alone checks the arguments.
    """
    from mcp_types.version import HANDSHAKE_PROTOCOL_VERSIONS  # noqa: PLC0415 -- the [mcp] extra

    versions = list(HANDSHAKE_PROTOCOL_VERSIONS)
    client = {"name": NAME, "version": "0"}
    hello: dict[str, object] = {
        "protocolVersion": versions[-1],
        "capabilities": {},
        "clientInfo": client,
    }
    asked: list[tuple[str, dict[str, object]]] = [("initialize", hello)]
    asked += [(method, {}) for method in _LISTS]
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params})
        for n, (method, params) in enumerate(asked)
    ]
    lines.insert(1, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    with subprocess.Popen(
        [sys.executable, "-m", "incognito_sql", "project"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        encoding="utf-8",
    ) as process:
        if process.stdin is None or process.stdout is None:
            raise RuntimeError
        process.stdin.write("\n".join(lines) + "\n")
        process.stdin.flush()
        replies = [json.loads(process.stdout.readline()) for _ in asked]
        process.stdin.close()
    said = {asked[reply["id"]][0]: reply["result"] for reply in replies}
    first = said.pop("initialize")
    del first["protocolVersion"]
    return {"versions": versions, "hello": first, "answers": said}


def plugin_text(version: str) -> str:
    """Return the plugin's skill: the setup through the project server's tools."""
    run = f'uvx "incognito-sql=={version}"'
    return f"""---
name: {NAME}
description: Set up and use incognito-sql, the MCP server that gives an agent access to a \
database. Columns declared personal come back as tokens or \
stay hidden; open columns are returned as they are. Use when the user asks to \
connect a database through incognito-sql, to try its demo, to query such a database, to \
hide personal data from the agent while it writes SQL, or to change what incognito-sql hides.
---

# incognito-sql in this project

This plugin runs the incognito-sql server in every project. Its tools do the setup:
`setup_status`, `create_demo`, `draft_declaration`, `open_cards`, then `describe` and
`query`. Nothing is installed or run in a terminal, except the human's own word on which
database this project may open, the password with it, and a database driver: only SQLite
works without one. If a tool says a driver is missing, give the human the command it names,
whole, and do not run it yourself. After it the client is restarted; so it is after any
other step whose answer says so.

1. Call `setup_status` first, and again after every step. It says what is set up and the
   next step; follow it.
2. The demo: `create_demo`, then `describe` and `query` (ask who spent the most).
3. The human's own database. Tell them first, about incognito-sql: "An agent that can
   run commands or read files as your OS user can go around it." In a file (SQLite,
   DuckDB): `draft_declaration` with `dialect` and `database_file`. On a server: ask the
   dialect and a variable name such as SHOP_DSN; the human runs, in their own terminal, the
   `secret` command `setup_status` prints; then `draft_declaration` with `dialect` and
   `dsn_env`. Name only the database the human asked for. `not_allowed` means they have not
   allowed it yet: give them the command from `next`, whole, and never run it yourself.
4. Go through the draft with the human, column by column. Each column gets a class:
   `identifier` (you get a token, the human the value on a card), `open` (both the
   value), `open_quasi` (both the value; may identify in combination), `closed` (you
   nothing, the human the value on a card), `closed_hidden` (nobody). Ask, too, which
   table holds people and its key (`entities: [{{table: <table>, pk: <key>}}]`), and the
   protection profile: `strict` for
   health, finance or strict audit, `balanced` for a CRM or orders, `permissive` for own
   or test data. Write all of it into `.incognito-sql/config.yaml`; then `setup_status`.
5. Query only through `describe` and `query`. Never open the database file or
   `.incognito-sql/.env`, never connect with a driver or a script of your own.
6. If a tool call or a command is refused or blocked, stop and tell the human what was
   refused and what they can allow. Never work around it.
7. Once the setup is ready, and whenever `setup_status` says `human_sees_more`, tell the
   human they can see the real values on the card page and offer to sign them in; on
   their yes, call `open_cards`: it signs them in on their own browser.
8. Other people's personal data is the closed setup, a service under another OS user,
   which this server does not run: its steps are `{run} guide --case closed`.

{RULE}"""


def _json(data: object) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def write(root: Path, release: str) -> None:
    """Write the files under ``root``, the repository."""
    for path, content in files(release).items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write(Path.cwd(), version(NAME))
    sys.stderr.write(f"incognito-sql: plugin files written for {version(NAME)}\n")
