"""Gate the result sent to the always-run verifier on independent tool evidence."""
import json
import os
import subprocess
from pathlib import Path

case = os.environ["FIXTURE"]
steps = json.loads(os.environ["STEPS"])
proof = Path(os.environ["RUNNER_TEMP"]) / "fleet-proof"
pr = os.environ["GITHUB_EVENT_NAME"] == "pull_request"
failures = set()
errors = []


def require(ok, message):
    if not ok:
        errors.append(message)
        print(f"::error::{case} {message}", flush=True)


def check(name, failed=False, advisory=False, skipped=False):
    expected = "skipped" if skipped else "failure" if failed else "success"
    actual = steps[name]["outcome"]
    print(f"{name} expected {expected}, observed {actual}")
    require(actual == expected, f"{name} expected {expected}, got {actual}")
    conclusion = "success" if advisory else expected
    require(steps[name]["conclusion"] == conclusion, f"{name} incorrect blocking policy")
    if failed:
        failures.add(name)


def passed(names):
    for name in names.split():
        check(name)


def output(name, key):
    value = steps[name]["outputs"][key]
    require(value, f"{name} missing {key}")
    return value


def removed(name, key):
    path = output(name, key)
    require(not os.path.lexists(path), f"{name} temporary path still exists")
    print(f"{name} cleanup confirmed")


def read(name):
    return (proof / name).read_text()


def report(name):
    return json.loads(read(name + ".json"))


def status(name, expected):
    code = int(read(name + ".exit"))
    require(code == expected, f"{name} expected exit {expected}, got {code}")
    print(f"{name} exit {code}")


def log(name, expected, *messages):
    status(name, expected)
    text = read(name + ".log")
    for message in messages:
        require(message in text, f"{name} missing {message!r}")
        print(f"{name} matched {message}")
    return text


def version(*command):
    text = subprocess.check_output(command, text=True, stderr=subprocess.STDOUT).strip()
    require(text, f"missing version of {command[0]}")
    print(text.splitlines()[0])


def osv(name, lock, ecosystem, package, pin, advisory, finding):
    data = report(name)
    require(not data.get("experimental_generic_findings"), f"{name} unexpected generic findings")
    matches = []
    for result in data["results"]:
        require(Path(result["source"]["path"]).name == lock, f"{name} wrong lock")
        for item in result["packages"]:
            pkg = item["package"]
            vulns = item.get("vulnerabilities", [])
            if (pkg["ecosystem"], pkg["name"], pkg["version"]) == (ecosystem, package, pin):
                matches.append({key for v in vulns for key in [v["id"], *v.get("aliases", [])]})
            else:
                require(not vulns, f"{name} unrelated vulnerable package")
    require(len(matches) == 1, f"{lock} missing unique {package} {pin}")
    ids = matches[0]
    require(advisory in ids if finding else not ids, f"{lock} unexpected advisories {sorted(ids)}")
    print(f"OSV-Scanner v2.7.1 {lock} {package} {pin} {sorted(ids)}")


def semgrep(name, finding, repo_rule):
    status(name, int(finding))
    data = report(name)
    require(data["version"] == "1.172.0" and data["errors"] == [], f"{name} version or scan errors")
    workflow = ".github/workflows/probe.yml"
    require({workflow, "probe.py"} <= set(data["paths"]["scanned"]), f"{name} skipped targets")
    baseline = "yaml.github-actions.security.github-actions-mutable-action-tag.github-actions-mutable-action-tag"
    expected = [(baseline, workflow, 6)] if finding else []
    if finding and repo_rule:
        expected.append(("semgrep.fleet-setting", "probe.py", 1))
    found = [(r["check_id"], r["path"], r["start"]["line"]) for r in data["results"]]
    print(f"Semgrep {data['version']} {name} scanned {workflow} and probe.py, findings {found}")
    require(sorted(found) == sorted(expected), f"{name} wrong rule, path or line")


def scans():
    finding = case == "scan-findings"
    passed("osv-config hooks-node reports remove-osv remove-lock")
    for step in ("history", "osv-python", "semgrep", "messages", "node-audit", "osv-npm"):
        check(step, finding)
    require(output("node-audit", "generated-lock") == "true", "missing generated npm lock")
    removed("osv-config", "directory")
    removed("node-audit", "npm-lock")
    if pr:
        passed("scan-policy remove-policy")
        require(output("scan-policy", "base") == os.environ["PR_BASE"], "wrong trusted base")
        removed("scan-policy", "directory")
        print(f"Verified PR policy at {os.environ['PR_BASE']} and removed base and source")
    if not finding:
        check("event-guard")
        require(output("event-guard", "simulated") == "true", "missing simulated event rejection")
    history = report("history")
    require(read("history.version").strip().lstrip("v") == "8.21.2", "unexpected Gitleaks version")
    log("history", int(finding), "2 commits scanned")
    require(len(history) == int(finding), "wrong Gitleaks finding count")
    if finding:
        hit = history[0]
        require((hit["RuleID"], hit["File"], hit["StartLine"], hit["Commit"], hit["Secret"]) ==
                ("github-pat", "history.txt", 1, output("project", "parent"), "REDACTED"),
                "wrong history rule, location, commit or redaction")
        print("Gitleaks 8.21.2 github-pat history.txt:1 in deleted parent, redacted")
        log("messages", 1, "::error::PR commit messages contain session links")
    else:
        log("messages", 0)
    osv("python", "uv.lock", "PyPI", "h11", "0.14.0" if finding else "0.16.0",
        "GHSA-vqfr-h8mv-ghfj", finding)
    lodash = "GHSA-35jh-r3h4-6jhm"
    osv("npm", "package-lock.json", "npm", "lodash", "4.17.20" if finding else "4.18.1",
        lodash, finding)
    status("audit", int(finding))
    print("npm", read("audit.version").strip())
    audit = report("audit")
    require(not audit.get("error"), "npm audit tool error")
    issues = audit["vulnerabilities"]
    if finding:
        require(set(issues) == {"lodash"} and any(
            isinstance(v, dict) and v["url"].endswith("/" + lodash) for v in issues["lodash"]["via"]
        ), "npm audit missed the intended lodash advisory")
    else:
        require(not issues, "unexpected npm audit finding")
    semgrep("semgrep-first", finding, not pr)
    if pr:
        semgrep("semgrep-proposed", finding, True)


def projects():
    broken = case == "projects-tests"
    diagnostics = case == "projects-diagnostics"
    advisory = case == "projects-advisory"
    passed("python-setup hooks-rust hooks-install go-checkout go-setup go-build go-vet "
           "rust-checkout rust-setup rust-dependencies php-checkout php-setup php-install")
    for tool in ("pre-commit", "rustc", "cargo", "php", "composer"):
        version(tool, "--version")
    version("go", "version")
    check("structural", diagnostics)
    check("style", advisory or diagnostics, advisory=True)
    check("patch", advisory, advisory=True)
    log("structural", int(diagnostics), "hook id: check-setting",
        "setting.txt:1: invalid setting" if diagnostics else "checked setting.txt (structure)")
    # The public advisory pass runs the structural hook a second time.
    log("style", int(advisory or diagnostics), "hook id: check-setting",
        "setting.txt:1: invalid setting" if diagnostics else "checked setting.txt (structure)",
        "hook id: trailing-whitespace",
        "setting.txt:1: trailing whitespace" if advisory else "checked setting.txt (style)")
    log("patch", 2 if advisory else 0, "setting.txt:1: trailing whitespace." if advisory else "exercise project gates")
    check("go-test", broken)
    events = [json.loads(line) for line in log("go-test", int(broken)).splitlines() if line.startswith("{")]
    actions = [e["Action"] for e in events if e.get("Test") == "TestSum" and e["Package"] == "example.org/fleet"]
    require("run" in actions and actions[-1] == ("fail" if broken else "pass"), "wrong Go test result")
    if broken:
        require(any("fixture: incorrect Go sum" in e.get("Output", "") for e in events), "wrong Go failure")
    if case == "projects-clean":
        require(output("rust-dependencies", "installed") == "true", "missing Tauri system packages")
    check("rust-test", broken)
    check("clippy", diagnostics, skipped=broken)
    if broken:
        log("rust-test", 101, "test check_sum ... FAILED", "fixture: incorrect Rust sum", "0 passed; 1 failed")
    else:
        log("rust-test", 0, "test check_sum ... ok", "1 passed; 0 failed")
        if diagnostics:
            log("clippy", 101, "clippy::unwrap_used", "src/main.rs", "used \x60unwrap()\x60")
        else:
            log("clippy", 0, "Finished")
    log("php-install", 0, "from lock file", "fleet/addition", "1.0.0")
    check("php-build", diagnostics)
    check("php-test", broken, skipped=diagnostics)
    if diagnostics:
        # GNU xargs maps php -l's exit 255 to 124.
        log("php-build", 124, "syntax error", "Errors parsing lib/sum.php")
    else:
        log("php-build", 0, "No syntax errors detected in lib/sum.php", "built result.txt")
        log("php-test", int(broken), "fixture: incorrect PHP sum" if broken else "OK (1 test)")


def node():
    passed("hooks-node node-audit node-checkout node-setup node-install remove-lock eslint typescript node-build prettier")
    removed("node-audit", "npm-lock")
    check("node-test", case != "node-tools")
    if case == "node-tools":
        passed("python-setup hooks-node-install hooks-install structural style")
        require(output("hooks-node-install", "manager") == "npm", "wrong hook installer")
        for hook in ("structural", "style"):
            log(hook, 0, "hook id: installed-typescript", "Version 5.9.3")
        root = Path(output("project", "directory"))
        for tool in ("eslint", "tsc", "prettier"):
            version(root / "node_modules/.bin" / tool, "--version")
        require(any(r["filePath"].endswith("/example.test.cjs") for r in report("eslint")), "ESLint skipped test")
        log("typescript", 0, "/sum.ts")
        log("node-build", 0, "tsc --project tsconfig.json")
        require((root / "dist/sum.js").is_file(), "no TypeScript output")
        log("node-test", 0, "ok 1 - compiled sum", "# pass 1")
        log("prettier", 0, "All matched files use Prettier code style")
    elif case == "node-zero-tests":
        log("node-test", 1, "# fail 0", "::error::Node test command reported no tests")
    else:
        title = "addition" if case == "node-test" else "a failing Node test remains blocking after later checks"
        log("node-test", 1, "not ok 1 - " + title, "ERR_ASSERTION", "# fail 1")


def python():
    passed("python-setup bandit python-audit-lock python-checkout")
    locked = case in ("python-audit-vulnerable", "python-audit-clean", "python-minimum-version")
    check("remove-python-lock", skipped=not locked)
    if locked:
        removed("python-audit-lock", "path")
    check("python-audit-installed", skipped=locked)
    if case == "python-audit-vulnerable":
        check("python-audit", True)
        require(output("python-audit", "known-finding") == "true", "wrong pip-audit advisory")
        return
    check("python-audit", skipped=not locked)
    passed("python-install python-tools pyright")
    check("lint", case == "python-lint")
    check("test", case in ("python-test", "python-zero-tests"))
    check("format", case == "python-format", advisory=True)
    if case == "python-lint":
        log("lint", 1, "F401", "math", "example.py")
    if case == "python-test":
        log("test", 1, "FAILED tests/test_example.py::test_addition", "assert (1 + 1) == 3")
    elif case == "python-zero-tests":
        log("test", 5, "1 deselected / 0 selected")
    if case == "python-format":
        log("format", 1, "example.py", "1 file would be reformatted")
    if case == "python-clean":
        log("pyright", 0, "0 errors")


passed("checkout project uv-setup")
check("socket-result", skipped=True)
expected_socket = "success" if os.environ["SAME_REPO_PR"] == "true" else "skipped"
require(os.environ["SOCKET_RESULT"] == expected_socket, "unexpected Socket job result")
check("socket-stub", skipped=case != "scan-clean")
check("required-config", failed=case == "missing-config", skipped=case != "missing-config")
if case == "missing-config":
    log("required-config", 1, "::error::The caller must provide .pre-commit-config.yaml")
    check("remove-sandbox")
    removed("project", "sandbox")
elif case.startswith(("scan-", "projects-")):
    check("remove-sandbox")
    removed("project", "sandbox")
    if case.startswith("scan-"):
        scans()
    else:
        projects()
elif case.startswith("node-"):
    node()
elif case.startswith("python-"):
    python()
else:
    raise SystemExit("Unknown fixture")
actual = {k for k, v in steps.items() if v["outcome"] in ("failure", "cancelled")}
require(failures == actual, f"unexpected failed steps {actual ^ failures}")
if errors:
    raise SystemExit(f"{case} failed {len(errors)} assertions")
print(f"{case} verified, job result {os.environ['RESULT']}")
