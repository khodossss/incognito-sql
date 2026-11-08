"""Where a client keeps its user settings: under the home, unless a variable moved them."""

from collections.abc import Mapping
from pathlib import Path

# The client, the variable that moves its config folder, and that folder under the home
# without it.
_HOMES = {
    "claude-code": ("CLAUDE_CONFIG_DIR", Path(".claude")),
    "codex": ("CODEX_HOME", Path(".codex")),
    "opencode": ("XDG_CONFIG_HOME", Path(".config")),
}


def config_home(client: str, home: Path, env: Mapping[str, str]) -> tuple[Path, str | None]:
    """Return the client's config folder and the variable that moved it, None if none did.

    A path from the environment may hold anything pasted there: it is named by its variable.
    """
    variable, default = _HOMES[client]
    moved = env.get(variable)
    return (Path(moved), variable) if moved else (home / default, None)
