# Runbooks

Operational runbooks for this project. Each runbook captures the **exact commands that work** in production, including gotchas and troubleshooting steps discovered during setup.

These are living documents — update them when configuration changes.

## Naming Convention

`<procedure-name>.md` — descriptive kebab-case (e.g., `deploy-production.md`, `rotate-secrets.md`, `db-restore.md`).

## Index

| Runbook | Description |
|---------|-------------|
| [build-and-qemu-test.md](build-and-qemu-test.md) | Reproducible `open-64k` build, bundle verification, and live QEMU `aarch64` smoke testing |
| [upstream-tracking.md](upstream-tracking.md) | Mandatory upstream update checks across kernel, NVIDIA drivers, CUDA, Spark firmware, and Cilium |
| [wiki-lint.md](wiki-lint.md) | Health-check the `doc/` LLM Wiki: freshness, contradictions, orphans, coverage, ticket↔wiki consistency |

## Runbook Template

````markdown
# <Procedure Name>

## Purpose
What problem this runbook solves.

## When to Use
Trigger conditions or schedule.

## Prerequisites
- Credentials, tools, access

## Procedure

### Step 1 — <Action>

```shell
# exact command
```

Expected output:

```
...
```

### Step 2 — <Action>
...

## Verification
How to confirm the procedure succeeded.

## Rollback
How to undo if something goes wrong.

## Gotchas
Known failure modes and fixes.
````

## Related

- Wiki hub: [Overview](../overview.md) · [Index](../index.md)
- [Implementation Plans](../plans/README.md)
- [System Architecture](../architecture/README.md)
