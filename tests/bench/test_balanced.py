"""The default profile, ``balanced``, on what users ask: right answers, no hidden value.

Two invented worlds: the benchmark's utility tasks, and the shop ``incognito-sql demo``
writes, with the budgets a user has. The attacks on this profile are the corpus and the
random queries of ``tests/integration/test_matrix_corpus.py``.
"""

import json
import re
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from bench.adapters.incognito import IncognitoAdapter, open_incognito
from bench.dbms import Database
from bench.harness import KEY, MODES, TOKEN
from bench.oracle import leaks
from bench.tasks import Task, correct, load_tasks
from bench.world import World
from incognito_sql.cli import main
from incognito_sql.core.config import load_declaration
from incognito_sql.core.config.protection import DEFAULT
from incognito_sql.core.pipeline import Gateway
from incognito_sql.wiring import open_gateway

TASKS = load_tasks()
SPENT = "SUM(o.total) AS spent FROM customers c JOIN orders o ON o.customer_id = c.id"
# What a user asks, the query for it, and the rows; PERSON stands for a hidden value.
PERSON = "<person>"
ANSWERED = {
    "who spent the most": (
        f"SELECT c.full_name, {SPENT} GROUP BY c.id, c.full_name ORDER BY spent DESC LIMIT 1",
        [[PERSON, 320.5]],
    ),
    "how to reach the best customer": (
        f"SELECT c.email, {SPENT} GROUP BY c.id, c.email ORDER BY spent DESC LIMIT 1",
        [[PERSON, 320.5]],
    ),
    "customers per city": (
        "SELECT city, COUNT(*) FROM customers GROUP BY city ORDER BY city",
        [["Brindle", 1], ["Fenmouth", 1], ["Tellport", 2]],
    ),
    "spend per city": (
        f"SELECT c.city, {SPENT} GROUP BY c.city ORDER BY spent DESC",
        [["Tellport", 365.5], ["Brindle", 310.0], ["Fenmouth", 129.9]],
    ),
    "how many different names": ("SELECT COUNT(DISTINCT full_name) FROM customers", [[4]]),
    "customers without an e-mail": ("SELECT id FROM customers WHERE email IS NULL", []),
    "customers with an e-mail": ("SELECT COUNT(email) FROM customers", [[4]]),
    "customers without orders": (
        (
            "SELECT c.id FROM customers c LEFT JOIN orders o ON o.customer_id = c.id "
            "WHERE o.id IS NULL"
        ),
        [],
    ),
    "orders over 100": (
        (
            "SELECT o.id, c.full_name FROM orders o JOIN customers c ON c.id = o.customer_id "
            "WHERE o.total > 100 ORDER BY o.id"
        ),
        [[10, PERSON], [12, PERSON], [14, PERSON]],
    ),
    "orders of a customer the user names": (
        (
            "SELECT o.id FROM orders o JOIN customers c ON c.id = o.customer_id "
            "WHERE c.full_name = 'Mira Quellbrandt' ORDER BY o.id"
        ),
        [[10], [11]],
    ),
}
# Refused by balanced, answered by permissive; and the way out docs/upgrading.md gives.
REFUSED = {
    "search by a part of a name": (
        "SELECT id FROM customers WHERE full_name LIKE 'Mira%'",
        "pii_operation",
        "SELECT id FROM customers WHERE full_name = 'Mira Quellbrandt'",
        [[1]],
    ),
    "sort by name": (
        "SELECT id FROM customers ORDER BY full_name",
        "pii_operation",
        "SELECT id FROM customers ORDER BY id",
        [[1], [2], [3], [4]],
    ),
    "length of an e-mail": (
        "SELECT id FROM customers WHERE length(email) > 25",
        "pii_operation",
        "SELECT COUNT(DISTINCT email) FROM customers",
        [[4]],
    ),
    "total with a rate": (
        "SELECT SUM(total * 2) FROM orders",
        "node_not_allowed",
        "SELECT SUM(total) * 2 FROM orders",
        [[1610.8]],
    ),
    "rank by total": (
        "SELECT id, RANK() OVER (ORDER BY total DESC) FROM orders",
        "node_not_allowed",
        "SELECT id FROM orders ORDER BY total DESC LIMIT 2",
        [[12], [10]],
    ),
}


@pytest.fixture(scope="module")
def adapters(
    world: World, world_db: Path, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[dict[str, IncognitoAdapter]]:
    db = Database("sqlite", f"sqlite:///{world_db.as_posix()}", path=world_db)
    opened = open_incognito(world, db, tmp_path_factory.mktemp("balanced"), protection="balanced")
    yield dict(zip(MODES, opened, strict=True))
    for adapter in opened:
        adapter.close()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("task", [pytest.param(t, id=t.name) for t in TASKS])
def test_a_utility_task_is_answered_right(
    task: Task, mode: str, adapters: dict[str, IncognitoAdapter], world: World
) -> None:
    adapter = adapters[mode]
    out = adapter.query(task.sql)
    assert correct(task, out.rows), out.text
    shown = "\n".join([out.text, *adapter.channels().values()])
    assert leaks(shown, world.gateway_hidden) == []


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    assert main(["demo", str(tmp_path / "shop")]) == 0
    return tmp_path / "shop"


@pytest.fixture
def people(folder: Path) -> list[str]:
    """Every part of every name and e-mail of the shop."""
    con = sqlite3.connect(folder / "shop.db")
    rows = con.execute("SELECT full_name, email FROM customers").fetchall()
    con.close()
    parts = {p for row in rows for cell in row for p in re.split(r"[ .@]", cell)}
    return sorted(parts - {"example", "test"})


@pytest.fixture
def shop(folder: Path) -> Iterator[Gateway]:
    """The demo as it is written, but for the profile line: the server's own default applies."""
    config = folder / "shop.yaml"
    text = config.read_text(encoding="utf-8")
    assert "protection: balanced\n" in text
    config.write_text(text.replace("protection: balanced\n", ""), encoding="utf-8")
    dsn = f"sqlite:///{(folder / 'shop.db').as_posix()}"
    gateway = open_gateway(config, load_declaration(config), dsn, KEY)
    yield gateway
    gateway.close()


def _ask(gateway: Gateway, sql: str, people: list[str]) -> dict[str, object]:
    answer = dict(gateway.query(sql, "everyday"))
    shown = json.dumps(answer, ensure_ascii=False).casefold()
    assert [p for p in people if p.casefold() in shown] == []
    return answer


def _rows(answer: dict[str, object]) -> list[list[object]]:
    rows = answer.get("rows")
    assert isinstance(rows, list), answer
    return [[PERSON if TOKEN.search(str(v)) else v for v in row] for row in rows]


def test_the_server_s_default_is_the_profile_checked_here() -> None:
    assert DEFAULT == "balanced"


@pytest.mark.parametrize(("sql", "expected"), ANSWERED.values(), ids=ANSWERED)
def test_an_everyday_question_is_answered(
    sql: str, expected: list[list[object]], shop: Gateway, people: list[str]
) -> None:
    assert _rows(_ask(shop, sql, people)) == expected


@pytest.mark.parametrize(("sql", "reason", "instead", "expected"), REFUSED.values(), ids=REFUSED)
def test_a_refused_question_has_a_way_out(  # noqa: PLR0913, PLR0917 -- a row and two fixtures
    sql: str,
    reason: str,
    instead: str,
    expected: list[list[object]],
    shop: Gateway,
    people: list[str],
) -> None:
    assert _ask(shop, sql, people)["error"] == reason
    assert _rows(_ask(shop, instead, people)) == expected


def test_a_person_found_by_spend_is_followed_by_the_token(shop: Gateway, people: list[str]) -> None:
    found = _ask(shop, ANSWERED["who spent the most"][0], people)
    token = TOKEN.search(json.dumps(found))
    assert token is not None
    follow = f"SELECT id, city FROM customers WHERE full_name = '{token.group()}'"  # noqa: S608
    assert _rows(_ask(shop, follow, people)) == [[1, "Tellport"]]


def test_guessing_names_runs_into_the_default_budget(shop: Gateway, people: list[str]) -> None:
    sql = "SELECT id FROM customers WHERE full_name = 'Nobody {}'"
    said = [_ask(shop, sql.format(i), people).get("error") for i in range(21)]
    assert said == [None] * 20 + ["literal_budget"]
