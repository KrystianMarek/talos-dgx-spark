# Wiki Index

Master catalog of every page in this development-focused LLM Wiki. Read this
first when answering a query, then drill into the relevant pages. Update it on
every ingest (see [AGENTS.md → Project as an LLM Wiki](../AGENTS.md#project-as-an-llm-wiki)).

Status: ✅ live · 🚧 stub / planned

## Core wiki pages

| Page | Summary | Status |
| --- | --- | --- |
| [overview.md](overview.md) | High-level idea: what `talos-dgx-spark` is, who uses it, headline tech | ✅ |
| [goals.md](goals.md) | Long-horizon (north star) and short-horizon (current cycle) goals | ✅ |
| [status.md](status.md) | Current progress snapshot, cross-linked to `bd` | ✅ |
| [log.md](log.md) | Append-only chronological log of ingests / decisions / progress / lint | ✅ |
| [index.md](index.md) | This catalog | ✅ |

## Raw sources (immutable)

| Area | Summary |
| --- | --- |
| [sources/](sources/README.md) | Requirements, transcripts, external references, research notes |
| [guidance/](guidance/README.md) | External expert consultations (requests + responses) |
| [inbox/](inbox/README.md) | Untriaged incoming feature requests |
| [external/readme.md](../external/readme.md) | Manifest of 7 local-only third-party reference clones (paired with `doc/sources/`) |
| [sources/2026-12-16-talos-analysis.md](sources/2026-12-16-talos-analysis.md) | Source analysis of `siderolabs/talos` `v1.14.8` |
| [sources/2026-12-16-pkgs-analysis.md](sources/2026-12-16-pkgs-analysis.md) | Source analysis of `siderolabs/pkgs` `release-1.14` |
| [sources/2026-12-16-extensions-analysis.md](sources/2026-12-16-extensions-analysis.md) | Source analysis of `siderolabs/extensions` `v1.14.8` |
| [sources/2026-12-16-talos-dgx-kernel-analysis.md](sources/2026-12-16-talos-dgx-kernel-analysis.md) | Source analysis of `kindlingai/talos-dgx-kernel` `v1.14.8-dgx1022.13` (`config-64k` diff) |
| [sources/2026-12-16-open-gpu-kernel-modules-analysis.md](sources/2026-12-16-open-gpu-kernel-modules-analysis.md) | Source analysis of `NVIDIA/open-gpu-kernel-modules` `580.196.11` |
| [sources/2026-12-16-linux-analysis.md](sources/2026-12-16-linux-analysis.md) | Source analysis of Linux `linux-6.18.y` (`v6.18.68`) |
| [sources/2026-12-16-cilium-analysis.md](sources/2026-12-16-cilium-analysis.md) | Source analysis of `cilium/cilium` `v1.20.5` BPF map sizing |
| [sources/2026-12-20-upstream-audit.md](sources/2026-12-20-upstream-audit.md) | Live 16-source upstream audit across kernel, NVIDIA drivers, CUDA, Spark firmware, and Cilium |

## Knowledge & decisions

| Page | Summary | Status |
| --- | --- | --- |
| [architecture/](architecture/README.md) | System design and component pages | ✅ |
| [architecture/talos-spark-64k-stack.md](architecture/talos-spark-64k-stack.md) | End-to-end 64K Talos + GB10 UMA + ConnectX-7 RoCE + runtime DaemonSet stack | ✅ |
| [architecture/qemu-spark-simulation.md](architecture/qemu-spark-simulation.md) | QEMU `spark-sim` hardware emulation matrix (SMMUv3, NVMe, 3× NICs) & optimization roadmap | ✅ |
| [decisions/](decisions/README.md) | Architecture Decision Records (ADRs) | ✅ |
| [decisions/ADR-0001-open-64k-kernel-and-thp-never.md](decisions/ADR-0001-open-64k-kernel-and-thp-never.md) | Why `open-64k` + `transparent_hugepage=never` + `realtek-firmware` without `iscsi-tools` | ✅ |
| [considerations/](considerations/README.md) | Open trade-offs, risks, unresolved questions | ✅ |
| [vision/](vision/README.md) | Exploratory product ideas and future concepts | ✅ |

## Execution & operations

| Page | Summary | Status |
| --- | --- | --- |
| [plans/](plans/README.md) | Implementation plans and task tracking | ✅ |
| [plans/2026-12-20-upstream-tracking-requirement.md](plans/2026-12-20-upstream-tracking-requirement.md) | Plan for codifying and automating mandatory upstream tracking across all Spark stack layers | ✅ |
| [plans/2026-12-18-fix-sparkos-fabric-boottimeout.md](plans/2026-12-18-fix-sparkos-fabric-boottimeout.md) | Plan for fixing `sparkos-fabric` 70m `BootTimeout` reboot loop and hardening verification gates | ✅ |
| [plans/2026-12-16-initial-extraction-and-qemu-pipeline.md](plans/2026-12-16-initial-extraction-and-qemu-pipeline.md) | Plan for extracting Spark Talos optimizations and setting up QEMU CI | ✅ |
| [runbooks/](runbooks/README.md) | Operational procedures (incl. [wiki-lint](runbooks/wiki-lint.md)) | ✅ |
| [runbooks/build-and-qemu-test.md](runbooks/build-and-qemu-test.md) | Reproducible 64K kernel build, bundle verification, and live QEMU `aarch64` smoke testing | ✅ |
| [runbooks/upstream-tracking.md](runbooks/upstream-tracking.md) | Mandatory upstream update tracking across kernel, NVIDIA drivers, CUDA, Spark firmware, and Cilium | ✅ |
| [development/](development/README.md) | Developer guides, setup, post-mortems | ✅ |
| [benchmarks/](benchmarks/README.md) | E2E verification scenarios and benchmark runs | ✅ |
| [benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md](benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md) | Verified 2× DGX Spark GB10 TP=2 comparison: Talos 4K vs 64K vs headless DGX OS 7.6.0 | ✅ |

## Related

- [AGENTS.md](../AGENTS.md) — the wiki schema (conventions + ingest/query/lint workflows)
- Discrete work items live in `bd`; run `bd ready` / `bd status`.
