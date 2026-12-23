import sys


def test_uses_minimum_python():
    assert sys.version_info[:2] == (3, 13)
