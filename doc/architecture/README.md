# System Architecture

Architecture documents for this project — components, data flow, trust model, deployment topology.

## Naming Convention

`<component>.md` — one file per major component or subsystem.

## Index

| Document | Description |
|----------|-------------|
| [talos-spark-64k-stack.md](talos-spark-64k-stack.md) | End-to-end 64K Talos + GB10 UMA + ConnectX-7 RoCE + runtime DaemonSet stack |
| [qemu-spark-simulation.md](qemu-spark-simulation.md) | High-fidelity QEMU `spark-sim` hardware emulation matrix and optimization research roadmap |

## Document Template

```markdown
# <Component Name>

## Purpose
What this component does and who uses it.

## Context
Where it sits in the overall system.

## Interfaces
- Inputs, outputs, APIs, events

## Internals
- Key modules, data structures, algorithms

## Dependencies
- Other components, external services

## Operational Notes
- Scaling, failure modes, SLOs

## References
- Related ADRs, plans, runbooks
```

## Related

- Wiki hub: [Overview](../overview.md) · [Index](../index.md)
- [Architecture Decisions](../decisions/README.md)
- [Implementation Plans](../plans/README.md)
- [Development Guides](../development/README.md)
