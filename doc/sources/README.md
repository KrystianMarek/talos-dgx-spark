# Sources — Immutable Raw Layer

The **source-of-truth** layer of the wiki. Requirements, transcripts, external
references, research notes, spec dumps, and anything the wiki synthesizes *from*.

> **Immutable.** Agents **read** from these files but **never rewrite** them. If a
> source is updated upstream, add a new dated file rather than editing the old
> one. The synthesized understanding lives in the wiki pages, not here.

## Workflow (ingest)

1. Drop the raw material here (or link it, for large/binary sources).
2. Integrate it into the wiki: update [overview](../overview.md) if the big
   picture shifted, update the relevant topical page(s), and register new pages
   in [index.md](../index.md).
3. Append an `ingest` entry to [log.md](../log.md).

See [AGENTS.md → Project as an LLM Wiki](../../AGENTS.md#project-as-an-llm-wiki).

## Naming Convention

- `YYYY-MM-DD-<source>-<topic>.md` for dated captures (articles, transcripts,
  meeting notes) — e.g., `2026-07-10-user-interview-onboarding.md`.
- `<ref>.md` for stable references — e.g., `external-api-contract.md`.

## Index

| Document | Source | Date | Ingested? |
|----------|--------|------|-----------|
| [2026-12-16-talos-analysis.md](2026-12-16-talos-analysis.md) | `siderolabs/talos` (`v1.14.8`) | 2026-12-16 | Yes |
| [2026-12-16-pkgs-analysis.md](2026-12-16-pkgs-analysis.md) | `siderolabs/pkgs` (`release-1.14`) | 2026-12-16 | Yes |
| [2026-12-16-extensions-analysis.md](2026-12-16-extensions-analysis.md) | `siderolabs/extensions` (`v1.14.8`) | 2026-12-16 | Yes |
| [2026-12-16-talos-dgx-kernel-analysis.md](2026-12-16-talos-dgx-kernel-analysis.md) | `kindlingai/talos-dgx-kernel` (`v1.14.8-dgx1022.13`) | 2026-12-16 | Yes |
| [2026-12-16-open-gpu-kernel-modules-analysis.md](2026-12-16-open-gpu-kernel-modules-analysis.md) | `NVIDIA/open-gpu-kernel-modules` (`580.196.11`) | 2026-12-16 | Yes |
| [2026-12-16-linux-analysis.md](2026-12-16-linux-analysis.md) | Stable Linux `linux-6.18.y` (`v6.18.68`) | 2026-12-16 | Yes |
| [2026-12-16-cilium-analysis.md](2026-12-16-cilium-analysis.md) | `cilium/cilium` (`v1.20.5`) | 2026-12-16 | Yes |
| [2026-12-20-upstream-audit.md](2026-12-20-upstream-audit.md) | Live 16-source upstream audit (kernel, NVIDIA drivers, CUDA, Spark firmware, Cilium) | 2026-12-20 | Yes |

## Related

- [Guidance](../guidance/README.md) — external expert consultations (also raw source)
- [Inbox](../inbox/README.md) — untriaged incoming requests
- [Wiki Index](../index.md)
- [Overview](../overview.md)
- [Reference Clones (`external/readme.md`)](../../external/readme.md) — local-only third-party repos paired with analysis pages here
