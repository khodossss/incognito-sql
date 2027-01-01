"""What a person reads about the plugin before installing it: the clients' cards and catalogues.

Claude Code itself shows no icon; Anthropic's catalogue reads it. Paths are the plugin's own.
"""

TITLE = "Incognito SQL"
REPOSITORY = "https://github.com/khodossss/incognito-sql"
AUTHOR = {"name": "khodossss", "url": "https://github.com/khodossss"}
CATEGORY = "Developer Tools"
SHORT = "Give AI access to your database"
DESCRIPTION = (
    "Let AI agents query your database. Values in columns you mark as personal are replaced "
    "with tokens or hidden before results reach the model."
)
LONG = (
    f"{DESCRIPTION} Open columns reach it as they are. Early version. For other people's data, "
    "use the closed installation."
)
MARKET = "Incognito SQL for Claude Code"
KEYWORDS = ["sql", "mcp", "data-privacy", "pii", "pseudonymization"]
ICON = "./assets/icon.png"


def codex_interface() -> dict[str, object]:
    """Return the `interface` of the Codex manifest."""
    return {
        "displayName": TITLE,
        "shortDescription": SHORT,
        "longDescription": LONG,
        "developerName": AUTHOR["name"],
        "category": CATEGORY,
        "websiteURL": REPOSITORY,
        "composerIcon": ICON,
        "logo": ICON,
    }
