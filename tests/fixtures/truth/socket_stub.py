"""Exercise the public Socket scripts offline with PyYAML and a restricted PATH."""
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


jobs = yaml.safe_load(Path(".github/workflows/ci.yml").read_text())["jobs"]
ci = jobs["ci"]
gate = next(step for step in ci["steps"] if step.get("id") == "socket-result")
scan = jobs["socket"]["steps"][-1]
require(ci["needs"] == "socket" and ci["if"] == "${{ always() }}", "Socket dependency changed")
require(scan["name"] == "Socket supply-chain scan (blocking when configured)", "missing scan")
require(not any(s.get("continue-on-error") for s in (scan, gate)), "Socket must block")
require(scan["env"] == {"SOCKET_CLI_API_TOKEN": "${{ secrets.SOCKET_SECURITY_API_KEY }}"},
        "unexpected Socket credential binding")

# Use only local commands. The fake installer cannot call npm or the Socket service.
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    for name in ("mktemp", "rm"):
        (root / name).symlink_to(shutil.which(name))
    installer = root / "npm"
    installer.write_text("""#!/bin/bash -e
[[ -z "${SOCKET_CLI_API_TOKEN+x}" ]]
[[ $1 == install && $2 == --global && $3 == --prefix && $4 == "$PWD" && $5 == socket@1.1.147 ]]
/bin/mkdir bin
/bin/cp "$RUNNER_TEMP/cli" bin/socket
""")
    installer.chmod(0o700)
    cli = root / "cli"
    cli.write_text("""#!/bin/bash -e
[[ -n "$SOCKET_CLI_API_TOKEN" && $1 == scan && $2 == create ]]
[[ " $* " == *" --report-level=error "* && " $* " == *" --no-interactive "* ]]
echo "Socket stub called"
exit "$STUB_EXIT"
""")
    cli.chmod(0o700)

    def run(step, **env):
        return subprocess.run(
            ["/bin/bash", "-eo", "pipefail", "-c", step["run"]], cwd=root,
            env=dict(PATH=directory, RUNNER_TEMP=directory, GITHUB_REPOSITORY="example/test",
                     GITHUB_REF_NAME="test", **env), text=True, capture_output=True,
        )

    for configured, code in [(False, 0), (True, 0), (True, 17)]:
        result = run(scan, SOCKET_CLI_API_TOKEN="stub" if configured else "", STUB_EXIT=str(code))
        message = "Socket stub called" if configured else "Socket scan skipped because no API key"
        require(result.returncode == code and message in result.stdout, "wrong scan exit or path")
        require(not list(root.glob("fleet-ci-socket.*")), "Socket temporary files retained")
        print(f"Offline Socket configured={configured} exit={code} cleanup verified")

    # Parse only the two literal comparisons. Never evaluate arbitrary Actions syntax.
    terms = gate["if"].removeprefix("${{ ").removesuffix(" }}").split(" && ")
    prefix = "needs.socket.result != '"
    require(len(terms) == 2 and all(t.startswith(prefix) and t.endswith("'") for t in terms),
            "unexpected Socket gate expression")
    allowed = {term[len(prefix):-1] for term in terms}
    for outcome in ("success", "skipped", "failure", "cancelled"):
        blocks = outcome not in allowed
        require(blocks == (outcome in ("failure", "cancelled")), "wrong Socket result policy")
        if blocks:
            result = run(gate)
            require(result.returncode == 1 and "::error::Socket scan did not succeed" in result.stdout,
                    "Socket result did not block")
        print(f"Offline Socket result={outcome} blocking={blocks}")
