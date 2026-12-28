"""What to tell the human when the database's driver is missing: one line, safe to show.

Only SQLite works without an extra. The driver is the human's to install, never this
server's: the message gives the command, and never repeats a DSN or a driver's own text.
"""

import subprocess
import sys
import tomllib
from importlib.util import find_spec
from pathlib import Path
from shutil import which
from typing import Literal, NamedTuple

from incognito_sql.connect.clients import DRIVERS
from incognito_sql.connect.release import release
from incognito_sql.core.db import DriverError
from incognito_sql.setup.model import SCHEMES

NAME = "incognito-sql"


class Driver(NamedTuple):
    """One database's driver: how to name it and its modules."""

    database: str
    packages: str
    modules: tuple[str, ...]


EXTRAS = {
    "postgres": Driver("PostgreSQL", "psycopg", ("psycopg", "psycopg_binary")),
    "mysql": Driver("MySQL", "PyMySQL", ("pymysql",)),
    "tsql": Driver("SQL Server", "pymssql", ("pymssql",)),
    "duckdb": Driver("DuckDB", "duckdb, duckdb-engine", ("duckdb", "duckdb_engine")),
}
_SCHEMES = {**SCHEMES, "duckdb": "duckdb"}


def driver_problem(exc: Exception) -> str | None:
    """Return what the human does about a driver that did not load; None for other failures."""
    if not isinstance(exc, DriverError):
        return None
    driver, expected = EXTRAS[exc.dialect], _SCHEMES[exc.dialect]
    named = f"the {driver.database} driver ({driver.packages})"
    scheme = f"the connection string for it begins with `{expected}://`"
    other_scheme = exc.scheme != expected
    if not all(map(_installed, driver.modules)):
        problem = f"{named} is not installed. {_install(exc.dialect)}"
        return f"{problem} Also, {scheme}: the one set now does not." if other_scheme else problem
    if other_scheme:
        return f"{named} is installed, but {scheme}, and the one set now does not"
    return f"{named} is installed but does not load ({exc.cause})"


def _install(dialect: str) -> str:
    """Return the command for the way this server was installed, and what follows it."""
    version, extra = release(), DRIVERS[dialect]
    if version is None:
        return f"Install the extra `{extra}` of {NAME} where this server runs, then restart it."
    where = "A person runs this in their own terminal"
    if not _run_by_uv():
        pip = "pip" if _installed("pip") else "uv pip"
        return (
            f"{where}, in the environment {NAME} is installed in (the same line in PowerShell, "
            f'bash or zsh): `{pip} install "{NAME}[{extra}]=={version}"`. Then restart what '
            "runs this server (the client, the service or the command) and try again."
        )
    kept = {extra, *_present(), *_earlier()}
    extras = ",".join(["mcp", *(e for e in DRIVERS.values() if e in kept)])
    return (
        f"{where} (the same line in PowerShell, bash or zsh): "
        f'`uv tool install "{NAME}[{extras}]=={version}"`. It replaces the set of drivers '
        "installed before, so keep every name in the brackets. Then close the client and "
        "start it again, and ask the agent to go on. If uv says a file is being used by "
        f"another process, close every client that runs {NAME} and repeat the line. "
        "`uv tool list --show-extras` shows the drivers installed. After an update of the "
        "plugin the drivers are installed again, for the new version: the server then gives "
        "the new line."
    )


def _installed(module: str) -> bool:
    return find_spec(module) is not None


def _present() -> set[str]:
    """Return the extras whose drivers this server has."""
    return {DRIVERS[d] for d, driver in EXTRAS.items() if _installed(driver.modules[0])}


def _earlier() -> set[str]:
    """Return the extras of the last `uv tool install`, perhaps of another version."""
    folder = _uv_dir("tool")
    if folder is None:
        return set()
    try:
        receipt = tomllib.loads((folder / NAME / "uv-receipt.toml").read_text("utf-8"))
        wanted = receipt["tool"]["requirements"]
        return {e for r in wanted if r["name"] == NAME for e in r.get("extras", ())}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):  # none, or another form
        return set()


def _run_by_uv() -> bool:
    """Tell whether `uvx` or `uv tool` made this environment: uv alone changes it."""
    here = Path(sys.prefix).resolve()
    folders = (_uv_dir("cache"), _uv_dir("tool"))
    return any(f is not None and here.is_relative_to(f.resolve()) for f in folders)


def _uv_dir(kind: Literal["cache", "tool"]) -> Path | None:
    uv = which("uv")
    # Windows looks in the current folder first, and that may be the agent's own project.
    if uv is None or not Path(uv).is_absolute():
        return None
    try:
        asked = subprocess.run(  # noqa: S603 -- uv itself, fixed words
            [uv, kind, "dir"],
            stdin=subprocess.DEVNULL,  # the server's own stdin is the client's
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            check=True,
        )
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    said = asked.stdout.strip()
    return Path(said) if said else None
