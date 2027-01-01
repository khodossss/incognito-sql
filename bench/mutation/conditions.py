"""Whether finished runs still speak for this checkout: made alike, and only texts changed since.

A run is of a commit. It stays good for a later one while the code, the tests, the
dependencies, the settings and the way mutants are made are the same: what may differ are
the texts for people and the verdict's own data, which no mutant is made of.
"""

import json
import subprocess
from collections.abc import Sequence
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEXTS = ("*.md", "docs/*")  # a name without a folder, and all under docs/
VERDICT = ("tools/mutation/*.tsv", "tools/mutation/*.json")
SAME = ("commit", "tree", "parts", "children", "memory")


def problems(runs: Sequence[Path], repeats: Sequence[Path] = (), root: Path = ROOT) -> list[str]:
    """Say why the runs may not be used for this checkout; rounds are of chosen mutants only."""
    folders = [*runs, *repeats]
    notes = [folder / "run.jsonl" for folder in folders]
    if missing := [note for note in notes if not note.exists()]:
        return [f"{note.parent.name}: what it was a run of is not recorded" for note in missing]
    told = [[json.loads(line) for line in n.read_text("utf-8").splitlines()] for n in notes]
    wrong = [
        f"{folder.name}: did not end well"
        for folder, lines in zip(folders, told, strict=True)
        if lines[-1].get("code") != 0 or lines[-1].get("killed_for_memory") != 0
    ]
    if len({lines[0].get("started") for lines in told}) < len(told):
        wrong.append("one run is given twice")
    wrong += [
        f"the runs differ in {key}"
        for key in SAME
        for lines in (told[: len(runs)] if key == "parts" else told)
        if any(line.get(key) != told[0][0].get(key) for line in lines)
    ]
    if wrong:
        return sorted(set(wrong))
    return [f"changed since the runs: {n}" for n in changed(told[0][0]["commit"], root)]


def changed(commit: str, root: Path) -> list[str]:
    """Return the files that differ from the commit and are neither texts nor verdict data."""
    names: list[str] = []
    for ask in (
        ("diff", "--no-renames", "--name-only", commit),
        ("ls-files", "--others", "--exclude-standard"),  # new files no commit knows
    ):
        git = ["git", "-c", "core.quotepath=false", *ask]
        done = subprocess.run(git, cwd=root, check=False, capture_output=True, text=True)  # noqa: S603
        if done.returncode:
            return [f"commit {commit[:9]} is not here"]
        names += done.stdout.splitlines()
    return [name for name in names if not _harmless(name)]


def commit_of(run: Path) -> str:
    """Return the commit a run was made of, "" when it is not recorded."""
    note = run / "run.jsonl"
    return (
        str(json.loads(note.read_text("utf-8").splitlines()[0])["commit"]) if note.exists() else ""
    )


def _harmless(name: str) -> bool:
    top = "/" not in name and fnmatch(name, TEXTS[0])
    return top or any(fnmatch(name, pattern) for pattern in (*TEXTS[1:], *VERDICT))
