"""Every side of a comparison probes an identifier: it is counted, typed and permitted."""

import pytest
import sqlglot
from sqlglot.optimizer.qualify import qualify

from incognito_sql.core.config import Declaration, Operation
from incognito_sql.core.config.protection import CustomProfile
from incognito_sql.core.errors import Reason
from incognito_sql.core.sql.lineage import Lineage
from incognito_sql.core.sql.policy import PolicyResult
from incognito_sql.core.sql.probe_count import count_probes

from .conftest import CATALOG, DECL, DIALECTS, SCHEMA, PolicyRun

WHERE = "SELECT id FROM people WHERE {}"
OP = Reason.PII_OPERATION


def _denying(*operations: Operation) -> Declaration:
    profile = CustomProfile(extends="permissive", deny=list(operations))
    return DECL.model_copy(update={"protection": "own", "protections": {"own": profile}})


@pytest.mark.parametrize(
    ("sql", "probes"),
    [
        (WHERE.format("'b' < full_name"), 1),
        (WHERE.format("'b' BETWEEN full_name AND 'z'"), 1),
        (WHERE.format("'b' BETWEEN 'a' AND full_name"), 1),
        (WHERE.format("'b' <> full_name"), 1),
        ("SELECT full_name, MIN(1) FROM people GROUP BY full_name", 0),
        ("SELECT full_name, MAX(1) FROM people GROUP BY full_name", 0),
    ],
)
def test_a_probe_counts_on_whichever_side_the_identifier_stands(sql: str, probes: int) -> None:
    tree = qualify(sqlglot.parse_one(sql, read="postgres"), schema=SCHEMA, dialect="postgres")
    assert count_probes(tree, Lineage(tree, CATALOG, DECL)) == probes


@pytest.mark.parametrize("dialect", DIALECTS)
def test_each_probe_of_a_query_spends_its_literal(policy: PolicyRun, dialect: str) -> None:
    sql = WHERE.format("full_name < 'M' AND phone > 5550000 AND full_name <> 'Q'")
    result = policy(sql, dialect, decl=DECL.model_copy(update={"protection": "permissive"}))
    assert isinstance(result, PolicyResult)
    assert len(result.probe_literals) == result.probes == 3


@pytest.mark.parametrize("dialect", DIALECTS)
def test_order_and_not_equal_are_permitted_apart(policy: PolicyRun, dialect: str) -> None:
    less, unequal = WHERE.format("full_name < 'x'"), WHERE.format("full_name <> 'x'")
    no_order, no_unequal = _denying(Operation.ORDER), _denying(Operation.NE)
    assert policy(less, dialect, decl=no_order) == OP
    assert policy(unequal, dialect, decl=no_unequal) == OP
    assert not isinstance(policy(unequal, dialect, decl=no_order), Reason)
    assert not isinstance(policy(less, dialect, decl=no_unequal), Reason)


@pytest.mark.parametrize("dialect", DIALECTS)
def test_tokens_literals_and_joins_are_permitted_apart(policy: PolicyRun, dialect: str) -> None:
    token = WHERE.format("full_name = 'tk_aaaaaaaaaaaaaaaa'")
    literal = WHERE.format("full_name = 'Ivan Petrov'")
    join = "SELECT p.id FROM people p JOIN orders o ON p.full_name = o.customer_name"
    denied = {Operation.EQ_TOKEN: token, Operation.EQ_LITERAL: literal, Operation.JOIN_IDENT: join}
    for operation in denied:
        for own, sql in denied.items():
            refused = policy(sql, dialect, decl=_denying(operation)) == OP
            assert refused == (own is operation), (operation, sql)


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_subquery_is_judged_by_the_column_it_returns(policy: PolicyRun, dialect: str) -> None:
    decl = DECL.model_copy(
        update={
            "protections": {"own": CustomProfile(extends="strict", deny=[Operation.JOIN_IDENT])},
            "column_protection": {"people": {"phone": "own"}},
        }
    )
    # `phone` is only read inside the subquery; `customer_name` is what is compared.
    sql = WHERE.format(
        "full_name IN (SELECT o.customer_name FROM orders o"
        " JOIN people q ON q.id = o.id WHERE q.phone = 5550101)"
    )
    assert not isinstance(policy(sql, dialect, decl=decl), Reason)


@pytest.mark.parametrize(
    "condition", ["full_name LIKE 5", "full_name < 5", "phone < 'abc'", "full_name < phone"]
)
@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_probe_of_another_type_is_refused(
    policy: PolicyRun, condition: str, dialect: str
) -> None:
    decl = DECL.model_copy(update={"protection": "permissive"})
    assert policy(WHERE.format(condition), dialect, decl=decl) == Reason.LITERAL_TYPE_MISMATCH


def test_is_with_a_value_is_no_null_test(policy: PolicyRun) -> None:
    decl = DECL.model_copy(update={"protection": "permissive"})
    for condition in ("full_name IS 'Ivan'", "'Ivan' IS full_name", "full_name IS phone"):
        assert policy(WHERE.format(condition), "sqlite", decl=decl) == OP


@pytest.mark.parametrize("dialect", DIALECTS)
def test_a_literal_before_a_longer_list_is_refused_before_it_is_spent(
    policy: PolicyRun, dialect: str
) -> None:
    # The policy refuses it: the rewrite would too, but only once the budget is spent.
    assert policy(WHERE.format("'x' IN (full_name, full_name)"), dialect) == OP
    assert not isinstance(policy(WHERE.format("'x' IN (full_name)"), dialect), Reason)
