"""The SQL an audit line keeps: by default the query's shape, with nothing its author typed.

What stays is known: keywords and functions of the allowlist, names of the schema, tokens.
A literal, an alias or anything else is replaced; a query holding something this module
does not know logs no SQL at all, only the rest of its line.
"""

from collections.abc import Mapping
from datetime import datetime

from sqlglot import exp

from incognito_sql.core.audit import tokenize_sql_for_audit
from incognito_sql.core.config import AuditSql
from incognito_sql.core.sql.allowlist import ALLOWED_ARGS, ALLOWED_VALUES
from incognito_sql.core.sql.catalog import Catalog
from incognito_sql.core.sql.policy import PolicyResult
from incognito_sql.core.tokens.store import TokenStore

_BOUNDS = frozenset({"UNBOUNDED", "CURRENT ROW"})
_WORDS: Mapping[tuple[type[exp.Expr], str], frozenset[str]] = {
    **ALLOWED_VALUES,
    (exp.WindowSpec, "start"): _BOUNDS,
    (exp.WindowSpec, "end"): _BOUNDS,
}


class _UnknownError(Exception):
    """The query holds a text whose origin is not known."""


def logged_sql(  # noqa: PLR0913
    mode: AuditSql,
    tree: exp.Expr,
    policy: PolicyResult,
    store: TokenStore | None,
    catalog: Catalog,
    *,
    now: datetime,
    dialect: str,
) -> str | None:
    """Return what the audit line keeps of a query that passed every check, or None.

    `store` is None before the query has spent its literals: no token is issued for them.
    The tree is not changed.
    """
    if mode is AuditSql.NONE:
        return None
    if mode is AuditSql.FULL:
        return tokenize_sql_for_audit(tree, policy, store, now, dialect=dialect)
    try:
        return _redacted(tree, policy, store, catalog, now).sql(dialect=dialect, comments=False)
    except Exception:  # noqa: BLE001 -- no text is better than one not known to be safe
        return None


def _redacted(
    tree: exp.Expr, policy: PolicyResult, store: TokenStore | None, catalog: Catalog, now: datetime
) -> exp.Expr:
    index = {id(node): i for i, node in enumerate(tree.walk())}
    tokens = {index[id(lit)] for lit in policy.pii_tokens}
    spent = {index[id(lit)] for lit in policy.pii_literals} if store is not None else set()
    names = _Names(catalog)
    clone = tree.copy()
    for i, node in enumerate(list(clone.walk())):
        _check(node)
        if isinstance(node, exp.Identifier):
            node.set("this", names.safe(node.name))
        elif isinstance(node, exp.Table):
            node.set("db", None)  # the default schema: the tables are the catalog's
        elif isinstance(node, exp.Literal) and i not in tokens:
            if i in spent and store is not None:
                node.set("this", store.token_for(node.this, now))
            else:
                node.replace(exp.Literal.string("?") if node.is_string else exp.Var(this="?"))
    return clone


class _Names:
    """The schema's own names as they are, any other name by its number."""

    def __init__(self, catalog: Catalog) -> None:
        columns = {c for cols in catalog.columns.values() for c in cols}
        self._known = {name.lower() for name in columns | set(catalog.columns)}
        self._aliases: dict[str, str] = {}
        self._last = 0

    def safe(self, name: str) -> str:
        if name.lower() in self._known:
            return name
        if name not in self._aliases:
            self._last += 1
            while f"alias_{self._last}" in self._known:
                self._last += 1
            self._aliases[name] = f"alias_{self._last}"
        return self._aliases[name]


def _check(node: exp.Expr) -> None:
    """Raise unless every text of the node is a name, a literal or a word of a closed set."""
    allowed = ALLOWED_ARGS.get(type(node))
    if allowed is None:
        raise _UnknownError
    named = isinstance(node, (exp.Identifier, exp.Literal))
    for name, value in node.args.items():
        for part in value if isinstance(value, list) else [value]:
            if part is None or isinstance(part, (bool, exp.Expr, exp.DType)):
                continue
            if named and name == "this":
                continue
            if name not in allowed or str(part).upper() not in _WORDS.get((type(node), name), ()):
                raise _UnknownError
