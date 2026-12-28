"""One verdict over a mutation run that was split into parts.

    uv run python -m bench.mutants --allowed 192 results/*.txt

Each file is what ``mutmut results --all True`` printed in one part: every mutant, with
``not checked`` for those the part left to the others. A mutant no part decided makes the
run inconclusive (exit 2), so a part that ran out of time is never read as a clean one.
More survivors than allowed is a new gap in the tests (exit 1).
"""

import argparse
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path

UNDECIDED = {"not checked", "check was interrupted by user"}


def read(text: str) -> dict[str, str]:
    """Return the status of each mutant in the output of ``mutmut results --all True``."""
    pairs = (line.strip().rpartition(": ") for line in text.splitlines())
    return {name: status for name, _, status in pairs if "__mutmut_" in name}


def merged(parts: Iterable[dict[str, str]]) -> dict[str, str]:
    """Join the parts: a decided status wins over an undecided one, a survivor over all."""
    result = dict[str, str]()
    for part in parts:
        for name, status in part.items():
            known = result.get(name)
            if known is None or known in UNDECIDED or status == "survived":
                result[name] = status
    return result


def main(argv: Sequence[str] | None = None) -> int:
    """Print the counts and every mutant not killed; return the verdict."""
    parser = argparse.ArgumentParser(prog="bench.mutants", description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--allowed", type=int, required=True, help="survivors already triaged")
    args = parser.parse_args(argv)
    parts = [read(path.read_text(encoding="utf-8")) for path in args.files]
    mutants = merged(parts)
    for name, status in sorted(mutants.items()):
        if status != "killed":
            sys.stdout.write(f"{name}: {status}\n")
    counts = Counter(mutants.values())
    told = ", ".join(f"{status} {n}" for status, n in sorted(counts.items()))
    sys.stdout.write(f"{len(mutants)} mutants in {len(parts)} parts: {told}\n")
    if not mutants or any(part.keys() != mutants.keys() for part in parts):
        sys.stdout.write("inconclusive: a part is empty or made other mutants\n")
        return 2
    if undecided := sum(counts[status] for status in UNDECIDED):
        sys.stdout.write(f"inconclusive: {undecided} mutants were not decided\n")
        return 2
    sys.stdout.write(f"survivors: {counts['survived']} (allowed {args.allowed})\n")
    return 1 if counts["survived"] > args.allowed else 0


if __name__ == "__main__":
    sys.exit(main())
