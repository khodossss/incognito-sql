"""What the agent may do after a refusal: a `retry` and a constant `hint` for each answer.

The core answers a refusal with its reason only; this layer adds, for the agent, whether
to rewrite the query (`rewrite`), ask the human (`ask_user`) or give up on this question
(`stop`), and one fixed text per reason. A refusal of the query's form also names its
`cause`, and then the text is fixed per cause. A hint names no value, no column and no
database text, says only what the documentation says is accepted, and never suggests
asking for weaker protection.
"""

from enum import StrEnum


class Retry(StrEnum):
    """The agent's next step after a refusal."""

    REWRITE = "rewrite"  # the agent can fix the query itself, within what `describe` allows
    ASK_USER = "ask_user"  # only a human can lift it: a literal budget, a protection profile
    STOP = "stop"  # final for this question


# Keyed by the reason's value: an entry may precede its reason in the core by a merge.
GUIDE: dict[str, tuple[Retry, str]] = {
    "parse_error": (
        Retry.REWRITE,
        "The SQL could not be parsed. Write it in the dialect `describe` names.",
    ),
    "multiple_statements": (
        Retry.REWRITE,
        "Send one statement per call.",
    ),
    "limit_exceeded": (
        Retry.REWRITE,
        (
            "The query is too large: too long, too many nodes, joins or IN items, or more "
            "values than the database takes as parameters. Simplify or split it."
        ),
    ),
    "node_not_allowed": (
        Retry.REWRITE,
        (
            "Only one read-only SELECT, WITH ... SELECT, UNION, INTERSECT or EXCEPT runs, and "
            "some syntax inside it is not accepted (LIMIT and OFFSET take integer literals "
            "only; `SELECT *` reads base tables only). Rewrite it with plainer SQL."
        ),
    ),
    "unknown_column": (
        Retry.REWRITE,
        (
            "A table or column name is not known, or a `*` cannot be expanded there (in a "
            "branch of UNION, INTERSECT or EXCEPT, or with no table). Take the names from "
            "`describe` and list them."
        ),
    ),
    "ambiguous_column": (
        Retry.REWRITE,
        (
            "A column name does not resolve to exactly one usable column, or an alias repeats "
            "the name of a column of a table in the query. Qualify the column with its table "
            "or alias, or rename the alias, and take the names from `describe`."
        ),
    ),
    "hidden_column": (
        Retry.REWRITE,
        (
            "The query names a column that `describe` does not list: it is hidden and cannot "
            "be queried in any form. Answer without it; only the operator can open it."
        ),
    ),
    "pii_operation": (
        Retry.REWRITE,
        (
            "An identifier column is used in a way that is not allowed. Use only the operations "
            "`describe` lists for it; no setting allows a function such as UPPER or SUBSTR on it. "
            "If the question itself needs another operation, do not retry: tell the user it "
            "cannot be answered here. "
            "Rewording the same question to get the value in another shape is not a fix."
        ),
    ),
    "pii_join_with_open": (
        Retry.REWRITE,
        (
            "An identifier column is compared with a column that is not an identifier. Compare "
            "it only with a token, a literal the user gave you, or another identifier column."
        ),
    ),
    "literal_type_mismatch": (
        Retry.REWRITE,
        (
            "A literal or column compared with an identifier does not have its type. Use a "
            "token, or a literal of the column's type."
        ),
    ),
    "invalid_token": (
        Retry.REWRITE,
        "A token is unknown, expired or cut short. Take a fresh one from a recent answer.",
    ),
    "literal_budget": (
        Retry.ASK_USER,
        (
            "The limit of distinct literals compared with identifiers is reached: per session "
            "it does not refill, for the whole installation it frees up within the hour. "
            "Tokens from earlier answers still work; for a new literal, tell the user."
        ),
    ),
    "literals_off": (
        Retry.REWRITE,
        (
            "Literals compared with personal columns are turned off by the operator. "
            "Find the row through open columns and use its token."
        ),
    ),
    "probe_budget": (
        Retry.ASK_USER,
        (
            "Too many probes of identifier columns this hour across the installation: each <, "
            ">, BETWEEN, <>, LIKE, ORDER BY, MIN/MAX or length() over one counts. Sort or "
            "filter by an open column instead, or wait; if the question needs the probes, "
            "tell the user."
        ),
    ),
    "probes_off": (
        Retry.REWRITE,
        (
            "Comparing or sorting by personal columns is turned off by the operator: <, >, "
            "BETWEEN, <>, LIKE, ORDER BY, MIN/MAX and length() over them. Sort or filter by "
            "an open column instead; = and IN with a token still work."
        ),
    ),
    "rate_limit": (
        Retry.ASK_USER,
        (
            "Too many queries for now: the installation answers a fixed number per minute. "
            "Wait a minute, or ask the user whether this many queries are needed."
        ),
    ),
    "system_catalog": (
        Retry.REWRITE,
        "System catalogs and system schemas are closed. Use `describe` for the schema.",
    ),
    "float_aggregate": (
        Retry.REWRITE,
        (
            "SUM or AVG over a column declared floating-point can depend on the order rows are "
            "added, so it is not accepted here; CAST or ROUND inside it does not help. If "
            "`describe` lists an integer or DECIMAL column with the same quantity, use that "
            "one. COUNT, MIN and MAX still work. Otherwise tell the user that this total cannot "
            "be computed here; do not add rows up yourself."
        ),
    ),
    "fallible_subquery": (
        Retry.REWRITE,
        (
            "A computation that can fail on some values (arithmetic, CAST, abs, round, substr, "
            "a date function) runs inside EXISTS, IN (SELECT ...), a scalar subquery or WITH. "
            "Move it to the outer query, or into an aggregate without GROUP BY."
        ),
    ),
    "equal_spellings": (
        Retry.ASK_USER,
        (
            "On MySQL and SQL Server, the strict profile does not group, deduplicate or take "
            "MIN/MAX of open text: the database may pick among equal spellings in an order "
            "that follows an identifier. Ask the operator for another profile."
        ),
    ),
    "hidden_rows": (
        Retry.REWRITE,
        (
            "An expression that can fail, anywhere in a query over a table with hidden "
            "rows. Aggregate the plain column instead."
        ),
    ),
    "db_error": (
        Retry.REWRITE,
        (
            "The database refused or did not finish the statement; `sqlstate` (Postgres and "
            "MySQL only) and `detail`, when present, say why. Fix or simplify the SQL for this "
            "DBMS once; if it fails again, tell the user."
        ),
    ),
    "internal_error": (
        Retry.STOP,
        "The server failed on this query. Tell the user; the operator can read the server log.",
    ),
}


# The hint of a refusal that names its cause: it takes the place of the reason's own.
CAUSES: dict[str, str] = {
    "not_a_select": (
        "Only reading is possible: one SELECT, WITH ... SELECT, UNION, INTERSECT or EXCEPT. If "
        "the user asked to change data or settings, tell them this connection cannot do it."
    ),
    "row_limit": (
        "LIMIT, OFFSET and TOP take a plain non-negative whole number. FETCH is not accepted, "
        "and on SQLite and MySQL OFFSET needs a LIMIT. Write the number itself."
    ),
    "unsupported_function": (
        "A function in the query is not accepted. On open columns these are: COUNT, SUM, AVG, "
        "MIN, MAX, LOWER, UPPER, LENGTH, TRIM, SUBSTRING, ROUND, ABS, COALESCE, CAST. Write "
        "CASE instead of NULLIF, and a date literal instead of the current date. If these are "
        "not enough, tell the user which part cannot be computed here."
    ),
    "unsupported_syntax": (
        "Some syntax in the query is not accepted, for example JOIN ... USING, NATURAL JOIN, "
        "||, %, FILTER, COLLATE, COUNT(DISTINCT a, b) or recursive WITH. Use JOIN ... ON, CASE, "
        "plain arithmetic and separate output columns."
    ),
    "window_function": (
        "This window function is not accepted. For the first N rows use ORDER BY with LIMIT "
        "(TOP on SQL Server). For a share, divide by a scalar subquery that takes the total. "
        "For a running total, join the list of periods to the table on an earlier or equal "
        "period, GROUP BY the period and SUM the stored column. For a change between two "
        "periods, subtract two scalar subqueries. If none of these answers the question, tell "
        "the user."
    ),
    "computed_aggregate": (
        "The argument of SUM or AVG is what is refused, not the join or the multiplication "
        "sign. It must be a stored column or a CASE that gives small whole numbers such as 1 "
        "and 0; nothing calculated, not even in a subquery. Accepted: ROUND(SUM(x), 2); SUM(x) "
        "* 2; 100.0 * SUM(a) / COUNT(*); SUM(a) - SUM(b) if neither can be NULL; SUM(x) with "
        "the condition in WHERE, one scalar subquery per case; b * SUM(a) with GROUP BY b. "
        "Otherwise look for a column that stores the figure, or tell the user it cannot be "
        "computed here. Do not add rows up yourself."
    ),
    "ungrouped_column": (
        "Beside an aggregate or GROUP BY, every selected or sorted column must be in GROUP BY "
        "or inside an aggregate; the table's key in GROUP BY may not be enough. Add the column "
        "to GROUP BY. For the row that holds a maximum, sort by it and take the first row, or "
        "compare with a scalar subquery."
    ),
    "order_by_expression": (
        "ORDER BY takes a column, an output alias or position, or one aggregate of a column. "
        "Give the expression an alias in SELECT and sort by the alias; with DISTINCT, UNION, "
        "INTERSECT or EXCEPT sort by selected columns only."
    ),
    "star_place": (
        "`SELECT *` reads base tables only, as it is, and not with positions in ORDER BY or "
        "GROUP BY; COUNT(*) is fine. List the columns by name."
    ),
    "repeated_alias": (
        "A table alias or a WITH name is used twice in the query. Give each table reference in "
        "the whole query, subqueries included, an alias of its own, such as o1 and o2."
    ),
}


def guidance(error: str, cause: str | None = None) -> tuple[Retry, str] | None:
    """Return the `retry` and the hint of a refusal, or None for an unknown reason."""
    if error not in GUIDE:
        return None
    retry, hint = GUIDE[error]
    return retry, CAUSES.get(cause, hint) if cause is not None else hint


def explained(answer: dict[str, object]) -> dict[str, object]:
    """Return ``answer`` with `retry` and `hint` added when it is a refusal."""
    error, cause = answer.get("error"), answer.get("cause")
    found = guidance(error, str(cause) if cause else None) if isinstance(error, str) else None
    if found is None:
        return answer
    retry, hint = found
    return {**answer, "retry": retry.value, "hint": hint}
