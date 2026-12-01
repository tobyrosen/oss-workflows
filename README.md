# oss-workflows

Reusable GitHub Actions workflows (CI + release) shared by my public projects.

- `ci.yml` — secrets scan (gitleaks, blocking), pre-commit checks, per-language test/lint jobs. Call with `uses: tobyrosen/oss-workflows/.github/workflows/ci.yml@v1`.
- `release.yml` — release-please (Conventional Commits → Release PR → tagged GitHub Release) plus per-profile release assets. Call with `uses: tobyrosen/oss-workflows/.github/workflows/release.yml@v1`.

`v1` is a rolling tag: callers pin `@v1` and pick up fixes when the tag moves. Breaking changes get a new major tag.

## License

MIT

## v4.3 (one job)

The reusable workflow runs every check in one job named `ci`, giving callers one required check, `ci / ci`.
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

Shared CI runs Bandit’s built-in rules only. The Bandit step fails when the policy revision declares a plugin
provider, enables an unknown test ID, or supplies dependency metadata that CI cannot inspect without executing
project code. Pull requests use the base revision’s policy.

Node, PHP, Go and Rust test commands determine their steps’ exit status.

The blocking Socket scan runs on pushes, scheduled runs, and pull requests from the same repository
when the caller supplies `SOCKET_SECURITY_API_KEY` as a reusable-workflow secret or uses `secrets: inherit`.
Socket runs before the Node dependency audit.
