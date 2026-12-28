"""The setup's steps as data: who may do what, and that every command parses."""

from pathlib import Path
from string import Formatter

import pytest

from incognito_sql.cli import _parser
from incognito_sql.core.config.protection import DEFAULT
from incognito_sql.setup.cases import CASES, case
from incognito_sql.setup.model import Answers, Case, Step, Who, fill, render

STEPS = [(c.name, s) for c in CASES for s in c.steps]
IDS = [f"{name}.{step.id}" for name, step in STEPS]
ANSWERS: Answers = {
    "client": "opencode",
    "dialect": "postgres",
    "folder": "proj",
    "name": "shop",
    "var": "SHOP_DSN",
    "file": "shop.db",
    "host": "db:5432/shop",
    "user": "reader",
    "port": "8766",
    "config": "proj/shop.yaml",
    "protection": "balanced",
}


def _secret(step: Step) -> bool:
    return step.run is not None and step.run[0] == "secret"


@pytest.mark.parametrize(("case", "step"), STEPS, ids=IDS)
def test_a_secret_is_never_the_agent_s(case: str, step: Step) -> None:
    assert not (step.who is Who.AGENT and _secret(step)), case


@pytest.mark.parametrize(("case", "step"), STEPS, ids=IDS)
def test_what_the_agent_asks_names_no_secret(case: str, step: Step) -> None:
    if step.who is Who.AGENT and step.ask is not None:
        words = step.ask.text.lower()
        assert not any(w in words for w in ("password", "token", "key", "secret")), case


@pytest.mark.parametrize(("case", "step"), STEPS, ids=IDS)
def test_a_condition_is_said_in_words(case: str, step: Step) -> None:
    assert (step.when is None) == (not step.only), case


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_step_ids_are_unique_in_a_case(case: Case) -> None:
    ids = [s.id for s in case.steps]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("posix", [False, True], ids=["windows", "posix"])
@pytest.mark.parametrize(("case", "step"), STEPS, ids=IDS)
def test_every_command_parses(case: str, step: Step, *, posix: bool) -> None:
    if not step.on(posix=posix):
        return
    answers = ANSWERS if step.applies(ANSWERS, posix=posix) else {**ANSWERS, "dialect": "sqlite"}
    assert step.applies(answers, posix=posix) or step.id.endswith("claude"), case
    argv = render(step, answers, posix=posix)
    if argv is not None:
        assert "<" not in " ".join(argv), (case, argv)  # every slot answered
        _parser().parse_args(argv)


@pytest.mark.parametrize(("case", "step"), STEPS, ids=IDS)
def test_a_step_names_its_env_file_off_windows_only(case: str, step: Step) -> None:
    windows, posix = render(step, ANSWERS), render(step, ANSWERS, posix=True)
    if step.env_file and windows is not None:
        assert posix == [*windows, "--env-file", fill(step.env_file, ANSWERS)], case
    else:
        assert posix == windows, case


def test_off_windows_every_variable_kept_goes_to_a_file() -> None:
    for name, step in STEPS:
        argv = render(step, ANSWERS, posix=True)
        if argv is not None and argv[0] in ("env", "secret"):
            assert "--env-file" in argv, (name, step.id)


def test_own_keeps_the_password_in_the_user_s_folder_that_its_entry_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "/home/u/.config")
    steps = {s.id: render(s, ANSWERS, posix=True) or [] for s in case("own").steps}
    for sid in ("password", "init", "recheck", "connect", "connect-claude", "check"):
        assert steps[sid][-2:] == ["--env-file", "/home/u/.config/incognito-sql/shop.env"], sid


def test_without_xdg_the_user_s_folder_is_dot_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    assert fill("{config_home}", {}) == (Path.home() / ".config").as_posix()


def test_closed_off_windows_keeps_the_client_s_token_for_the_shell_to_load(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", "/home/u/.config")
    closed = case("closed")
    token = next(s for s in closed.steps if s.id == "client-token")
    assert render(token, ANSWERS, posix=True)[-1] == "/home/u/.config/incognito-sql/shop-client.env"  # type: ignore[index]
    profile = next(s for s in closed.steps if s.id == "client-profile")
    assert profile.on(posix=True)
    assert not profile.on(posix=False)
    assert "shop-client.env" in fill(profile.say, ANSWERS)


def test_a_slot_left_unanswered_shows_its_name() -> None:
    step = next(s for _, s in STEPS if s.id == "init")
    assert render(step, {}) == [
        "init", "--dsn-env", "<var>", "--dialect", "<dialect>", "--out", "<config>"
    ]  # fmt: skip
    assert render(step, ANSWERS)[-1] == "proj/shop.yaml"  # type: ignore[index]


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_every_slot_is_answered_before_a_step_uses_it(case: Case) -> None:
    answers: Answers = {}
    for step in case.steps:
        assert _unanswered(step.say, answers) == [], (case.name, step.id)
        if step.ask is not None:
            answers[step.ask.id] = ANSWERS.get(step.ask.id, "x")
        for text in (*(step.run or ()), *step.writes, step.done):
            assert _unanswered(text, answers) == [], (case.name, step.id)


def _unanswered(text: str, answers: Answers) -> list[str]:
    names = {name for _, name, _, _ in Formatter().parse(text) if name}
    return sorted(n for n in names if fill(f"{{{n}}}", answers) == f"<{n}>")


def test_the_profile_the_setup_offers_is_the_server_s_default() -> None:
    [step] = [s for s in case("own").steps if s.id == "protection"]
    assert step.ask is not None
    assert step.ask.default == DEFAULT
