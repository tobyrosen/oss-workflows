import sys
from importlib.metadata import version
from pathlib import Path


def test_requirements_are_installed_in_venv_on_python_312():
    assert sys.version_info[:2] == (3, 12)
    assert Path(sys.prefix).name == ".venv"
    assert version("h11") == "0.16.0"
