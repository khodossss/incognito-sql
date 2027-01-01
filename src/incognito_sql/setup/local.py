"""Cases where the client starts the server: the demo, an own database, several projects."""

from pathlib import Path

from incognito_sql.core.config import load_declaration
from incognito_sql.core.config.protection import DEFAULT, PRESETS
from incognito_sql.setup.common import CLIENT, DIALECT, PROBE, RESTART, VARIABLE, cards, connect
from incognito_sql.setup.model import FILE_DIALECTS, Answers, Case, Kind, Question, Step, Who, fill

_DEMO_CONFIG = "{folder}/shop.yaml"
_DEMO_ENV = "{folder}/demo.env"  # an invented DSN: no password in it
# The password stays out of the project and the agent's folder.
_OWN_ENV = "{config_home}/incognito-sql/{name}.env"


def _file(answers: Answers) -> bool:
    return answers.get("dialect") in FILE_DIALECTS


def _named_profile(answers: Answers) -> str | None:
    """Return the profile the config names; None if it names none or does not load."""
    try:
        decl = load_declaration(Path(fill("{config}", answers)))
    except Exception:  # noqa: BLE001 -- file, YAML or schema: nothing is chosen yet
        return None
    return decl.protection if "protection" in decl.model_fields_set else None


DEMO = Case(
    "demo",
    "to see it work first, on an invented shop",
    (
        CLIENT,
        Step(
            "folder",
            Who.AGENT,
            "An empty folder for the demo.",
            ask=Question("folder", "Folder for the demo?", Kind.PATH, default="incognito-demo"),
        ),
        Step(
            "demo",
            Who.AGENT,
            "Write the invented shop and its declaration.",
            run=("demo", "{folder}"),
            writes=("{folder}/shop.db", _DEMO_CONFIG),
        ),
        Step(
            "demo-dsn",
            Who.AGENT,
            "Keep DEMO_SHOP_DSN where the client's server reads it: for the user on "
            f"Windows, in {_DEMO_ENV} on Linux and macOS. Its value is invented, so the "
            "agent sets it itself.",
            run=("env", "DEMO_SHOP_DSN", "--file", "{folder}/shop.db"),
            writes=("the variable DEMO_SHOP_DSN",),
            env_file=_DEMO_ENV,
        ),
        *connect("--config", _DEMO_CONFIG, env_file=_DEMO_ENV),
        RESTART,
        PROBE,
        cards(_DEMO_CONFIG, _DEMO_ENV),
    ),
)

OWN = Case(
    "own",
    "your own database, the client starts the server (the convenient installation)",
    (
        CLIENT,
        DIALECT,
        Step(
            "folder",
            Who.AGENT,
            "The project folder; the config lives there.",
            ask=Question("folder", "Project folder?", Kind.PATH, default="."),
        ),
        Step(
            "name",
            Who.AGENT,
            "A short name: the config's file and the server's name in the client.",
            ask=Question("name", "Short name for this database?", Kind.TEXT, default="shop"),
        ),
        VARIABLE,
        Step(
            "file",
            Who.AGENT,
            "The database file; its DSN is kept in {var}. A file's path is no password, so "
            "this step is the agent's.",
            ask=Question("file", "Path to the database file?", Kind.PATH),
            run=("env", "{var}", "--file", "{file}", "--dialect", "{dialect}"),
            writes=("the variable {var}",),
            env_file=_OWN_ENV,
            when=_file,
            only="for a database file (sqlite, duckdb)",
        ),
        Step(
            "host",
            Who.AGENT,
            "Where the database server is. Its password is never asked for here: it is typed "
            "in step `password`.",
            ask=Question("host", "Host, port and database, e.g. db:5432/shop?", Kind.TEXT),
            when=lambda a: not _file(a),
            only="for a database server",
        ),
        Step(
            "user",
            Who.AGENT,
            "The database login the server uses: a read-only one.",
            ask=Question("user", "Database login (read-only)?", Kind.TEXT),
            when=lambda a: not _file(a),
            only="for a database server",
        ),
        Step(
            "password",
            Who.HUMAN,
            "The human runs this in their own terminal, types the password there and, having "
            "read the address it shows, lets this config open the database; the password "
            "never passes through the chat. On Windows, then restart the client and go on "
            "from step `init` (`incognito-sql guide --case own --from init`). On Linux and "
            f"macOS it goes to {_OWN_ENV}, readable by the user only, outside the project.",
            run=(
                "secret",
                "{var}",
                "--template",
                "{scheme}://{user}:{{password}}@{host}",
                "--config",
                "{config_whole_path}",
            ),
            writes=("the variable {var}",),
            env_file=_OWN_ENV,
            when=lambda a: not _file(a),
            only="for a database server",
        ),
        Step(
            "allow",
            Who.HUMAN,
            "The human runs this in their own terminal, reads which file it shows and says "
            "yes. The agent cannot do it for them.",
            run=("allow", "{var}", "--config", "{config_whole_path}"),
            env_file=_OWN_ENV,
            when=_file,
            only="for a database file (sqlite, duckdb)",
        ),
        Step(
            "init",
            Who.AGENT,
            "Write the scaffold: every column hidden, candidates marked PII? by name or a "
            "local sample. No value is printed.",
            run=("init", "--dsn-env", "{var}", "--dialect", "{dialect}", "--out", "{config}"),
            writes=("{config}",),
            env_file=_OWN_ENV,
        ),
        Step(
            "columns",
            Who.AGENT,
            "For each column of {config}, a class (identifier, open, open_quasi, closed, "
            "closed_hidden), "
            "and the tables whose rows are people: init's suggestion, confirmed or changed "
            "by the human, then written into {config}.",
            ask=Question(
                "columns",
                "Class of each column?",
                Kind.COLUMNS,
                hint="the scaffold's columns, with the class init suggests",
            ),
            writes=("{config}",),
        ),
        Step(
            "protection",
            Who.AGENT,
            "The protection profile; one {config} names already stays unless the human "
            "changes it. For other people's personal data take the closed case instead.",
            ask=Question(
                "protection",
                "Protection profile?",
                Kind.CHOICE,
                tuple(PRESETS),
                default=DEFAULT,
                chosen=_named_profile,
            ),
            run=("set", "{config}", "protection", "{protection}"),
            writes=("{config}",),
        ),
        Step(
            "recheck",
            Who.AGENT,
            "Run init again: it lists contradictions. Settle each with the human.",
            run=("init", "--dsn-env", "{var}", "--dialect", "{dialect}", "--out", "{config}"),
            done="contradictions: 0",
            env_file=_OWN_ENV,
        ),
        *connect("--config", "{config}", "--name", "{name}", env_file=_OWN_ENV),
        RESTART,
        Step(
            "check",
            Who.AGENT,
            "The verdict, and what it means: convenient = an agent with a shell can go "
            "around the server.",
            run=("check", "--config", "{config}"),
            done="profile: convenient",
            env_file=_OWN_ENV,
        ),
        PROBE,
        cards("{config}", _OWN_ENV),
    ),
)
