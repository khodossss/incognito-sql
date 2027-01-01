"""`incognito-sql allow` and `revoke`: the human's own word on which database a project opens.

`allow` reads its answer from the human's terminal and refuses without one, as `secret`
does. What it signs is the address it has just shown, not one read again.
"""

import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from incognito_sql.allow.address import NoAddressError, address
from incognito_sql.allow.grants import Grants, service_file, user_file
from incognito_sql.connect.clients import valid_variable
from incognito_sql.core.tokens.crypto import load_key
from incognito_sql.envfile import EnvFileError, take_env_file
from incognito_sql.project import dsn as dsns
from incognito_sql.project.place import Place
from incognito_sql.setup.model import FILE_DIALECTS

if TYPE_CHECKING:
    import argparse

EXIT_FAILED = 1
EXIT_USAGE = 2
Ask = Callable[[str], str]  # `input`, for a test to stand in for


@dataclass(frozen=True)
class Whose:
    """The config that gets the permission, and the file the permission is kept in."""

    config: Path
    grants: Grants
    env_file: Path | None  # the project's own `.env`; none for a config named by itself

    @classmethod
    def of(cls, args: "argparse.Namespace") -> "Whose | None":
        """Return whose permission the arguments mean; None when they name neither.

        Ask before an --env-file is read: it must not choose the user's folder.
        """
        if args.project is not None:
            place = Place(args.project.absolute())
            return cls(place.config, Grants(user_file()), place.env_file)
        if args.config is None:
            return None
        config = args.config.absolute()
        service = getattr(args, "service", False)
        grants = Grants(service_file(config), config) if service else Grants(user_file())
        return cls(config, grants, None)


def add_whose(cmd: "argparse.ArgumentParser", *, required: bool) -> None:
    """Add the arguments that name the project or the config."""
    whose = cmd.add_mutually_exclusive_group(required=required)
    whose.add_argument("--project", type=Path, help="the project's folder (the plugin's setup)")
    whose.add_argument("--config", type=Path, help="the config that `serve` or `service` runs")


def add_allow_parsers(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Register the `allow` and `revoke` subcommands."""
    allow = commands.add_parser("allow", help="let a project open a database, in your terminal")
    allow.add_argument("--file", type=Path, help="a database file (default: the variable's value)")
    allow.add_argument("--dialect", choices=FILE_DIALECTS, default="sqlite", help="with --file")
    allow.add_argument("--env-file", type=Path, help="KEY=VALUE secrets for unset variables")
    revoke = commands.add_parser("revoke", help="take back what `allow` gave")
    for cmd in (allow, revoke):
        cmd.add_argument("name", help="the variable's NAME, e.g. SHOP_DSN")
        add_whose(cmd, required=True)
        cmd.add_argument("--service", action="store_true", help="for `service`, with --config")


def run_allow(args: "argparse.Namespace", ask: Ask | None) -> int:
    """Show the address and keep the permission if the human says yes; ``ask`` None: no terminal."""
    problem = _usage(args)
    if problem:
        return _fail(problem, EXIT_USAGE)
    if ask is None:
        return _fail("allow asks in your own terminal, and there is none here", EXIT_FAILED)
    whose = Whose.of(args)
    if whose is None:  # argparse has required one
        return EXIT_USAGE
    try:
        if args.env_file is not None:
            take_env_file(args.env_file, os.environ, args.name)
    except EnvFileError as exc:
        return _fail(str(exc), EXIT_USAGE)
    if args.file is not None:
        found: dsns.Found | None = dsns.Found(dsns.of_file(args.dialect, args.file), dsns.FILE)
    else:
        found = dsns.find(args.name, whose.env_file, os.environ, dsns.user_value)
    if found is None:
        return _fail(f"{args.name} is not set here; set it with `secret`", EXIT_FAILED)
    return confirm(whose, args.name, found, ask)


def run_revoke(args: "argparse.Namespace") -> int:
    """Take the permission back."""
    problem = _usage(args)
    whose = Whose.of(args)
    if problem or whose is None:
        return _fail(problem, EXIT_USAGE)
    try:
        gone = whose.grants.revoke(whose.config, args.name)
    except OSError as exc:  # the type only: its text repeats the path
        return _fail(f"cannot change the permissions: {type(exc).__name__}", EXIT_FAILED)
    if not gone:
        return _fail(f"nothing was allowed under {args.name}", EXIT_FAILED)
    sys.stderr.write(
        f"incognito-sql: {args.name} is no longer allowed. Restart a client that uses "
        "`serve`, and the service: they asked when they started\n"
    )
    return 0


def confirm(whose: Whose, name: str, found: dsns.Found, ask: Ask) -> int:
    """Show what would be opened and by whom; keep the permission on a `yes`."""
    try:
        where = address(found.dsn)
        key = load_key()
    except (NoAddressError, RuntimeError, ValueError) as exc:  # fixed, safe lines
        return _fail(str(exc), EXIT_FAILED)
    lines = [*where.shown, f"name:     {name}, from {found.source}", f"for:      {whose.config}"]
    sys.stderr.write("Allow the AI agent's server to open this database?\n")
    sys.stderr.write("".join(f"  {line}\n" for line in lines))
    try:
        said = ask("Type yes to allow: ")
    except EOFError:  # a terminal that answers nothing
        said = ""
    if said.strip().lower() != "yes":
        return _fail("nothing was allowed", EXIT_FAILED)
    try:
        whose.grants.add(key, whose.config, name, where)
    except OSError as exc:  # the type only: its text repeats the path
        return _fail(f"cannot keep the permission: {type(exc).__name__}", EXIT_FAILED)
    sys.stderr.write(f"incognito-sql: allowed; `revoke {name}` takes it back\n")
    return 0


def _usage(args: "argparse.Namespace") -> str:
    if not valid_variable(args.name):  # a value, perhaps: never repeat it
        return f"{args.command} takes a variable's NAME in upper case (e.g. SHOP_DSN)"
    if args.service and args.config is None:
        return "--service goes with --config"
    return ""


def _fail(message: str, code: int) -> int:
    sys.stderr.write(f"incognito-sql: {message}\n")
    return code
