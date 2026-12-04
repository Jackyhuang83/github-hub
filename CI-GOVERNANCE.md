# CI governance

Apply these rules to existing workflows rather than replacing working build and release pipelines.

- Run official project checks, actionlint, shellcheck and Gitleaks in an isolated development environment before a coherent push. Scan staged changes and candidate history; never upload real credentials, even to private repositories.
- Cancel superseded PR verification jobs, with a distinct group for each workflow/job and PR number. Give non-PR runs a unique run ID so release and manual jobs cannot cancel one another.
- Use impact-based conditions only for optional heavy tests. Keep required checks unconditional or use an always-running aggregate gate that checks every required result and refuses unexpected skips. Do not use top-level path filters on a required workflow.
- Retain full regression and secret scanning for releases. Use least-privilege permissions, pinned dependencies, lockfile-keyed dependency caches, scoped build caches and minimal artifact retention. Never cache credentials.
- Measure each affected job before and after migration; separate execution seconds, rounded runner minutes and billed compute. Do not claim savings from a candidate that has not been deployed.

Example job-level concurrency (replace the job identifier with a unique name):

```yaml
concurrency:
  group: verify-example-${{ github.event_name }}-${{ github.event.pull_request.number || github.run_id }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
```

Acceptance: superseded PR jobs cancel; unrelated PRs, manual runs and releases retain their behavior; all required checks pass; failed security checks block merging. Repository-specific evidence stays private.

References:
- https://docs.github.com/en/actions/concepts/workflows-and-actions/concurrency
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- https://docs.github.com/en/actions/reference/security/secure-use
