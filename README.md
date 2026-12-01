# oss-workflows

Reusable GitHub Actions workflows (CI + release) shared by my public projects.

- `ci.yml` — secrets scan (gitleaks, blocking), pre-commit checks, per-language test/lint jobs. Call with `uses: tobyrosen/oss-workflows/.github/workflows/ci.yml@v1`.
- `release.yml` — release-please (Conventional Commits → Release PR → tagged GitHub Release) plus per-profile release assets. Call with `uses: tobyrosen/oss-workflows/.github/workflows/release.yml@v1`.

`v1` is a rolling tag: callers pin `@v1` and pick up fixes when the tag moves. Breaking changes get a new major tag.

## License

MIT

## v4.3

Use `ci / ci` as the required check. It reports Socket failures along with the other CI checks.
Every action is pinned to a full commit SHA. Call the workflow with its commit SHA:

```yaml
jobs:
  ci:
    uses: tobyrosen/oss-workflows/.github/workflows/ci.yml@<v4.3 commit sha> # v4.3
```

The public workflow always uses the GitHub-hosted `ubuntu-latest` runner.
v4.3 removes the `runner` input and the `CI_RUNNER` override.

CI runs pytest when it detects Python test files or pytest configuration. If pytest can collect zero tests by design,
set `with: { allow-no-tests: true }` in the caller to accept exit code 5. Other pytest failures block CI.

Shared CI runs Bandit 1.9.4 with its built-in rules. The Bandit step checks for `bandit.plugins` in
`pyproject.toml`, `setup.cfg` and `setup.py`. It also rejects dependency distribution names starting
with `bandit-` or `bandit_` in `requirements*.txt`, project and Poetry dependency declarations in
`pyproject.toml`, and package entries in `uv.lock`. Matches and unknown enabled test IDs fail CI.
On pull requests, Bandit scans the proposed code twice, once with the base revision's policy and
once with the proposed revision's policy. Both passes must succeed.

Node, PHP, Go and Rust test steps fail if the test command fails or if detected tests yield no evidence
that any tests ran.

OSV-Scanner uses `osv-scanner.toml` from the revision being scanned. Review new OSV ignores in the pull
request diff as you would inline suppressions.

The blocking Socket scan runs on pushes, scheduled runs, and pull requests from the same repository
when the caller supplies `SOCKET_SECURITY_API_KEY` as a reusable-workflow secret or uses `secrets: inherit`.
The dedicated `socket` job checks out the repository and runs the scan. Fork pull requests skip that job
and proceed to `ci`.
