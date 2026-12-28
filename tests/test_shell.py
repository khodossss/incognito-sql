"""Printed commands are quoted for the operator's shell: PowerShell on Windows, else POSIX."""

import base64
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from incognito_sql import shell
from incognito_sql.cli import main
from incognito_sql.connect.clients import block, stdio

TYPOGRAPHIC = chr(0x2019)  # PowerShell ends a quoted string at it as at an apostrophe
AWKWARD = rf"C:\Users\Jo O'Neil\My Shop{TYPOGRAPHIC}s\shop.yaml"  # and spaces
WORDS = [
    "--config",
    AWKWARD,
    "it's $HOME `x` !1",
    "--",
    "x=${X}",
    "a,b",
    "@all",
    "$HOME",
    "",
    "plain-word",
]


@pytest.mark.parametrize("windows", [True, False])
def test_each_form_quotes_an_awkward_path(
    monkeypatch: pytest.MonkeyPatch, *, windows: bool
) -> None:
    monkeypatch.setattr(shell, "WINDOWS", windows)
    line = shell.join(["incognito-sql", "check", "--config", AWKWARD])
    if windows:
        assert line == f'incognito-sql check --config "{AWKWARD}"'
    else:
        assert shlex.split(line) == ["incognito-sql", "check", "--config", AWKWARD]


@pytest.mark.skipif(shutil.which("powershell") is None, reason="needs Windows PowerShell")
def test_powershell_reads_its_form_back() -> None:
    code = "import sys; print(ascii(sys.argv[1:]))"
    words = [shell.powershell(w) for w in (sys.executable, "-c", code, *WORDS)]
    script = "& " + " ".join(words)
    encoded = base64.b64encode(script.encode("utf-16-le")).decode()
    run = subprocess.run(  # noqa: S603 -- our own interpreter, our own words
        ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    )
    assert run.stdout.strip() == ascii([w for w in WORDS if w])  # 5.1 drops an empty word


def test_a_windows_path_is_quoted_so_that_git_bash_reads_it_too() -> None:
    path = r"C:\Users\jo\shop.yaml"
    assert shlex.split(shell.powershell(path)) == [path]  # bare, bash drops the backslashes


@pytest.mark.parametrize("path", [AWKWARD, r"C:\it's\a;b & (c) #1.yaml", r"D:\O'Neil\%TEMP%\x"])
def test_a_path_with_an_apostrophe_reads_the_same_in_git_bash(path: str) -> None:
    assert shell.powershell(path) == f'"{path}"'
    assert shlex.split(shell.powershell(path)) == [path]


@pytest.mark.parametrize(
    "word",
    ["it's $HOME", "it's `x`", "it's !1", 'it\'s "x"', r"\\nas\it's", "it's\\", "it's \u201cx"],
)
def test_a_word_that_double_quotes_would_change_keeps_powershell_s_form(word: str) -> None:
    assert shell.powershell(word) == shell.literal(word)


def test_a_powershell_literal_is_quoted_even_when_plain() -> None:
    assert shell.literal("sqlite:///C:/shop.db") == "'sqlite:///C:/shop.db'"
    assert shell.literal("O'Neil") == "'O''Neil'"


@pytest.mark.parametrize("windows", [True, False])
def test_claude_code_s_command_is_in_the_operator_s_form(
    monkeypatch: pytest.MonkeyPatch, *, windows: bool
) -> None:
    monkeypatch.setattr(shell, "WINDOWS", windows)
    line = block(
        "claude-code", stdio("shop", Path(AWKWARD), "SHOP_DSN", "sqlite", release=None, python="py")
    )
    assert (f'"{Path(AWKWARD).resolve()}"' in line) is windows
    assert "'SHOP_DSN=${SHOP_DSN}'" in line  # single quotes: neither shell expands it
    if not windows:  # the entry names the config by its absolute path, as the OS resolves it
        assert str(Path(AWKWARD).resolve()) in shlex.split(line)


@pytest.mark.parametrize("windows", [True, False])
def test_demo_says_how_to_set_the_dsn_in_the_operator_s_shell(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    *,
    windows: bool,
) -> None:
    monkeypatch.setattr(shell, "WINDOWS", windows)
    folder = tmp_path / "Jo O'Neil"
    assert main(["demo", str(folder)]) == 0
    out = capsys.readouterr().out
    assert ("$env:DEMO_SHOP_DSN = 'sqlite:///" in out) is windows
    assert ("[Environment]::SetEnvironmentVariable('DEMO_SHOP_DSN', " in out) is windows
    assert ("restart the client" in out) is windows
    assert "export DEMO_SHOP_DSN=" in out  # on Windows for Git Bash
    assert ("O''Neil" in out) is windows
