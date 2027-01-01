"""The verdict of the release rule over two or more full mutation runs of one commit.

    uv run python -m bench.mutation --registry R.tsv --baseline B.json run-1 run-2

Each run is a folder `tools.mutation_local` filled, outside this checkout: the files its parts
printed (``part-*.txt``, see `bench.mutants`) and what it was a run of (``run.jsonl``);
run this from the commit they were made on. Exit code 0: every point is met; 1: a point is
not; 2: nothing is proven (one run only, a part unfinished, other code). `--write-baseline`
writes this state down, for the next release to be compared with.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from bench.mutants import UNDECIDED, merged, read
from bench.mutation import conditions, recheck
from bench.mutation.again import load
from bench.mutation.measure import others, scores
from bench.mutation.outcome import alive
from bench.mutation.registry import (
    Baseline,
    in_force,
    read_baseline,
    read_registry,
    write_baseline,
)
from bench.mutation.rule import Point, judge
from bench.mutation.source import fingerprints, function_of

ENOUGH_RUNS = 2


def main(argv: Sequence[str] | None = None) -> int:
    """Print the ten points; return the verdict."""
    parser = argparse.ArgumentParser(prog="bench.mutation", description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, help="the last release's state")
    parser.add_argument("--source", type=Path, default=Path("src/incognito_sql"))
    parser.add_argument("--write-baseline", type=Path, metavar="FILE")
    parser.add_argument("--release", default="", help="the version under test")
    parser.add_argument(
        "--repeats", nargs="*", type=Path, default=[], help="rounds of the doubtful"
    )
    parser.add_argument("--recheck", type=Path, help="the answers of the blind second look")
    args = parser.parse_args(argv)
    if args.baseline is None and args.write_baseline is None:
        parser.error("give --baseline, --write-baseline or both")
    parts = [[read(f.read_text("utf-8")) for f in sorted(d.glob("part-*.txt"))] for d in args.runs]
    runs = [merged(p) for p in parts]
    every = fingerprints(args.source)
    functions = {f"incognito_sql.{name}": code for name, code in every.items()}
    if problem := _unproven(parts, runs, functions):
        sys.stdout.write(f"inconclusive: {problem}\n")
        return 2
    mutated = {function_of(n) for n in runs[0]}
    functions = {f: code for f, code in functions.items() if f in mutated}
    entries = in_force(read_registry(args.registry), functions)
    repeats = [load(folder) for folder in args.repeats]
    survivors = alive(runs, repeats, entries)
    sys.stdout.write(f"{len(runs[0])} mutants, {len(survivors)} alive in {len(runs)} runs\n")
    code = 0
    if args.baseline is not None:
        points = judge(runs, entries, functions, read_baseline(args.baseline), repeats)
        looks = recheck.read_looks(args.recheck, args.release) if args.recheck else {}
        found = tuple(recheck.problems(entries, looks, conditions.commit_of(args.runs[0])))
        points.append(Point("9. blind second look", not found, f"{len(looks)} entries", found))
        found = tuple(conditions.problems(args.runs, args.repeats))
        points.append(Point("10. runs of this code", not found, "", found))
        for point in points:
            sys.stdout.write(f"{'ok  ' if point.met else 'STOP'} {point.title}")
            sys.stdout.write(f": {point.told}\n" if point.told else "\n")
            sys.stdout.writelines(f"       {name}\n" for name in point.names)
            code = code if point.met else 1
    if args.write_baseline is not None:
        left = scores(frozenset(runs[0]), survivors, entries)
        state = Baseline(args.release, functions, survivors, dict(others(entries, survivors)), left)
        write_baseline(args.write_baseline, state)
    return code


def _unproven(
    parts: Sequence[Sequence[dict[str, str]]],
    runs: Sequence[dict[str, str]],
    functions: dict[str, str],
) -> str:
    if len(runs) < ENOUGH_RUNS:
        return "one run hides survivors; give two of one commit"
    for number, (pieces, run) in enumerate(zip(parts, runs, strict=True), start=1):
        if not run or any(piece.keys() != run.keys() for piece in pieces):
            return f"run {number}: a part is empty or made other mutants"
        if undecided := sum(status in UNDECIDED for status in run.values()):
            return f"run {number}: {undecided} mutants were not decided"
    if any(run.keys() != runs[0].keys() for run in runs):
        return "the runs are of different code"
    if unknown := {function_of(n) for n in runs[0]} - functions.keys():
        return f"this checkout has other code than the runs: no {min(unknown)}"
    return ""


if __name__ == "__main__":
    sys.exit(main())
