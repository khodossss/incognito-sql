"""What the protection profiles of a declaration open, said to the operator."""

from incognito_sql.core.config.audit_sql import FULL_WARNING, AuditSql
from incognito_sql.core.config.model import Declaration
from incognito_sql.core.config.protection import (
    DEFAULT,
    PRESETS,
    opens,
    resolve,
    summary,
    warning,
)


def protection_lines(decl: Declaration) -> list[str]:
    """Return a summary line per profile in use, a note if none is named, and warnings."""
    names = [decl.protection]
    for cols in decl.column_protection.values():
        names.extend(name for name in cols.values() if name not in names)
    lines = protection_notices(decl)
    beyond = set(opens(PRESETS["balanced"]))
    series = False
    for name in names:
        ops = resolve(name, decl.protections)
        lines.append(summary(name, ops))
        note = warning(name, decl.protections)
        if note is not None:
            lines.append(note)
        series = series or not beyond.issuperset(opens(ops))
    if series:
        lines.append(_series_warning(decl))
    if decl.audit_sql is AuditSql.FULL:
        lines.append(FULL_WARNING)
    return lines + _unlimited_warnings(decl)


_UNSET = f"protection is not set: {DEFAULT} applies (releases up to 0.1.4 applied permissive)"


def protection_notices(decl: Declaration) -> list[str]:
    """Return a line if the declaration names no profile: the default then decides, by release."""
    if "protection" in decl.model_fields_set:
        return []
    return [f"note: {_UNSET}; set `protection` in the config to fix the choice"]


def model_note(decl: Declaration) -> str | None:
    """Return the same for the model to pass on: a client hides the server's stderr."""
    if "protection" in decl.model_fields_set:
        return None
    return (
        f"{_UNSET}. Queries that worked before may now be refused: LIKE, < > <>, sorting, "
        "MIN / MAX and length() on an identifier, window functions, SUM or AVG over an "
        "expression. Tell the user once; the profile is theirs to choose, by `protection` "
        "in the config. Do not change it yourself."
    )


def _series_warning(decl: Declaration) -> str:
    # The budgets are the only brake on a series of L3 tests.
    limits = decl.limits
    return (
        "warning: a series of L3 tests is a slow channel: only the budgets slow it, "
        f"{_amount(limits.literal_budget, 'literals')} and "
        f"{_amount(limits.probe_budget, 'probes')} in each "
        f"{limits.literal_window_s} s window, with no total cap"
    )


def _amount(budget: int | None, unit: str) -> str:
    return f"unlimited {unit}" if budget is None else f"{budget} {unit}"


def _unlimited_warnings(decl: Declaration) -> list[str]:
    # An unlimited budget is said like a profile wider than balanced.
    limits = decl.limits
    named = [
        ("literal_budget", limits.literal_budget, "the existence oracle and a series of L3 tests"),
        ("probe_budget", limits.probe_budget, "a series of L3 tests"),
    ]
    return [
        f"warning: limits.{key} is unlimited: nothing slows {what}; under a profile past "
        "balanced a value is read whole in minutes"
        for key, budget, what in named
        if budget is None
    ]


def protection_warnings(decl: Declaration) -> list[str]:
    """Return what protection_lines says beyond the summaries: the note and the warnings."""
    return [line for line in protection_lines(decl) if line.startswith(("note:", "warning:"))]
