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

Python projects run pytest discovery on every CI run. For projects that intentionally have zero tests, set
`with: { allow-no-tests: true }` in the caller. Other pytest failures still block CI.

Shared CI runs Bandit's built-in rules only. Bandit plugins are unsupported. A policy revision that declares
another distribution with `bandit` in its name or enables an unknown Bandit test ID fails the Bandit step.
Pull requests use the base revision's policy.

Node and PHP checks require a positive test count from a supported runner. For a reviewed custom runner
that succeeds without a readable count, set `with: { test-count: unverified }` in the caller. A structured
count of zero or recognized zero-test output on stdout or stderr still fails.

For the blocking Socket scan on pushes and scheduled runs, pass
`SOCKET_SECURITY_API_KEY` as a reusable-workflow secret or use `secrets: inherit`.
Pull requests show a skip notice because Socket manifest selection and generation require a trusted checkout.
