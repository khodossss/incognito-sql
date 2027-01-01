"""The plugin's cards: one text in both clients, and a picture that is there."""

import json
from pathlib import Path

from incognito_sql.setup.plugin import files

REPO = Path(__file__).parents[2]
MADE = files("9.9.9")
CLAUDE = json.loads(MADE["plugin/.claude-plugin/plugin.json"])
CODEX = json.loads(MADE["plugin/.codex-plugin/plugin.json"])
CLAUDE_MARKET = json.loads(MADE[".claude-plugin/marketplace.json"])
CODEX_MARKET = json.loads(MADE[".agents/plugins/marketplace.json"])


def test_both_clients_show_one_name_and_one_text() -> None:
    card = CODEX["interface"]
    assert CLAUDE["displayName"] == card["displayName"] == "Incognito SQL"
    assert CODEX_MARKET["interface"]["displayName"] == "Incognito SQL"
    assert CLAUDE["description"] == CODEX["description"]
    assert CLAUDE["description"] == CLAUDE_MARKET["plugins"][0]["description"]
    assert card["longDescription"].startswith(CLAUDE["description"])
    for limit in ("Open columns reach it as they are", "Early version", "closed installation"):
        assert limit in card["longDescription"]
    assert CLAUDE["keywords"] == CODEX["keywords"]


def test_the_installed_plugin_keeps_its_name() -> None:
    markets = (CLAUDE_MARKET, CODEX_MARKET)
    assert {m["plugins"][0]["name"] for m in markets} == {"incognito-sql"}
    assert CLAUDE["name"] == CODEX["name"] == "incognito-sql"


def test_every_icon_a_card_names_is_a_png_in_the_plugin() -> None:
    for path in (CLAUDE["icon"], CODEX["interface"]["composerIcon"], CODEX["interface"]["logo"]):
        assert (REPO / "plugin" / path).read_bytes().startswith(b"\x89PNG")


def test_the_registry_s_icon_is_the_plugin_s() -> None:
    [icon] = json.loads(MADE["server.json"])["icons"]
    where = "https://raw.githubusercontent.com/khodossss/incognito-sql/main/"
    assert icon["src"].startswith(where)
    assert (REPO / icon["src"].removeprefix(where)).is_file()
