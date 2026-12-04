# Security boundary

This repository is intended to contain only a generic deployment entry point.
Private source code, private release assets, internal audit reports, infrastructure inventory and credentials must not be published here.

Before any submission, scan the proposed changes using Gitleaks with redaction enabled. Before merge and release, require independent security checks and inspect the actual release artifacts. A clean secret scan is not proof that all confidential information has been removed.

The deployment entry point must fail closed on authentication, signature or integrity verification errors. Do not retain permanent download credentials on target devices. Never execute a private payload before verifying its authenticity and integrity.

This document defines requirements only; it does not assert that the deployment service is operational.
