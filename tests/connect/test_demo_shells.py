"""What `demo` prints works when pasted: each block is run by the shell it names."""

import ast
import base64
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from incognito_sql import demo, shell
from incognito_sql.cli import main
from incognito_sql.connect import release

WINDOWS = os.name == "nt"
POWERSHELL = shutil.which("powershell") if WINDOWS else None
SHOW = "import os; print(ascii(os.environ['DEMO_SHOP_DSN']))"
WORDS = "import sys; print(ascii(sys.argv[1:]))"
FOLDERS = ["shop", "Jo O'Neil & co"]
PRINTED = "claude mcp add --scope project shop"  # what the pasted `connect` prints


def _bash() -> str | None:
    """Return bash; on Windows the one Git brings, not WSL's launcher in System32."""
    if not WINDOWS:
        return shutil.which("bash")
    git = shutil.which("git")
    found = [p / "bin" / "bash.exe" for p in Path(git).parents] if git else []
    return next((str(p) for p in found if p.exists()), None)


def _blocks(out: str) -> dict[str, str]:
    """Return the indented commands under each heading of the demo's text."""
    blocks: dict[str, list[str]] = {}
    heading = ""
    for line in out.splitlines():
        if line.startswith("  "):
            blocks.setdefault(heading, []).append(line.strip())
        else:
            heading = line
    return {head: "\n".join(lines) for head, lines in blocks.items()}


def _demo(folder: Path, capsys: pytest.CaptureFixture[str]) -> tuple[dict[str, str], str]:
    assert main(["demo", str(folder)]) == 0
    blocks = _blocks(capsys.readouterr().out)
    return blocks, f"sqlite:///{(folder / 'shop.db').resolve().as_posix()}"


def _one(blocks: dict[str, str], word: str) -> str:
    (found,) = (text for head, text in blocks.items() if word in head)
    return found


def _run(argv: list[str], cwd: Path) -> list[str]:
    """Run the shell where `incognito-sql` is this checkout's, without a DSN of its own."""
    env = {k: v for k, v in os.environ.items() if k != demo.DSN_ENV}
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    run = subprocess.run(  # noqa: S603 -- the demo's own lines, over invented data
        argv, capture_output=True, text=True, check=False, env=env, cwd=cwd, timeout=60
    )
    assert run.returncode == 0, run.stderr
    return run.stdout.splitlines()


def _powershell(script: str, cwd: Path) -> list[str]:
    assert POWERSHELL is not None
    stop = "$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'\n"
    encoded = base64.b64encode((stop + script).encode("utf-16-le")).decode()
    return _run([POWERSHELL, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded], cwd)


@pytest.mark.skipif(POWERSHELL is None, reason="needs Windows PowerShell")
@pytest.mark.parametrize("name", FOLDERS)
def test_powershell_runs_its_block(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    blocks, dsn = _demo(tmp_path / name, capsys)
    show = f"& {shell.literal(sys.executable)} -c {shell.literal(SHOW)}"
    lines = _powershell(_one(blocks, "PowerShell:") + "\n" + show, tmp_path)
    assert lines[0].startswith(PRINTED)
    assert lines[-1] == ascii(dsn)


@pytest.mark.skipif(POWERSHELL is None, reason="needs Windows PowerShell")
@pytest.mark.parametrize("name", FOLDERS)
def test_powershell_runs_the_line_that_keeps_the_variable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    blocks, dsn = _demo(tmp_path / name, capsys)
    line = _one(blocks, "your user in PowerShell")
    assert line.endswith(", 'User')")
    line = line.replace("'User'", "'Process'")  # never this machine's own settings
    show = f"& {shell.literal(sys.executable)} -c {shell.literal(SHOW)}"
    assert _powershell(line + "\n" + show, tmp_path) == [ascii(dsn)]


@pytest.mark.skipif(_bash() is None, reason="needs bash")
@pytest.mark.parametrize("name", FOLDERS)
def test_bash_runs_its_block(tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str) -> None:
    blocks, dsn = _demo(tmp_path / name, capsys)
    block = _one(blocks, "Git Bash:" if WINDOWS else "In your shell:")
    python = Path(sys.executable).as_posix()
    script = f'set -e\n{block}\n"{python}" -c "{SHOW}"\n'
    lines = _run([_bash() or "", "--noprofile", "--norc", "-c", script], tmp_path)
    assert lines[0].startswith(PRINTED)
    assert lines[-1] == ascii(dsn)


def _printed(folder: Path, capsys: pytest.CaptureFixture[str]) -> tuple[str, str]:
    """Return the line `connect` prints and the config it names; ``claude`` shows its words."""
    assert main(["demo", str(folder)]) == 0
    config = folder / "shop.yaml"
    capsys.readouterr()
    assert main(["connect", "claude-code", "--config", str(config)]) == 0
    line = capsys.readouterr().out.strip()
    assert line.startswith("claude mcp add ")
    return line.removeprefix("claude "), str(config.resolve())


@pytest.mark.skipif(_bash() is None, reason="needs bash")
@pytest.mark.parametrize("name", FOLDERS)
def test_bash_reads_the_line_connect_prints(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    line, config = _printed(tmp_path / name, capsys)
    script = f'"{Path(sys.executable).as_posix()}" -c "{WORDS}" {line}'
    (words,) = _run([_bash() or "", "--noprofile", "--norc", "-c", script], tmp_path)
    assert ast.literal_eval(words)[-1] == config


@pytest.mark.skipif(POWERSHELL is None, reason="needs Windows PowerShell")
@pytest.mark.parametrize("name", FOLDERS)
def test_powershell_reads_the_line_connect_prints(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    line, config = _printed(tmp_path / name, capsys)
    script = f"& {shell.literal(sys.executable)} -c {shell.literal(WORDS)} {line}"
    (words,) = _powershell(script, tmp_path)
    assert ast.literal_eval(words)[-1] == config


@pytest.mark.parametrize("windows", [True, False])
@pytest.mark.parametrize(
    ("published", "uvx", "expected"),
    [("9.9.9", "uvx", True), ("9.9.9", None, False), (None, "uvx", False)],
)
def test_the_next_command_does_not_rely_on_an_installed_script(  # noqa: PLR0913 -- the cases
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    *,
    windows: bool,
    published: str | None,
    uvx: str | None,
    expected: bool,
) -> None:
    """`uvx incognito-sql demo` leaves no `incognito-sql` on the PATH for the next line."""
    monkeypatch.setattr(shell, "WINDOWS", windows)
    monkeypatch.setattr(release, "release", lambda: published)
    monkeypatch.setattr(release, "which", lambda _: uvx)
    blocks, _ = _demo(tmp_path, capsys)
    commands = [
        line for text in blocks.values() for line in text.splitlines() if " connect " in line
    ]
    assert len(commands) == (2 if windows else 1)
    monkeypatch.setenv(demo.DSN_ENV, "sqlite://")
    assert main(["connect", "claude-code", "--config", str(tmp_path / "shop.yaml")]) == 0
    commands.append(capsys.readouterr().err.rsplit("account: ", 1)[-1])
    for line in commands:
        words = line.replace("'", "").split()
        assert words[: 2 if expected else 1] == (
            ["uvx", "incognito-sql==9.9.9"] if expected else ["incognito-sql"]
        )
