"""The `demo` command: an invented SQLite shop and its declaration, ready to connect.

Every row is invented; nothing comes from a live system.
"""

import shlex
import sqlite3
import sys
from contextlib import closing
from itertools import zip_longest
from pathlib import Path
from typing import TYPE_CHECKING

from incognito_sql import shell
from incognito_sql.connect.release import program

if TYPE_CHECKING:
    import argparse

EXIT_FAILED = 1
DSN_ENV = "DEMO_SHOP_DSN"
_SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, full_name TEXT, email TEXT, city TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, total REAL);
INSERT INTO customers VALUES
  (1, 'Mira Quellbrandt', 'mira.quellbrandt@example.test', 'Tellport'),
  (2, 'Oskar Vennholm', 'oskar.vennholm@example.test', 'Brindle'),
  (3, 'Ilse Marrowind', 'ilse.marrowind@example.test', 'Tellport'),
  (4, 'Tobin Arcwright', 'tobin.arcwright@example.test', 'Fenmouth');
INSERT INTO orders VALUES
  (10, 1, 240.0), (11, 1, 80.5), (12, 2, 310.0), (13, 3, 45.0), (14, 4, 120.0), (15, 4, 9.9);
"""
_DECLARATION = """# The demo shop: names and e-mails reach the model as tokens, cities as they are.
dsn_env: {dsn_env}
dialect: sqlite
protection: balanced
columns:
  customers:
    id: open
    full_name: identifier
    email: identifier
    city: open_quasi
  orders:
    id: open
    customer_id: open
    total: open
entities:
  - table: customers
    pk: id
"""


def declaration(dsn_env: str = DSN_ENV) -> str:
    """Return the demo's declaration, its DSN named by ``dsn_env``."""
    return _DECLARATION.format(dsn_env=dsn_env)


def write_shop(database: Path) -> None:
    """Write the invented shop into the new SQLite file ``database``."""
    with sqlite3.connect(database) as con:
        con.executescript(_SCHEMA)
    con.close()


def holds_only_the_demo(database: Path) -> bool:
    """Tell whether the SQLite file holds the invented shop and nothing else, row for row.

    The content is public, so where the file lies and who wrote it does not matter.
    """
    if not database.is_file():
        return False
    try:
        with (
            closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as con,
            closing(sqlite3.connect(":memory:")) as own,
        ):
            own.executescript(_SCHEMA)
            return all(a == b for a, b in zip_longest(con.iterdump(), own.iterdump()))
    except (sqlite3.Error, ValueError, OSError):  # no database, or text SQLite cannot decode
        return False


def add_demo_parser(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Register the `demo` subcommand."""
    demo = commands.add_parser("demo", help="write an invented SQLite shop and its declaration")
    demo.add_argument("folder", type=Path, help="folder for shop.db and shop.yaml")


def run_demo(folder: Path) -> int:
    """Write ``folder``/shop.db and shop.yaml; print the next steps."""
    database, config = folder / "shop.db", folder / "shop.yaml"
    taken = [p for p in (database, config) if p.exists()]
    if taken:
        sys.stderr.write(f"incognito-sql: the folder has {taken[0].name}; pick an empty one\n")
        return EXIT_FAILED
    try:
        folder.mkdir(parents=True, exist_ok=True)
        write_shop(database)
        config.write_text(declaration(), encoding="utf-8")
    except (OSError, sqlite3.Error) as exc:  # their text repeats the path
        sys.stderr.write(f"incognito-sql: cannot write the demo folder: {type(exc).__name__}\n")
        return EXIT_FAILED
    dsn = f"sqlite:///{database.resolve().as_posix()}"
    sys.stdout.write(
        f"Wrote {database} (invented customers and orders) and its declaration {config}.\n"
        "Next, set the DSN and print the entry of your MCP client (here Claude Code).\n"
        f"{_next(dsn, str(config.resolve()))}"
        "Run what it prints, start the client from the same terminal, and ask who spent the\n"
        "most: names come back as links, not values.\n"
    )
    return 0


def _next(dsn: str, config: str) -> str:
    """Return the lines to paste, under the name of the shell that takes them."""
    connect = [*program(), "connect", "claude-code", "--config", config]
    posix = f"  export {DSN_ENV}={shlex.quote(dsn)}\n  {shlex.join(connect)}\n"
    if not shell.WINDOWS:
        return f"In your shell:\n{posix}"
    value = shell.literal(dsn)
    return (
        f"In PowerShell:\n  $env:{DSN_ENV} = {value}\n  {shell.join(connect)}\n"
        f"Or in Git Bash:\n{posix}"
        "Only that terminal sees the variable. For a client started from elsewhere, set it for\n"
        "your user in PowerShell and restart the client; it stays until you remove it:\n"
        f"  [Environment]::SetEnvironmentVariable('{DSN_ENV}', {value}, 'User')\n"
    )
