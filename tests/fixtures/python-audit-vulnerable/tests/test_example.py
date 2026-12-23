from importlib.metadata import version

from fleet_ci_private_audit_fixture import VALUE


def test_private_project_is_installed():
    assert version("fleet-ci-private-audit-fixture") == "0.1.0"
    assert VALUE == 42
