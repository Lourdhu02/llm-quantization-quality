import tomllib
from pathlib import Path

import pytest

import quantkld
from quantkld.cli.main import main
from quantkld.errors import ExitCode

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def test_package_version_matches_pyproject() -> None:
    pyproject = tomllib.loads((REPOSITORY_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == quantkld.__version__


def test_version_option_prints_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["--version"])
    assert raised.value.code == 0
    assert quantkld.__version__ in capsys.readouterr().out


def test_no_command_is_a_usage_error() -> None:
    assert main([]) == ExitCode.USAGE


def test_exit_codes_follow_cli_spec() -> None:
    assert [code.value for code in ExitCode] == [0, 1, 2, 3, 4, 5, 6]
