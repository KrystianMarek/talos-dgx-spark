# Overview

The synthesis front page of the `talos-dgx-spark` wiki — kept current as kernel releases, extensions, and QEMU test coverage evolve.

## What this is

`talos-dgx-spark` packages everything required to build, verify, and operate **optimized Talos Linux (`64 KiB` page granule, Linux `6.18.67` CPPC boost fix, NVIDIA open `580.178.04` HUB ATS + UVM leaf-table packing, Realtek RTL8127 firmware, and GB10 runtime DaemonSets)** on **NVIDIA DGX Spark (GB10, `arm64`)** Kubernetes inference nodes.

**Primary language / runtime:** Python 3.12+ (CLI, cpio/manifest verifier, QEMU `aarch64` harness), Bash, Kubernetes/Talos YAML
**Package manager:** `uv` (Python), `mise` (toolchain pinning), `pre-commit` (quality gates)

## The core idea

1. **Reproducible `open-64k` kernel + extension builds** pinned in [`kernel/talos-dgx-kernel.lock.json`](../kernel/talos-dgx-kernel.lock.json) with Realtek 10GbE firmware included and incompatible `iscsi-tools` excluded ([ADR-0001](decisions/ADR-0001-open-64k-kernel-and-thp-never.md)).
2. **Pre-hardware QEMU `aarch64` verification** proving kernel version, `64 KiB` page granule (`Total pages` + `512 MiB` HugeTLB), GB10 command line invariants, `machined` + `containerd` startup, and zero shared-library crashes before touching physical Sparks ([Build & QEMU Runbook](runbooks/build-and-qemu-test.md)).
3. **Reusable GB10 runtime tuning** (`CiliumNodeConfig` BPF map rightsizing, `spark-gb10-clock-cap`, `spark-memguard`, and `spark-roce-gid-repair`) documented in [Talos Spark 64K Stack Architecture](architecture/talos-spark-64k-stack.md).

## Ownership Boundary

Upgrade work in `talos-dgx-spark` focuses on **Talos Linux / kernel**, the **NVIDIA stack** (open GPU kernel modules, CUDA, container toolkit, NCCL, device plugin, GDRCopy), and **Spark-specific firmware and extensions** (GB10 UEFI/EC/SoC/TPM/USB PD, RTL8127 firmware). **Cilium** is the cluster-wide CNI and its upgrades are owned by the separate agent/operator managing the Kubernetes cluster; this repository supplies only Spark-specific `CiliumNodeConfig` BPF map tuning and tracks Cilium strictly for 64K compatibility.

This repository's `doc/` tree is maintained as a development-focused LLM Wiki. See [AGENTS.md](../AGENTS.md#project-as-an-llm-wiki).

## Related

- [goals.md](goals.md) · [status.md](status.md) · [index.md](index.md) · [log.md](log.md)
- [architecture/talos-spark-64k-stack.md](architecture/talos-spark-64k-stack.md)
- [benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md](benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md)
- [decisions/ADR-0001-open-64k-kernel-and-thp-never.md](decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
- [runbooks/build-and-qemu-test.md](runbooks/build-and-qemu-test.md)
- [../README.md](../README.md) · [../AGENTS.md](../AGENTS.md)
