"""Build a private, disposable Git history. Never write a marker into the host tree."""
import os
import random
import shutil
import string
import subprocess
import sys
from pathlib import Path

fixtures = Path(__file__).resolve().parents[1]
case = sys.argv[1]


def git(*args):
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false",
         "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
        text=True,
    ).strip()


def commit(message):
    git("add", "--all")
    git("commit", "--quiet", "-m", message)
    return git("rev-parse", "HEAD")


def replace(name, before, after):
    file = Path(name)
    text = file.read_text()
    if text.count(before) != 1:
        raise ValueError(f"Missing unique seed in {name}")
    file.write_text(text.replace(before, after))


def scans(finding):
    marker = Path("history.txt")
    sample = "".join(random.Random(42).sample(string.ascii_letters + string.digits, 36))
    marker.write_text(("gh" + "p_" + sample if finding else "ordinary") + "\n")
    base = commit("add history sample")
    marker.unlink()

    lock = "python-audit-vulnerable/uv.fixture.lock" if finding else "python-audit-clean/uv.lock"
    shutil.copyfile(fixtures / lock, "uv.lock")
    if finding:
        Path("osv-scanner.toml").write_text("# fixture policy, no exceptions\n")
    version = "4.17.20" if finding else "4.18.1"
    Path("package.json").write_text(
        '{"name":"fleet-lock","version":"1.0.0","private":true,"dependencies":{"lodash":"'
        + version + '"}}\n'
    )

    # Match p/github-actions' github-actions-mutable-action-tag in the pinned scanner.
    ref = "v7" if finding else "3d3c42e5aac5ba805825da76410c181273ba90b1"
    Path(".github/workflows").mkdir(parents=True)
    Path(".github/workflows/probe.yml").write_text(
        "on: push\njobs:\n  probe:\n    runs-on: ubuntu-latest\n    steps:\n"
        f"      - uses: actions/checkout@{ref}\n"
    )
    Path(".semgrep").mkdir()
    Path(".semgrep/fixture.yml").write_text(
        "rules:\n  - id: fleet-setting\n    languages: [python]\n"
        "    message: invalid setting\n    severity: ERROR\n    pattern: fleet_setting(0)\n"
    )
    Path("probe.py").write_text("fleet_setting(0)\n" if finding else "fleet_setting(1)\n")
    head = commit("Claude-Session: synthetic" if finding else "remove history sample")
    if git("rev-list", "--count", "HEAD") != "2" or marker.exists():
        raise RuntimeError("expected a deletion in a two-commit history")
    return base, head


def projects():
    shutil.copytree(fixtures / "truth/project", ".", dirs_exist_ok=True)
    setting = Path("setting.txt")
    setting.write_text("enabled=true\n")
    base = commit("initial project")
    if case == "projects-clean":
        # Exercise the actual Linux prerequisite install without building a GUI.
        with Path("Cargo.toml").open("a") as file:
            file.write('\n[package.metadata.tauri]\nproductName = "Fleet Fixture"\n')
    elif case == "projects-tests":
        replace("sum_test.go", "!= 5", "!= 6")
        replace("src/main.rs", ", 5,", ", 6,")
        replace("SumTest.php", "'5'", "'6'")
    elif case == "projects-diagnostics":
        setting.write_text("enabled=maybe\n")
        replace("src/main.rs", "fn main()", "#[deny(clippy::unwrap_used)]\nfn main()")
        replace("src/main.rs", 'expect("missing hook mode")', "unwrap()")
        replace("lib/sum.php", "$a + $b;", "$a + ;")
    elif case == "projects-advisory":
        setting.write_text("enabled=true  \n")
    else:
        raise ValueError(case)
    return base, commit("exercise project gates")


os.chdir(sys.argv[2])
git("init", "--quiet")
if case in ("scan-clean", "scan-findings"):
    base, head = scans(case == "scan-findings")
else:
    base, head = projects()
with open(os.environ["GITHUB_OUTPUT"], "a") as output:
    print(f"parent={base}\nrevision={head}", file=output)
