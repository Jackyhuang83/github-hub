# Temporary runner operating procedure

Use the official GitHub Actions runner with ephemeral or just-in-time registration. Do not deploy a permanent runner or write a custom scheduler. Prefer a fresh, dedicated disposable Linux VM only when standard hosted compute is insufficient and the infrastructure is explicitly approved.

1. Verify budget, repository scope and trusted workflow revision. Never run public fork or untrusted pull-request jobs on this host. Do not share a production host or mount production storage, credentials, sockets or networks.
2. Use GitHub's repository runner administration and official download and configuration instructions. Verify the runner package digest. Register a single-use runner with a dedicated label; keep registration material out of source, logs and command history.
3. Dispatch only the approved job using that label. Use least-privilege job permissions, no deployment credentials and explicit timeouts. Keep independent security checks on trusted hosted infrastructure where available.
4. Confirm job completion and runner deregistration. Remove the VM and its disks, snapshots and temporary credentials. A single-use registration does not sanitize a reused machine. Never reuse the execution environment without rebuilding it.
5. Confirm no runner remains registered, no job remains queued against its label, and hosted execution is restored. Record sanitized acceptance evidence privately.

Official references:
- https://docs.github.com/en/actions/reference/runners/self-hosted-runners
- https://docs.github.com/en/actions/reference/security/secure-use
- https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/remove-runners

Current-phase acceptance: retain the official runner operating procedure and reuse owner-confirmed prior runner validation; do not repeat installation or purchase a new VPS merely to close this phase. A fresh JIT lifecycle and disposal test is deferred until fallback is needed. This deferral is not evidence that JIT auto-deregistration or disposal has passed. Do not enable fallback until its applicable safety and lifecycle gates pass. No provisioning or paid capacity is authorized by this document.
