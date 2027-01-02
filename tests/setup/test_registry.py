"""The MCP Registry's entry: the owner's mark, one version, a command a client can build."""

import json
from importlib.metadata import metadata, requires, version
from pathlib import Path

from incognito_sql.setup.plugin import files
from incognito_sql.setup.registry import FILE, MARK, SERVER

REPO = Path(__file__).parents[2]


def test_the_readme_names_the_server_once_on_a_line_of_its_own() -> None:
    lines = (REPO / "README.md").read_text(encoding="utf-8").splitlines()
    assert lines.count(MARK) == 1
    assert SERVER in MARK


def test_the_entry_in_the_repository_is_of_this_version() -> None:
    entry = json.loads((REPO / FILE).read_text(encoding="utf-8"))
    [package] = entry["packages"]
    assert entry["name"] == SERVER
    assert entry["version"] == package["version"] == version("incognito-sql")
    assert len(entry["description"]) <= 100  # the registry's limit


def test_a_client_builds_a_command_uvx_can_run() -> None:
    [package] = json.loads(files("9.9.9")[FILE])["packages"]
    args = [f"{package['identifier']}@{package['version']}"]  # the client's own, as VS Code does
    args += [a["value"] for a in package["packageArguments"]]
    assert package["runtimeHint"] == "uvx"
    assert args == ["incognito-sql@9.9.9", "project"]
    assert "runtimeArguments" not in package  # catalogs drop them: the command must not need any
    assert "registryBaseUrl" not in package  # VS Code would take it for a package index


def test_the_package_brings_the_mcp_sdk_and_still_takes_the_old_extra() -> None:
    needs = [r for r in requires("incognito-sql") or [] if r.startswith("mcp")]
    assert len(needs) == 1
    assert "extra" not in needs[0]
    assert "mcp" in (metadata("incognito-sql").get_all("Provides-Extra") or [])
