"""Name the mutants two finished runs leave in doubt, for three more rounds of them alone.

    uv run python -m bench.mutation.again run-1 run-2

Give the names to `mutmut run` alone, three times: the folders of the rounds are what
`bench.mutation --repeats` reads.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from bench.mutants import merged, read
from bench.mutation.outcome import unclear, unstable


def load(folder: Path) -> dict[str, str]:
    """Return the statuses one run left in its folder."""
    return merged(read(file.read_text("utf-8")) for file in sorted(folder.glob("part-*.txt")))


def main(argv: Sequence[str] | None = None) -> int:
    """Print the names in one line."""
    parser = argparse.ArgumentParser(prog="bench.mutation.again", description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    runs = [load(folder) for folder in parser.parse_args(argv).runs]
    sys.stdout.buffer.write(" ".join(sorted(unclear(runs) | unstable(runs))).encode() + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
