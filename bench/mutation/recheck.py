"""The blind second look at the registry: what was drawn, and what a wrong entry asks for.

    uv run python -m bench.mutation.recheck --registry R.tsv --seed <commit> [--count 30]

prints a draw for a reviewer who is not told the classes: every critical module with an entry
in force gives one, more than the count if there are more modules, and the rest are drawn from
all of them. The seed is the commit of the runs, so nobody picks it, and the verdict draws again
and asks for an answer to each. The answers are kept in ``recheck.tsv``. An entry of a wrong
class, too mild or too strict, opens the class: every entry of it is looked at again.
"""

import argparse
import csv
import random
import sys
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields
from pathlib import Path

from bench.mutation.measure import critical
from bench.mutation.registry import (
    CLASSES,
    ENDLESS,
    EQUIVALENT,
    FUNCTIONAL,
    PROTECTION,
    UNPROVEN,
    Entry,
    in_force,
    read_registry,
)
from bench.mutation.source import fingerprints, function_of, module_of

COUNT = 30


@dataclass(frozen=True)
class Look:
    """One answer: the class an entry had, and the one the second reviewer gave blindly."""

    release: str
    mutant: str
    fingerprint: str
    first: str
    second: str
    by: str
    reason: str


def read_looks(path: Path, release: str) -> dict[str, Look]:
    """Read the answers of one release; an incomplete or repeated one is refused."""
    looks: dict[str, Look] = {}
    with path.open(encoding="utf-8", newline="") as file:
        rows = csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE, strict=True)
        for number, row in enumerate(rows, start=2):
            look = Look(**{f.name: (row.get(f.name) or "").strip() for f in fields(Look)})
            if not all(vars(look).values()) or not {look.first, look.second} <= CLASSES:
                message = f"{path.name}:{number}: incomplete or of an unknown class"
                raise ValueError(message)
            if look.release == release and looks.setdefault(look.mutant, look) != look:
                message = f"{path.name}:{number}: a second answer for one mutant"
                raise ValueError(message)
    return looks


def too_mild(first: str, second: str) -> bool:
    """Tell whether the first class hid something: a gap, or a change called no change."""
    gaps = {PROTECTION, FUNCTIONAL, UNPROVEN}
    if first in {second, PROTECTION}:  # nothing is stricter than a gap in the protection
        return False
    return second in gaps or first in {EQUIVALENT, ENDLESS}


def problems(entries: Mapping[str, Entry], looks: Mapping[str, Look], seed: str) -> list[str]:
    """Say what the second look still lacks; ``entries`` are those in force."""
    valid = {
        n: look
        for n, look in looks.items()
        if n in entries
        and look.fingerprint == entries[n].fingerprint
        and look.by not in {entries[n].by, entries[n].confirmed_by}
    }
    wrong = [
        f"{e.mutant}: drawn by the commit, no independent answer"
        for e in draw(entries, seed)
        if e.mutant not in valid
    ]
    opened = {look.first for look in looks.values() if look.first != look.second}
    wrong += [
        f"{n}: its class {e.cls} had a wrong entry, look at it again"
        for n, e in sorted(entries.items())
        if e.cls in opened and n not in valid
    ]
    wrong += [
        f"{n}: {entries[n].cls} in the registry, {look.second} at the second look"
        for n, look in sorted(valid.items())
        if too_mild(entries[n].cls, look.second)
    ]
    return wrong


def draw(entries: Mapping[str, Entry], seed: str, count: int = COUNT) -> list[Entry]:
    """Return ``count`` entries of critical modules, at least one of each module."""
    chance = random.Random(seed)  # noqa: S311 -- a repeatable draw, not a secret
    modules = defaultdict[str, list[str]](list)
    for name in sorted(filter(critical, entries)):
        modules[module_of(function_of(name))].append(name)
    first = [chance.choice(names) for names in modules.values()]
    chance.shuffle(first)
    rest = sorted({n for names in modules.values() for n in names} - set(first))
    chance.shuffle(rest)
    return [entries[name] for name in sorted([*first, *rest][: max(count, len(first))])]


def main(argv: Sequence[str] | None = None) -> int:
    """Print the drawn mutants and what each changes."""
    parser = argparse.ArgumentParser(prog="bench.mutation.recheck", description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument("--count", type=int, default=COUNT)
    parser.add_argument("--source", type=Path, default=Path("src/incognito_sql"))
    args = parser.parse_args(argv)
    functions = {f"incognito_sql.{n}": code for n, code in fingerprints(args.source).items()}
    for entry in draw(in_force(read_registry(args.registry), functions), args.seed, args.count):
        sys.stdout.buffer.write(f"{entry.mutant}\t{entry.change}\n".encode())
    return 0


if __name__ == "__main__":
    sys.exit(main())
