"""The explained survivors, a line each, and the release they are compared with."""

import csv
import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from bench.mutation.source import function_of

EQUIVALENT, PROTECTION, FUNCTIONAL, UNPROVEN = "E", "P", "F", "U"
ENDLESS = "T"  # it hangs on the input of a test: a timeout is the only way that test can fail
# D: a text or a diagnosis, M: a change that does not matter, L: a limit of the method.
CLASSES = frozenset({EQUIVALENT, PROTECTION, FUNCTIONAL, UNPROVEN, ENDLESS, "D", "M", "L"})


@dataclass(frozen=True)
class Entry:
    """Why one survivor is left alive, who said so and who agreed without seeing it."""

    mutant: str
    fingerprint: str
    change: str
    cls: str
    proof: str
    reason: str
    by: str
    confirmed_by: str


@dataclass(frozen=True)
class Baseline:
    """What the last release left alive, and how good its tests were."""

    release: str
    functions: Mapping[str, str]
    survivors: frozenset[str]
    others: Mapping[str, int] = field(default_factory=dict)
    scores: Mapping[str, float] = field(default_factory=dict)


def read_registry(path: Path) -> dict[str, Entry]:
    """Read the registry; an entry without a class, a proof, a reason or an author is refused."""
    entries: dict[str, Entry] = {}
    with path.open(encoding="utf-8", newline="") as file:
        rows = csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE, strict=True)
        for number, row in enumerate(rows, start=2):
            entry = Entry(**{f.name: (row.get(f.name) or "").strip() for f in fields(Entry)})
            needed = (entry.mutant, entry.fingerprint, entry.proof, entry.reason, entry.by)
            if entry.cls not in CLASSES or not all(needed) or entry.mutant in entries:
                message = f"{path.name}:{number}: incomplete, repeated or of an unknown class"
                raise ValueError(message)
            entries[entry.mutant] = entry
    return entries


def confirmed(entry: Entry) -> bool:
    """Tell whether somebody else than its author looked at the entry."""
    return entry.confirmed_by not in ("", entry.by)


def in_force(entries: Mapping[str, Entry], functions: Mapping[str, str]) -> dict[str, Entry]:
    """Keep the entries whose function still has the code they were written for."""
    return {n: e for n, e in entries.items() if functions.get(function_of(n)) == e.fingerprint}


def read_baseline(path: Path) -> Baseline:
    """Read what `write_baseline` wrote."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return Baseline(**{**data, "survivors": frozenset(data["survivors"])})


def write_baseline(path: Path, baseline: Baseline) -> None:
    """Write the release's state, a line for each name, so that a change is readable."""
    data = {**asdict(baseline), "survivors": sorted(baseline.survivors)}
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
