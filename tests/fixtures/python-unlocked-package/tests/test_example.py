import sys
from importlib.metadata import version
from pathlib import Path

from fleet_ci_unlocked_package_fixture import VALUE


def test_project_is_installed_in_venv_on_python_313():
    assert sys.version_info[:2] == (3, 13)
    assert Path(sys.prefix).name == ".venv"
    assert version("fleet-ci-unlocked-package-fixture") == "0.1.0"
    assert VALUE == 42
