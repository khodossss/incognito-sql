"""What `full` and `redacted` keep and drop where the two choices are easy to confuse."""

from datetime import UTC, datetime

import pytest
from sqlglot import exp

from incognito_sql.core.audit_sql import logged_sql
from incognito_sql.core.config import AuditSql
from incognito_sql.core.tokens.store import TokenStore

from .test_audit_redacted import CATALOG, NAME, _logged, _passed

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
MODES = [AuditSql.REDACTED, AuditSql.FULL]
FRAME = "ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW"


@pytest.mark.parametrize("spent", [True, False])
@pytest.mark.parametrize(
    ("sign", "typed"), [("LIKE", "Zqivan%"), ("<", "Zqivan"), ("<>", "Zqivan")]
)
def test_full_hides_what_an_identifier_is_probed_with(
    store: TokenStore,
    sign: str,
    typed: str,
    spent: bool,  # noqa: FBT001
) -> None:
    sql = f"SELECT id FROM people WHERE full_name {sign} '{typed}'"  # noqa: S608
    out = _logged(sql, store=store if spent else None, mode=AuditSql.FULL)
    assert out == (
        f"SELECT people.id AS id FROM people AS people WHERE people.full_name {sign} '?'"  # noqa: S608
    )


def test_full_gives_a_spent_literal_its_token_and_an_unspent_one_none(store: TokenStore) -> None:
    sql = "SELECT id FROM people WHERE full_name = 'Zqivan'"
    spent = _logged(sql, store=store, mode=AuditSql.FULL)
    assert spent is not None
    assert spent.endswith(f"= '{store.tokenize(NAME, NOW)}'")
    unspent = _logged(sql, mode=AuditSql.FULL)
    assert unspent is not None
    assert unspent.endswith("= '?'")


@pytest.mark.parametrize("mode", MODES)
def test_a_comment_is_not_logged(mode: AuditSql) -> None:
    tree, policy = _passed("SELECT id FROM people", "postgres")
    tree.add_comments([NAME])
    assert NAME in tree.sql(dialect="postgres")
    out = logged_sql(mode, tree, policy, None, CATALOG, now=NOW, dialect="postgres")
    assert out == "SELECT people.id AS id FROM people AS people"


def test_full_is_written_in_the_dialect_of_the_database() -> None:
    out = _logged("SELECT id AS `a b` FROM people", "mysql", mode=AuditSql.FULL)
    assert out == "SELECT people.id AS `a b` FROM people AS people"


def test_redacted_drops_the_schema_and_keeps_the_words_of_the_language() -> None:
    assert _logged("SELECT id FROM public.people") == "SELECT people.id AS id FROM people AS people"
    joined = _logged("SELECT p.id FROM people p LEFT JOIN people q ON p.id = q.id")
    assert joined is not None
    assert " LEFT JOIN " in joined
    framed = _logged(f"SELECT SUM(id) OVER (ORDER BY id {FRAME}) AS n FROM people")  # noqa: S608
    assert framed is not None
    assert FRAME in framed


def test_a_text_after_a_known_part_of_a_list_logs_no_sql() -> None:
    tree, policy = _passed("SELECT id FROM people WHERE id IN (1, 2)", "postgres")
    found = tree.find(exp.In)
    assert found is not None
    found.args["expressions"].append(NAME)
    out = logged_sql(AuditSql.REDACTED, tree, policy, None, CATALOG, now=NOW, dialect="postgres")
    assert out is None
