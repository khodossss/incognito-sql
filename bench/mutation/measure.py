"""What the survivors say in numbers: where they are, and what share was killed."""

from collections import Counter
from collections.abc import Mapping
from fnmatch import fnmatch

from bench.mutation.registry import EQUIVALENT, FUNCTIONAL, PROTECTION, UNPROVEN, Entry
from bench.mutation.source import function_of, module_of

CRITICAL = (
    *(f"core.sql.{name}" for name in ("policy*", "allowlist*", "lineage", "flows", "grouping")),
    *(f"core.sql.{name}" for name in ("aggregates", "scan_*", "probe_count", "shadow", "stars")),
    *(f"core.sql.{name}" for name in ("bind*", "rewrite", "row_mask", "catalog", "recheck")),
    *(f"core.sql.{name}" for name in ("resolve", "opaque", "families", "origin", "tiebreak")),
    *("core.config.row_rules", "core.output.*", "core.tokens.*", "core.budget"),
    *("core.audit*", "core.pipeline", "web.guard", "web.session"),
)


def critical(mutant: str) -> bool:
    """Tell whether a mutant is in a module that decides, rewrites, stores or gives out."""
    module = module_of(function_of(mutant))
    return any(fnmatch(module, pattern) for pattern in CRITICAL)


def others(entries: Mapping[str, Entry], survivors: frozenset[str]) -> Counter[str]:
    """Count, by critical module, the survivors that do change something but close no gap."""
    left = {PROTECTION, FUNCTIONAL, UNPROVEN, EQUIVALENT}
    return Counter(
        module_of(function_of(n))
        for n in survivors
        if critical(n) and n in entries and entries[n].cls not in left
    )


def scores(
    mutants: frozenset[str], survivors: frozenset[str], entries: Mapping[str, Entry]
) -> dict[str, float]:
    """Return the full and the clean score, of everything and of the critical modules."""
    result = {}
    inner = frozenset(filter(critical, mutants))
    for label, chosen in (("all", mutants), ("critical", inner)):
        total, left = len(chosen), chosen & survivors
        same = sum(n in entries and equivalent(entries[n]) for n in left)
        result[f"full {label}"] = share(total - len(left), total)
        result[f"clean {label}"] = share(total - len(left), total - same)
    return result


def equivalent(entry: Entry) -> bool:
    """Tell whether two reviewers found that the mutant changes nothing."""
    return entry.cls == EQUIVALENT and entry.confirmed_by not in ("", entry.by)


def share(part: int, whole: int) -> float:
    """Return a percentage; nothing of nothing is 0."""
    return 100 * part / whole if whole else 0.0
