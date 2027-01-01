"""The setup's steps as data: a case is a list of steps, each a question, a command, a doer.

Two faces read the same data: `guide` prints it for an agent, the wizard walks a human
through it in a terminal. Neither holds steps of its own.
"""

import os
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

Answers = dict[str, str | list[str]]  # never a secret: a secret step keeps only its NAME

# Linux and macOS keep no variable for the user: there a step's secrets go to a file.
POSIX = sys.platform != "win32"


class Who(StrEnum):
    """Who does a step."""

    AGENT = "agent"
    HUMAN = "human"  # in the human's own terminal or client, never through the chat
    ADMIN = "admin"  # the human, as an administrator


class Refused(Exception):  # noqa: N818 -- a step refuses: said as is
    """A step's ``act`` did not do its part; the message repeats no path and no value."""


class Kind(StrEnum):
    """What answer a question takes."""

    CHOICE = "choice"
    YESNO = "yesno"
    TEXT = "text"
    PATH = "path"
    COLUMNS = "columns"  # a class for each column of the scaffold
    NONE = "none"  # an action only: the doer says when it is done


Options = tuple[str, ...] | Callable[[Answers], Sequence[str]]


@dataclass(frozen=True)
class Question:
    """What a step asks; ``hint`` says in words where callable options come from."""

    id: str
    text: str
    kind: Kind
    options: Options | None = None
    default: str | None = None
    hint: str = ""
    valid: Callable[[str], bool] | None = None  # an answer it refuses is asked again
    chosen: Callable[[Answers], str | None] | None = None  # by an earlier setup: kept on Enter

    def choices(self, answers: Answers) -> Sequence[str]:
        """Return the options given the answers so far."""
        if self.options is None:
            return ()
        return self.options(answers) if callable(self.options) else self.options


@dataclass(frozen=True)
class Step:
    """One step: who does it, what is said or asked, and the command of this CLI it runs.

    ``run`` is the argv of an `incognito-sql` command, its words templates over the
    answers (``{client}``); a step outside this CLI (an OS account, a restart) has none
    and says what to do; its ``act``, if any, does it in process for the wizard (the agent
    follows ``say``). ``when`` skips the step unless it holds for the answers; ``platform``
    keeps it to one side, ``posix`` (Linux and macOS) or ``windows``. ``env_file`` names
    the file a command keeps or reads its variables in where the OS keeps none for the
    user: there the command gets ``--env-file`` with it. ``then`` is what the wizard asks
    after the command did its part, when the command only prints what is run next.
    """

    id: str
    who: Who
    say: str
    ask: Question | None = None
    run: tuple[str, ...] | None = None
    writes: tuple[str, ...] = ()
    done: str = ""
    when: Callable[[Answers], bool] | None = None
    only: str = ""  # ``when`` in words, for the guide
    act: Callable[[Answers], None] | None = None  # what it does in process with no command
    platform: str = ""  # posix | windows; both when empty
    env_file: str = ""
    then: str = ""

    def applies(self, answers: Answers, *, posix: bool = False) -> bool:
        """Tell whether the step runs for these answers on this side (``posix``)."""
        return self.on(posix=posix) and (self.when is None or self.when(answers))

    def on(self, *, posix: bool) -> bool:
        """Tell whether the step belongs to this side at all."""
        return self.platform in ("", side(posix=posix))


@dataclass(frozen=True)
class Case:
    """A way to set the server up: its name, when to choose it, and its steps."""

    name: str
    choose_when: str
    steps: tuple[Step, ...]


SCHEMES = {"postgres": "postgresql+psycopg", "mysql": "mysql+pymysql", "tsql": "mssql+pymssql"}
FILE_DIALECTS = ("sqlite", "duckdb")


def _derived(values: dict[str, str]) -> dict[str, str]:
    """Return the slots the answers imply: the DSN's scheme, the config's path."""
    out: dict[str, str] = {}
    if values.get("dialect") in SCHEMES:
        out["scheme"] = SCHEMES[values["dialect"]]
    if "folder" in values and "name" in values:
        out["config"] = f"{values['folder']}/{values['name']}.yaml"
    if "config" in values or "config" in out:
        config = values.get("config") or out["config"]
        # For the human, whose terminal may stand in another folder.
        out["config_whole_path"] = Path(os.path.abspath(config)).as_posix()  # noqa: PTH100
        out["before"] = config.removesuffix(".yaml") + ".before.yaml"
    out["config_home"] = os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config").as_posix()
    return out


class _Fill(dict[str, str]):
    def __missing__(self, key: str) -> str:
        return f"<{key}>"  # not answered yet: the guide shows the slot


def fill(text: str, answers: Answers) -> str:
    """Fill ``{name}`` slots from the answers; an unanswered slot stays ``<name>``."""
    values = {k: " ".join(v) if isinstance(v, list) else v for k, v in answers.items()}
    return text.format_map(_Fill({**_derived(values), **values}))


def side(*, posix: bool) -> str:
    """Return the name of a ``Step.platform``: ``posix`` or ``windows``."""
    return "posix" if posix else "windows"


def render(step: Step, answers: Answers, *, posix: bool = False) -> list[str] | None:
    """Return the step's argv for these answers, or None for a step outside this CLI.

    On Linux and macOS (``posix``) a step with an ``env_file`` names it to the command.
    """
    if step.run is None:
        return None
    argv = [fill(word, answers) for word in step.run]
    if posix and step.env_file:
        argv += ["--env-file", fill(step.env_file, answers)]
    return argv
