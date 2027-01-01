"""A DSN as the address of a database: what is signed, and what the human is shown.

Two DSNs are one address when only the password differs. What the driver would take from
somewhere else than the DSN (a service file, a password file, an option file, an ODBC
string) has no address here: nobody could tell what such a permission opens.
"""

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.engine import URL, make_url

from incognito_sql.allow.drivers import TAKEN
from incognito_sql.allow.shown import others, plain, server_lines

_DIALECTS = {
    "sqlite": "sqlite",
    "duckdb": "duckdb",
    "postgresql": "postgres",
    "mysql": "mysql",
    "mariadb": "mysql",
    "mssql": "tsql",
}
_FILES = ("sqlite", "duckdb")
_PASSWORDS = frozenset({"password", "passwd"})
_DEVICE = re.compile(r"[\\/]{3}|[\\/]{2}[?.]([\\/]|$)|[\\/]\?\?[\\/]")


_TWICE = ("//", "\\\\", "/\\", "\\/")


class NoAddressError(Exception):
    """The DSN names no address a human could allow; the message repeats nothing of it."""


@dataclass(frozen=True)
class Address:
    """One database: its dialect, the text to sign and the lines to show; never a password.

    ``opens`` is the DSN to open: a local file by the place its links led to when it was
    checked, so that no spelling can open another file than the one signed.
    """

    dialect: str
    signed: str
    shown: tuple[str, ...]
    opens: str


def address(dsn: str) -> Address:
    """Return the address a DSN names; NoAddressError when it names none.

    Nothing is opened. A local file's links are followed: a link put in later is another address.
    """
    try:
        url = make_url(dsn)
        dialect = _DIALECTS[url.get_backend_name()]
        query = {k: v if isinstance(v, str) else ", ".join(v) for k, v in url.query.items()}
    except Exception:  # noqa: BLE001 -- the parser's own text quotes the DSN
        msg = "the variable holds no database address of a known kind"
        raise NoAddressError(msg) from None
    if any("\0" in str(v) for v in (*url.translate_connect_args().values(), *query.values())):
        msg = "the address holds a NUL character, at which a driver would cut it"
        raise NoAddressError(msg)
    if dialect in _FILES and "?" in dsn and not url.query:  # the parser dropped the rest
        msg = "after `?` the address holds no `name=value`; write a `?` of a file's name as %3F"
        raise NoAddressError(msg)
    if dialect == "sqlite":
        return _file(dialect, url, {})  # its engine takes nothing but the path
    if url.drivername not in TAKEN:
        msg = f"the address must name one of these drivers: {', '.join(sorted(TAKEN))}, sqlite"
        raise NoAddressError(msg)
    for name in query.keys() - TAKEN[url.drivername]:
        which = f"`{name}`" if re.fullmatch(r"[a-z_]{1,30}", name) else "a parameter"
        msg = f"{which} after `?` cannot be allowed; docs/threat-model.md lists those that can"
        raise NoAddressError(msg)
    query = {k: v for k, v in query.items() if k not in _PASSWORDS}
    if dialect in _FILES:
        return _file(dialect, url, query)
    parts = [url.drivername, url.username, url.host, url.port, url.database, sorted(query.items())]
    return Address(dialect, json.dumps([dialect, *parts]), server_lines(dialect, url, query), dsn)


def is_network_path(path: str) -> bool:
    """Tell whether a path names another machine: touching it may sign in there."""
    return os.name == "nt" and path[:2].replace("\\", "/") == "//"


def _file(dialect: str, url: URL, query: Mapping[str, str]) -> Address:
    if not url.database or url.database == ":memory:" or url.host or url.username:
        msg = "the address names no database file"
        raise NoAddressError(msg)
    if ".." in url.database.replace("\\", "/").split("/"):  # through a link it leads elsewhere
        msg = "write the database file's path without `..`"
        raise NoAddressError(msg)
    # Windows's other spelling of a local path; to SQLite `//localhost/` is one everywhere.
    if _DEVICE.match(url.database) or (dialect == "sqlite" and url.database[:2] in _TWICE):
        msg = "write the database file's path from its drive's letter or a single `/`"
        raise NoAddressError(msg)
    remote = dialect == "duckdb" and url.database.lower().startswith(("md:", "motherduck:"))
    # A relative one would mean the server's folder, not the human's.
    if not remote and not Path(url.database).is_absolute():
        msg = "write the database file's whole path"
        raise NoAddressError(msg)
    path = url.database if remote else os.path.normcase(os.path.normpath(url.database))
    # A network path is not contacted: to touch it may sign in there.
    found = path if remote or is_network_path(path) else os.path.realpath(url.database)
    real = os.path.normcase(found)
    leads = () if real == path else (f"leads to: {plain(real)}",)
    if is_network_path(path):
        leads = ("on a network share: links there are not followed",)
    lines = (f"system:   {dialect}", f"file:     {plain(path)}", *leads, *others(query))
    opens = url if remote or is_network_path(real) else url.set(database=Path(found).as_posix())
    text = opens.render_as_string(hide_password=False)
    if make_url(text).database != opens.database:
        msg = "the database file's path holds characters an address cannot"
        raise NoAddressError(msg)
    return Address(dialect, json.dumps([dialect, path, found, sorted(query.items())]), lines, text)
