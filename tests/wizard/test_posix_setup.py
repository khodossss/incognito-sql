"""Off Windows the setup runs to its end: secrets go to files the client's entry names."""

import json
from pathlib import Path

import pytest

from incognito_sql.cli import main
from incognito_sql.envfile import load_env_file
from incognito_sql.setup.cases import case
from incognito_sql.wizard.walk import Stopped, walk

from .conftest import Calls, Script


def test_the_demo_keeps_its_dsn_in_a_file_the_entry_names() -> None:
    # opencode, folder; then "done" for restart, probe and cards
    script, calls = Script("4", "/demo", "", "", ""), Calls()
    walk(case("demo"), script.terminal(), calls, posix=True)
    env = ["--env-file", "/demo/demo.env"]
    assert calls.argvs == [
        ["demo", "/demo"],
        ["env", "DEMO_SHOP_DSN", "--file", "/demo/shop.db", *env],
        ["connect", "opencode", "--config", "/demo/shop.yaml", "--write", "--yes", *env],
    ]
    assert "--env-file /demo/demo.env" in script.text()  # the cards' step says it too


def test_the_wizard_waits_for_the_command_claude_code_s_step_printed() -> None:
    script = Script("1", "", "n")  # claude-code, folder; "no" to running what it printed
    with pytest.raises(Stopped):
        walk(case("demo"), script.terminal(), Calls(), posix=True)
    assert "Ran the `claude mcp add` command it printed?" in script.text()
    assert "Restarted the client?" not in script.text()


def test_the_demo_runs_with_the_real_commands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DEMO_SHOP_DSN", "")  # `env` sets it in this process too: put back after
    folder = tmp_path / "demo"
    script = Script("4", folder.as_posix(), "", "", "")  # opencode; restart, probe, cards
    walk(case("demo"), script.terminal(), main, posix=True)
    env_file = folder / "demo.env"
    read: dict[str, str] = {}
    load_env_file(env_file, read)
    assert read["DEMO_SHOP_DSN"] == f"sqlite:///{(folder / 'shop.db').resolve().as_posix()}"
    entry = json.loads((tmp_path / "opencode.json").read_text(encoding="utf-8"))["mcp"]["shop"]
    assert entry["command"][-2:] == ["--env-file", str(env_file.resolve())]
    assert entry["environment"] == {}  # the server reads the file, not the client's variable
    assert "ended with code" not in script.text()
