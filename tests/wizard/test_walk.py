"""Walking a case: answers fill the commands, which run in process; failures stop the walk."""

from pathlib import Path

import pytest

from incognito_sql.setup.cases import case
from incognito_sql.setup.model import Case, Kind, Question, Step, Who
from incognito_sql.wizard import columns
from incognito_sql.wizard.walk import Stopped, walk

from .conftest import Calls, Script
from .test_columns import SCAFFOLD


def test_the_demo_runs_its_commands_with_the_answers() -> None:
    # client, folder; then "done" for restart, probe and cards
    script, calls = Script("4", "C:/demo", "", "", "", ""), Calls()
    answers = walk(case("demo"), script.terminal(), calls)
    assert answers == {"client": "opencode", "folder": "C:/demo"}
    assert calls.argvs == [
        ["demo", "C:/demo"],
        ["env", "DEMO_SHOP_DSN", "--file", "C:/demo/shop.db"],
        ["connect", "opencode", "--config", "C:/demo/shop.yaml", "--write", "--yes"],
    ]
    assert "Restarted the client?" in script.text()


def test_from_a_step_asks_earlier_questions_but_runs_nothing_before_it() -> None:
    script, calls = Script("1", "", "", "", "", ""), Calls()
    walk(case("demo"), script.terminal(), calls, start="connect-claude")
    assert calls.argvs == [["connect", "claude-code", "--config", "incognito-demo/shop.yaml"]]
    assert "[demo]" not in script.text()


def test_a_failed_command_stops_on_a_no_and_says_how_to_go_on() -> None:
    script = Script("2", "", "n")
    with pytest.raises(Stopped) as stopped:
        walk(case("demo"), script.terminal(), Calls(code=1))
    assert stopped.value.code == 1
    assert "ended with code 1" in script.text()
    assert "incognito-sql setup --case demo --from demo" in script.text()


def test_a_failed_command_goes_on_after_a_yes() -> None:
    one = Case("t", "", (Step("check", Who.AGENT, "Check.", run=("check",), done="closed"),))
    script = Script("y")
    walk(one, script.terminal(), Calls(code=1))
    assert "Done (closed)?" in script.text()


def test_arguments_the_parser_refuses_count_as_a_failure() -> None:
    def refuse(_argv: list[str]) -> int:
        raise SystemExit(2)

    one = Case("t", "", (Step("bad", Who.AGENT, "Bad.", run=("init",)),))
    script = Script("n")
    with pytest.raises(Stopped):
        walk(one, script.terminal(), refuse)
    assert "ended with code 2" in script.text()


def test_an_administrator_s_command_is_shown_never_run() -> None:
    step = Step("key", Who.ADMIN, "Make the key.", run=("secret", "KEY", "--env-file", "s.env"))
    script, calls = Script(""), Calls()
    walk(Case("t", "", (step,)), script.terminal(), calls)
    assert calls.argvs == []
    assert "as administrator" in script.text()
    assert "incognito-sql secret KEY --env-file s.env" in script.text()


def test_a_question_only_step_waits_for_nothing() -> None:
    step = Step("name", Who.AGENT, "Ask.", ask=Question("name", "Name?", Kind.TEXT, default="shop"))
    script = Script("")
    assert walk(Case("t", "", (step,)), script.terminal(), Calls()) == {"name": "shop"}
    assert "Done" not in script.text()


def test_a_yes_or_no_answer_is_kept_as_words() -> None:
    step = Step("ok", Who.HUMAN, "Ask.", ask=Question("ok", "Open it?", Kind.YESNO, default="no"))
    assert walk(Case("t", "", (step,)), Script("y").terminal(), Calls()) == {"ok": "yes"}


def test_a_step_that_does_not_apply_is_skipped() -> None:
    step = Step("x", Who.AGENT, "X.", run=("check",), when=lambda _: False, only="never")
    calls = Calls()
    walk(Case("t", "", (step,)), Script().terminal(), calls)
    assert calls.argvs == []


def test_a_step_s_act_runs_in_process_instead_of_waiting() -> None:
    seen: list[str] = []
    step = Step("copy", Who.AGENT, "Copy.", act=lambda _: seen.append("copied"), writes=("x",))
    script = Script()
    walk(Case("t", "", (step,)), script.terminal(), Calls())
    assert seen == ["copied"]
    assert "Done" not in script.text()


def test_a_yes_or_no_per_option_is_kept_as_a_list() -> None:
    lines = ("WIDENED a", "WIDENED b")
    ask = Question("widened", "Open it?", Kind.YESNO, options=lines, default="no")
    step = Step("confirm", Who.HUMAN, "Confirm.", ask=ask)
    script = Script("y", "")
    assert walk(Case("t", "", (step,)), script.terminal(), Calls()) == {"widened": ["yes", "no"]}
    assert "WIDENED b" in script.text()


_CONFIG = Step("config", Who.AGENT, "Ask.", ask=Question("config", "Config?", Kind.PATH))


def test_the_columns_step_decides_the_config_its_answers_name(tmp_path: Path) -> None:
    config = tmp_path / "shop.yaml"
    config.write_text(SCAFFOLD, encoding="utf-8")
    ask = Question("columns", "Class of each column?", Kind.COLUMNS)
    step = Step("columns", Who.AGENT, "Decide.", ask=ask, writes=("{config}",))
    answers = walk(
        Case("t", "", (_CONFIG, step)), Script(str(config), "y", "y", "", "").terminal(), Calls()
    )
    assert "customers.full_name: identifier" in answers["columns"]


def test_columns_given_up_stop_the_walk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = tmp_path / "shop.yaml"
    config.write_text(SCAFFOLD, encoding="utf-8")
    monkeypatch.setattr(columns, "apply_classes", lambda *_: "bad")
    step = Step("columns", Who.AGENT, "Decide.", ask=Question("columns", "?", Kind.COLUMNS))
    script = Script(str(config), "y", "y", "", "", "n")
    with pytest.raises(Stopped):
        walk(Case("t", "", (_CONFIG, step)), script.terminal(), Calls())


def test_a_missing_file_is_said_without_its_path() -> None:
    def missing(_answers: object) -> None:
        path = "C:/secret/path/shop.yaml"
        raise FileNotFoundError(path)

    step = Step("copy", Who.AGENT, "Copy.", act=missing)
    script = Script("y")
    walk(Case("t", "", (step,)), script.terminal(), Calls())
    assert "FileNotFoundError" in script.text()
    assert "secret/path" not in script.text()


def test_every_step_says_what_it_is_once() -> None:
    step = Step("name", Who.AGENT, "The name of {thing}.", ask=Question("name", "Name?", Kind.TEXT))
    script = Script("shop")
    walk(Case("t", "", (step,)), script.terminal(), Calls())
    assert script.text().count("The name of <thing>.") == 1


def test_no_option_to_confirm_asks_nothing_and_confirms_nothing() -> None:
    seen: list[object] = []
    ask = Question("widened", "Open it?", Kind.YESNO, options=lambda _: [], default="no")
    step = Step("confirm", Who.HUMAN, "Confirm.", ask=ask, act=lambda a: seen.append(a["widened"]))
    script = Script()
    assert walk(Case("t", "", (step,)), script.terminal(), Calls()) == {"widened": []}
    assert "Open it?" not in script.text()
    assert seen == [[]]


def test_a_changed_config_that_does_not_load_is_put_back_and_said_quietly(tmp_path: Path) -> None:
    config, before = tmp_path / "shop.yaml", tmp_path / "shop.before.yaml"
    good = 'dsn_env: "S_DSN"\ndialect: sqlite\ncolumns: {"t": {"n": identifier}}\nentities: []\n'
    before.write_text(good, encoding="utf-8")
    config.write_text(good.replace("identifier", "idenitfier"), encoding="utf-8")
    script = Script(str(config), "n")  # the config; then "not done" after the refusal
    with pytest.raises(Stopped):
        walk(case("change"), script.terminal(), Calls(), start="confirm")
    assert config.read_text(encoding="utf-8") == good
    assert "does not load" in script.text()
    assert "idenitfier" not in script.text()


_NAMED = """dsn_env: D
dialect: sqlite
{protection}columns: {{people: {{id: open, full_name: identifier}}}}
entities: []
"""


@pytest.mark.parametrize(
    ("protection", "typed", "kept"),
    [
        ("protection: strict\n", "", "strict"),  # Enter keeps what the config names
        ("protection: permissive\n", "", "permissive"),
        ("protection: hr\nprotections: {hr: {extends: strict}}\n", "", "hr"),
        ("protection: strict\n", "2", "balanced"),
        ("", "", "balanced"),
    ],
)
def test_a_second_setup_offers_the_profile_the_config_names(
    tmp_path: Path, protection: str, typed: str, kept: str
) -> None:
    config = tmp_path / "shop.yaml"
    config.write_text(_NAMED.format(protection=protection), encoding="utf-8")
    steps = tuple(s for s in case("own").steps if s.id in ("folder", "name", "protection"))
    calls, script = Calls(), Script(tmp_path.as_posix(), "shop", typed)
    walk(Case("again", "", steps), script.terminal(), calls)
    assert calls.argvs == [["set", f"{tmp_path.as_posix()}/shop.yaml", "protection", kept]]
