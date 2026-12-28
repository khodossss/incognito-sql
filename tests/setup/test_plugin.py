"""The plugin's files in the repository: as `incognito_sql.setup.plugin` writes them."""

import json
from importlib.metadata import version
from pathlib import Path

from incognito_sql.setup.plugin import files, plugin_text, write

REPO = Path(__file__).parents[2]
RELEASE = version("incognito-sql")
REGENERATE = "`uv run python -m incognito_sql.setup.plugin` and commit what it writes"


def test_the_repository_holds_the_plugin_of_this_version() -> None:
    for path, content in files(RELEASE).items():
        written = (REPO / path).read_text(encoding="utf-8")
        assert written == content, f"{path} is stale: run {REGENERATE}"


def test_both_clients_find_the_plugin_and_its_pinned_skill() -> None:
    made = files("9.9.9")
    claude = json.loads(made[".claude-plugin/marketplace.json"])["plugins"][0]
    codex = json.loads(made[".agents/plugins/marketplace.json"])["plugins"][0]
    assert claude["source"] == codex["source"]["path"] == "./plugin"
    assert json.loads(made["plugin/.claude-plugin/plugin.json"])["version"] == "9.9.9"
    assert json.loads(made["plugin/.codex-plugin/plugin.json"])["skills"] == "./skills/"
    assert made["plugin/skills/incognito-sql/SKILL.md"] == plugin_text("9.9.9")


def test_the_plugin_starts_this_release_s_project_server_in_both_clients() -> None:
    made = files("9.9.9")
    server = ["--from", "incognito-sql[mcp]==9.9.9", "incognito-sql", "project"]
    claude = json.loads(made["plugin/.mcp.json"])["mcpServers"]["incognito-sql"]
    assert claude["command"] == "uvx"
    assert claude["args"][-1] == "${CLAUDE_PLUGIN_ROOT}/launch.py"
    assert "--from" not in claude["args"]  # nothing to download before the client is answered
    assert json.loads(made["plugin/launch.json"])["command"] == ["uvx", *server]
    manifest = json.loads(made["plugin/.codex-plugin/plugin.json"])
    assert manifest["mcpServers"] == "./codex.mcp.json"
    codex = json.loads(made["plugin/codex.mcp.json"])["mcpServers"]["incognito-sql"]
    assert (codex["command"], codex["args"]) == ("uvx", server)
    assert codex["startup_timeout_sec"] >= 300  # a first start is longer than Codex waits
    skill = made["plugin/skills/incognito-sql/SKILL.md"]
    assert "setup_status" in skill
    assert "Never work around it" in skill  # a refusal is said, not bypassed
    assert "closed_hidden" in skill  # every class, named by who sees the value
    assert "protection profile" in skill
    assert "offer to sign them in" in skill  # the sign-in is offered, not left to be asked
    assert "pk: <key>" in skill  # the people table in the form the declaration reads


def test_write_lays_out_every_file(tmp_path: Path) -> None:
    write(tmp_path, "9.9.9")
    assert {p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()} == set(
        files("9.9.9")
    )
