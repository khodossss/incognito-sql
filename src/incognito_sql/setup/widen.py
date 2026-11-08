"""The change case's confirmation: what a new declaration opens, and putting it back."""

import shutil
from pathlib import Path

from incognito_sql.core.config import load_declaration
from incognito_sql.diff.changes import changes
from incognito_sql.diff.kinds import WIDENED
from incognito_sql.problems import quiet_problem
from incognito_sql.setup.model import Answers, Refused, fill

YES = "yes"


def widenings(before: Path, after: Path) -> list[str]:
    """Return each WIDENED line of the diff from ``before`` to ``after``.

    None when either does not load: `put_back_unless_confirmed` puts the config back.
    """
    try:
        found = changes(load_declaration(before), load_declaration(after))
    except Exception:  # noqa: BLE001 -- file, YAML or schema: the confirmation says which
        return []
    return [c.line() for c in found if c.kind == WIDENED]


def put_back_unless_confirmed(answers: Answers) -> None:
    """Restore the config from its copy unless every WIDENED line was confirmed.

    Raises ``Refused`` once it is restored if either does not load: what it opens is unknown.
    """
    before, config = Path(fill("{before}", answers)), Path(fill("{config}", answers))
    problem = _problem(before, "copy") or _problem(config, "changed config")
    said = answers.get("widened", [])
    said = [said] if isinstance(said, str) else said
    if problem is not None or any(answer != YES for answer in said):
        shutil.copyfile(before, config)
    if problem is not None:
        msg = f"{problem}; the config is put back from its copy."
        raise Refused(msg)


def _problem(path: Path, which: str) -> str | None:
    try:
        load_declaration(path)
    except Exception as exc:  # noqa: BLE001 -- file, YAML or schema: any is a bad config
        return f"The {which} does not load ({quiet_problem(exc)})"
    return None
