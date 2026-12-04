# Compute budget

Use the account's current included compute allowance as the ceiling, not an assumed number of runner minutes. Default to standard hosted runners; never authorize paid overage automatically.

For a GitHub Pro allowance of USD 18/month, the routine ceiling is USD 12.60 (70%) and the reserve is USD 5.40 (30%). At the documented example Linux rate of USD 0.006/minute this corresponds to 2100 and 900 minutes, respectively. Other runner types and eligible cloud sandbox usage share compute differently. Recheck current pricing and entitlement before applying this example.

Use the official metered usage report for actual consumption and the official billing API where authorized. A zero overage budget is a separate control; do not mistake gross usage or zero net charges for remaining included compute. Account for delayed reporting. Never store personal billing reports or authentication credentials in this public repository.

Before routine CI, compare reported eligible usage plus pending-job estimates against the routine ceiling. If reporting is missing or stale, avoid discretionary heavy jobs; do not waive mandatory safety and release gates. Reserve capacity for necessary regression and urgent fixes. No automatic purchases or persistent self-hosted fallback. Record measured usage and reconcile against billing after each batch.

Official references:
- https://docs.github.com/en/billing/concepts/product-billing/github-actions
- https://docs.github.com/en/billing/reference/product-usage-included
- https://docs.github.com/en/billing/tutorials/automate-usage-reporting
- https://docs.github.com/en/billing/tutorials/gather-insights

Acceptance: verify the actual account allowance, spending block, current eligible usage, and a measured before/after sample. This policy alone does not enforce an account budget or demonstrate savings.
