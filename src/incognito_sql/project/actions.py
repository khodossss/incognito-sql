"""The setup the agent runs through the project server: the demo, and a declaration draft.

Each writes into the project's `.incognito-sql` folder only, and answers in words safe
for the model: paths, names of tables and columns, counts; never a DSN or a value.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from incognito_sql.connect.clients import valid_variable
from incognito_sql.core.config import load_declaration
from incognito_sql.core.db import DIALECTS
from incognito_sql.demo import declaration, write_shop
from incognito_sql.init.report import contradictions, reason
from incognito_sql.init.run import StepError, inspect_database
from incognito_sql.init.scaffold import scaffold
from incognito_sql.problems import quiet_problem
from incognito_sql.project import dsn as dsns
from incognito_sql.project.place import FIRST_PORT, PORTS, Place
from incognito_sql.setup.model import FILE_DIALECTS
from incognito_sql.web.run import bind_local

DEMO_DSN = "INCOGNITO_DEMO_DSN"
FILE_DSN = "INCOGNITO_DB_DSN"


class ActionError(Exception):
    """The action did not run; the message is one safe line."""


class NotAllowed(Exception):  # noqa: N818 -- a state the agent is told, not a failure
    """The human has not allowed the project to open the database under ``name``."""

    def __init__(self, name: str) -> None:
        """Hold the variable's name."""
        super().__init__(name)
        self.name = name


@dataclass(frozen=True)
class Draft:
    """What `draft_declaration` did: the file, and its text or the contradictions found."""

    path: Path
    written: bool
    text: str
    found: list[str]


def free_port(place: Place, taken: Callable[[int], bool] | None = None) -> int:
    """Return the first free cards port from this project's own starting point."""
    busy = taken or _busy
    start = place.first_port() - FIRST_PORT
    for step in range(PORTS):
        port = FIRST_PORT + (start + step) % PORTS
        if not busy(port):
            return port
    msg = "no free port for the cards"
    raise ActionError(msg)


def _busy(port: int) -> bool:
    sock = bind_local(port)
    if sock is None:
        return True
    sock.close()
    return False


def create_demo(place: Place, port: int) -> Path:
    """Write the invented shop and its declaration into the project; return the declaration."""
    if place.config.exists():
        msg = "the project has a declaration already: the demo would replace it"
        raise ActionError(msg)
    try:
        place.prepare()
        place.demo.parent.mkdir(parents=True, exist_ok=True)
        if place.demo.exists():
            place.demo.unlink()
        write_shop(place.demo)
        dsns.keep(place.env_file, DEMO_DSN, f"sqlite:///{place.demo.resolve().as_posix()}")
        text = declaration(DEMO_DSN) + f"web_port: {port}\n"
        place.config.write_text(text, encoding="utf-8")
    except OSError as exc:  # its text repeats the path
        msg = f"cannot write the demo: {type(exc).__name__}"
        raise ActionError(msg) from None
    return place.config


def draft_declaration(  # noqa: PLR0913 -- the tool's own arguments
    place: Place,
    port: int,
    dialect: str,
    *,
    dsn_env: str | None,
    database_file: Path | None,
    find: Callable[[str, str, str | None], dsns.Found | None],
    sample: bool = True,
) -> Draft:
    """Write a declaration draft from the database's schema, or list its contradictions.

    ``find`` returns the DSN of a variable, or the one given, if the project may open it.
    Raises ``NotAllowed`` otherwise, before the database or the file is touched.
    """
    if dialect not in DIALECTS:
        msg = f"dialect is one of {', '.join(DIALECTS)}"
        raise ActionError(msg)
    name, asked = _asked(dialect, dsn_env, database_file)
    try:
        opens = find(name, dialect, asked)
    except (RuntimeError, ValueError) as exc:  # the key's fixed, safe lines
        raise ActionError(str(exc)) from None
    if opens is None:
        raise NotAllowed(name)
    dsn = opens.dsn
    try:
        catalog, samples, missed = inspect_database(dsn, dialect, use_sample=sample)
    except StepError as exc:
        raise ActionError(str(exc)) from None
    if place.config.exists():
        try:
            decl = load_declaration(place.config)
        except Exception as exc:  # noqa: BLE001 -- file, YAML or schema: any is a bad config
            msg = f"the declaration cannot be read: {quiet_problem(exc)}"
            raise ActionError(msg) from None
        return Draft(place.config, False, "", contradictions(decl, samples))  # noqa: FBT003
    text = scaffold(catalog, samples, missed=missed, dsn_env=name, dialect=dialect)
    text += f"web_port: {port}\n"
    try:
        place.prepare()
        if asked is not None:  # as it was allowed; kept only with the draft that names it
            dsns.keep(place.env_file, name, asked)
        place.config.write_text(text, encoding="utf-8")
    except OSError as exc:
        msg = f"cannot write the declaration: {type(exc).__name__}"
        raise ActionError(msg) from None
    found = [
        f"{t}.{c}: {why}"
        for t, cols in catalog.columns.items()
        for c in cols
        if (why := reason(t, c, samples)) is not None
    ]
    return Draft(place.config, True, text, found)  # noqa: FBT003


def _asked(dialect: str, dsn_env: str | None, database_file: Path | None) -> tuple[str, str | None]:
    """Return the variable's name and, for a database file, its DSN; nothing is looked up."""
    if dsn_env is not None and not valid_variable(dsn_env):  # a DSN, perhaps: never repeated
        msg = "dsn_env takes a variable's NAME in upper case (e.g. SHOP_DSN)"
        raise ActionError(msg)
    if database_file is not None:
        if dialect not in FILE_DIALECTS:
            msg = "database_file is for sqlite or duckdb; other databases take dsn_env"
            raise ActionError(msg)
        return dsn_env or FILE_DSN, dsns.of_file(dialect, database_file)
    if not dsn_env:
        msg = "give dsn_env, the variable the human set with `secret`, or database_file"
        raise ActionError(msg)
    return dsn_env, None
