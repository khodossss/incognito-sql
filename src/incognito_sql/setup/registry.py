"""`server.json`: how the official MCP Registry describes this server to a client.

The client builds the command itself: the runtime arguments, then `incognito-sql@<version>`,
then `project`. So the MCP extra comes by `--with`: with `--from`, uvx would look for a
program called `incognito-sql@<version>`. No `registryBaseUrl` either: VS Code passes it to
uvx as a package index. The registry checks the owner by `MARK` in the README on PyPI.
"""

SERVER = "io.github.khodossss/incognito-sql"
MARK = f"<!-- mcp-name: {SERVER} -->"
FILE = "server.json"
_SCHEMA = "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json"
_PACKAGE = "incognito-sql"
_ICON = "https://raw.githubusercontent.com/khodossss/incognito-sql/main/plugin/assets/icon.png"


def manifest(release: str, repository: str) -> dict[str, object]:
    """Return the registry's entry of this release."""
    package = {
        "registryType": "pypi",
        "identifier": _PACKAGE,
        "version": release,
        "runtimeHint": "uvx",
        "runtimeArguments": [{"type": "named", "name": "--with", "value": f"{_PACKAGE}[mcp]"}],
        "packageArguments": [{"type": "positional", "value": "project"}],
        "transport": {"type": "stdio"},
    }
    return {
        "$schema": _SCHEMA,
        "name": SERVER,
        "title": "Incognito SQL",
        "description": "Let AI agents query your database. Columns you mark as personal come back "
        "as tokens or stay hidden.",
        "websiteUrl": repository,
        "icons": [{"src": _ICON, "mimeType": "image/png", "sizes": ["512x512"]}],
        "repository": {"url": repository, "source": "github"},
        "version": release,
        "packages": [package],
    }
