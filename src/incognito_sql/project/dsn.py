"""Finding a declaration's DSN by its variable's name, read afresh on every look.

The project's own `.env` comes first: a demo or a database file written there is this
project's, even when the user's environment holds an older value under the same name.
Then the server's environment, then (Windows) the user's variable as stored now, so a
variable `secret` set after the client started is seen without a restart.
"""

import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from incognito_sql.envfile import EnvFileError, load_env_file

PROJECT, ENVIRONMENT, USER = "the project's .env", "the environment", "your user's variables"
FILE = "the file named in the call"


@dataclass(frozen=True)
class Found:
    """A DSN and where it was found (that name is safe to show; the DSN is not)."""

    dsn: str
    source: str


def find(
    name: str,
    env_file: Path | None,
    environ: Mapping[str, str],
    user: Callable[[str], str | None],
) -> Found | None:
    """Return the DSN named ``name``, or None when no place holds it."""
    if env_file is not None and env_file.exists():
        values: dict[str, str] = {}
        try:
            load_env_file(env_file, values)
        except EnvFileError:
            values = {}
        if values.get(name):
            return Found(values[name], PROJECT)
    if environ.get(name):
        return Found(environ[name], ENVIRONMENT)
    stored = user(name)
    return Found(stored, USER) if stored else None


def of_file(dialect: str, path: Path) -> str:
    """Return a database file's DSN; the file is not looked at (its path may be a network's)."""
    whole = Path(os.path.abspath(path)).as_posix()  # noqa: PTH100
    return f"{dialect}:///{whole.replace('%', '%25').replace('?', '%3F')}"


def user_value(name: str) -> str | None:
    """Return the user's variable ``name`` as stored now (Windows), else None."""
    if sys.platform != "win32":
        return None
    import winreg  # noqa: PLC0415 -- Windows only

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
    except OSError:
        return None
    return value if isinstance(value, str) and value else None


def keep(env_file: Path, name: str, value: str) -> None:
    """Add or replace ``name=value`` in the project's `.env` (only DSNs that are no secret).

    A line is the variable's however `load_env_file` reads it: spaces around the name, a BOM.
    """
    text = env_file.read_text(encoding="utf-8-sig") if env_file.exists() else ""
    kept = [line for line in text.splitlines() if line.partition("=")[0].strip() != name]
    kept.append(f"{name}={value}")
    env_file.write_text("\n".join(kept) + "\n", encoding="utf-8")
