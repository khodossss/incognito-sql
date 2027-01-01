"""The commands the agent hands to the human must work as printed, on each system."""

from pathlib import Path

import pytest

from incognito_sql import shell
from incognito_sql.project.words import allow_step, start
from incognito_sql.setup.local import OWN
from incognito_sql.setup.model import render


@pytest.mark.parametrize("step", [start, lambda r, p: allow_step(r, "SHOP_DSN", p, "tsql", None)])
def test_linux_and_macos_get_a_file_and_the_shell_line(
    step: "object", monkeypatch: pytest.MonkeyPatch
) -> None:
    assert callable(step)
    monkeypatch.setattr(shell, "WINDOWS", False)
    said = step("run", Path("p"))
    file = "~/.config/incognito-sql/shop_dsn.env"
    assert f"--project p --env-file {file}`" in said  # without it `secret` refuses there
    assert f"set -a; . {file}; set +a" in said
    monkeypatch.setattr(shell, "WINDOWS", True)
    assert "--env-file" not in step("run", Path("p"))


def test_the_human_is_told_when_the_client_must_be_restarted() -> None:
    said = allow_step("run", "SHOP_DSN", Path("p"), "tsql", None)
    assert "started with another address in that variable: they restart the client" in said


@pytest.mark.parametrize("step_id", ["allow", "password"])
def test_the_human_s_commands_name_the_config_by_its_whole_path(step_id: str) -> None:
    [step] = [s for s in OWN.steps if s.id == step_id]
    argv = render(step, {"config": "conf/shop.yaml"}) or []
    config = Path(argv[argv.index("--config") + 1])
    assert config.is_absolute()
    assert config == Path("conf/shop.yaml").absolute()
