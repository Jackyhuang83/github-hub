# Public bootstrap architecture and acceptance contract

Status: design only. No download endpoint is operational by virtue of this document.

## Scope

This public repository contains generic bootstrap code and public documentation only. Private implementation, release payloads, project inventory, operational configuration, and internal audit records remain private.

## Deployment contract

Use authenticated HTTPS delivery of approved, versioned private release assets. The candidate architecture uses GitHub App installation access tokens scoped to selected repositories with contents read permission, GitHub CLI or the release asset API for synchronization, a read-only Caddy origin, and Cloudflare Tunnel and Access for identity-based delivery. The origin must not be reachable through an unauthenticated alternative path. The public bootstrap must never receive GitHub App private keys or GitHub access tokens.

Reuse official authentication clients. Test headless login and token cache cleanup before selecting the final client. Default to short-lived interactive authorization, no unattended renewal, and no persistent download credentials. Verify session expiration and rejection of unauthorized requests; do not assume a browser session and an application token have identical lifetimes.

Use immutable version identifiers and a signed manifest covering the intended project, version and payload digest. Verify against a trusted signing key before execution. A checksum fetched from the same untrusted origin is not sufficient authentication. Select a mature signing tool before implementing the adapter. Fail closed on missing, invalid or mismatched metadata, authentication failures, unexpected redirects and interrupted downloads. Preserve the last known good version; test rollback separately. Never silently fall back to an anonymous download.

## CI contract

Perform available static checks, tests and secret scanning in an isolated development environment before submitting one coherent change. Keep independent required checks and release regression tests. Use native concurrency controls for superseded PR verification, conservative impact filters, pinned dependencies and caches with appropriate trust boundaries. Never cancel or skip a required release or security gate solely to reduce cost.

Prefer standard hosted runners. Temporary self-hosted runners, if approved, must be isolated from production and sensitive credentials, scoped to trusted private workflows, and provisioned in clean execution environments. A single-use runner registration is not a substitute for wiping the execution environment. No automatic paid capacity or automatic infrastructure purchases.

## Acceptance

- CI: required checks remain enforceable for documentation-only and code changes; relevant failures block merge; release regression coverage is retained.
- Delivery: unauthorized, expired, wrong-project, tampered and interrupted requests fail closed; a valid authorized install succeeds; no permanent download credential remains.
- Recovery: a verified stable version can be restored without exposing secrets or damaging unrelated services.
- Migration: validate each project's actual deployment and update paths before changing visibility. Keep private operational evidence outside this repository.

Record source inspection, local execution, hosted CI and real-device acceptance separately. A merged design document is not evidence of a working service.
