"""What the project server says: tool descriptions and next steps, safe for the model."""

from pathlib import Path

from incognito_sql import shell
from incognito_sql.setup.model import SCHEMES

NOT_ALLOWED = "the human has not allowed this project to open the declaration's database"

FIX = "Tell the human what the problem says; after it is fixed, call setup_status again."
READY = "Use describe, then query. Identifier values come back as links."
OFFER = (
    " The human can see values you cannot (identifier and closed columns) on the card "
    "page: tell them so in this answer, and offer to sign them in; on their yes, call "
    "open_cards, which signs them in on their own browser."
)
CLASSES = (
    "identifier: you get a token, the human sees the value on a card; open: both see the "
    "value; open_quasi: both see it, and it may identify a person in combination (city, "
    "birth date, postcode); closed: you see nothing, the human sees it on a card (free text, "
    "health and other special data); closed_hidden: nobody sees it (passwords, keys). A "
    "column left out is hidden like closed_hidden."
)
REVIEW = (
    "Go through the draft with the human, table by table; candidates are columns that look "
    f"personal. Each column gets one class. {CLASSES} Ask, too, which table holds people "
    "and its key, written `entities: [{table: <table>, pk: <key column>}]` (without it no "
    "person has a card), and the "
    "protection profile: strict for health, finance or strict audit; balanced (the "
    "default) for a CRM, orders, analytics; permissive for own or test data. Write the classes, "
    "`entities` and `protection:` into the declaration as the human decides; then call "
    "setup_status. Never ask for or show a value."
)

STATUS_TEXT = (
    "Say what incognito-sql has set up in this project (the declaration, where its DSN "
    "variable is found, whether the database opens) and the next step. Call it first, and "
    "again after each step; the client is restarted only where a step says so. "
    "`protection_notes`, if there, "
    "are for the human: tell them once; the profile is theirs to choose."
)
DEMO_TEXT = (
    "Write an invented SQLite shop and its declaration into this project's .incognito-sql "
    "folder, ready to query. Only when the project has no declaration yet."
)
DRAFT_TEXT = (
    "Write a declaration draft from the database's schema into this project's "
    ".incognito-sql folder (if one exists, list its contradictions instead). `dialect` is "
    "sqlite, duckdb, postgres, mysql or tsql. A database file: give `database_file` (its "
    "path; sqlite or duckdb). A server database: give `dsn_env`, the variable the human set "
    "with `secret`. The human allows each database once, in their own terminal; until then "
    "the answer is `not_allowed` with their command. Values are sampled to suggest personal "
    "columns, never returned."
)
CARDS_TEXT = (
    "Open the card page in the human's own browser, signed in, so they see the real values "
    "behind the links. The sign-in link is never returned to you."
)


def start(run: str, root: Path) -> str:
    """Return the first step of a project with nothing set up; ``run`` runs this release."""
    schemes = ", ".join(f"{d}: {s}" for d, s in SCHEMES.items())
    return (
        "Nothing is set up here. Ask the human which case is theirs. The demo: call "
        "create_demo. Their own database: first tell them about incognito-sql, 'An agent that "
        "can run commands or read files as your OS user can go around it.' In a file "
        "(SQLite, DuckDB): call "
        "draft_declaration with dialect and database_file; it answers with the command "
        "by which the human allows that file. On a server: ask the dialect and a variable "
        "name such as SHOP_DSN; the human runs, "
        f"in their own terminal, {_secret(run, 'SHOP_DSN', root)} "
        f"(schemes {schemes}); then call draft_declaration with dialect and dsn_env. "
        "Other people's personal data: that is the closed setup, a service under another "
        "OS user, which this server does not run; tell the human so."
    )


def _secret(run: str, name: str, root: Path) -> str:
    """Return the human's command that sets and allows a server database's variable.

    Linux and macOS keep no variable for the user: there it goes to a file outside the
    project, and the client gets it from the shell that starts it.
    """
    template = "'<scheme>://<user>:{password}@<host>:<port>/<database>'"
    project = shell.join(["--project", str(root)])
    command = f"{run} secret {name} --template {template} {project}"
    if shell.WINDOWS:
        return f"`{command}`"
    file = f"~/.config/incognito-sql/{name.lower()}.env"
    return (
        f"`{command} --env-file {file}`, then `set -a; . {file}; set +a` (also in their shell "
        "profile), and starts the client again from that terminal"
    )


def allow_step(run: str, name: str, root: Path, dialect: str, file: Path | None) -> str:
    """Return the human's step that lets this project open the database under ``name``.

    It says the same whether the variable is set or not: the agent chose the name.
    """
    project = shell.join(["--project", str(root)])
    if file is not None:
        words = shell.join([name, "--file", str(file), "--dialect", dialect])
        how = f"`{run} allow {words} {project}`"
    else:
        how = (
            f"`{run} allow {name} {project}` if {name} is set already; else, to set and allow "
            f"it, {_secret(run, name, root)}"
        )
    return (
        "The human has not allowed this project to open that database, and you cannot allow "
        f"it. They do it in their own terminal, after reading the address it shows: {how}. "
        "Then call this tool again. If they allowed it and the answer is the same, the client "
        "started with another address in that variable: they restart the client."
    )
