# Talos DGX Spark 64K Stack Architecture

## Purpose

Documents the complete, layered OS and Kubernetes runtime architecture that turns NVIDIA DGX Spark (GB10, `arm64`, `128 GiB` unified memory, dual ConnectX-7 200 GbE RoCE v2) into a reproducible, high-throughput immutable Talos Linux inference platform.

## Context

NVIDIA DGX Spark pairs a Grace-derived `arm64` CPU (10× Cortex-X925 + 10× Cortex-A725) with a Blackwell GB10 GPU over a unified memory architecture (UMA). On stock `4 KiB` Talos `v1.14.7`, three platform-specific bottlenecks cost both memory and throughput:

1. **CPPC CPU boost lock (`1.38 GHz` vs `3.90 GHz`):** Fixed in mainline Linux `6.18.67` (commit `7cca01c39cc8`, Talos `v1.14.8`).
2. **GPU & kernel page-table overhead (`~2.07 GiB/node`):** Resolved by `CONFIG_ARM64_64K_PAGES=y` + NVIDIA open `580.178.04` carrying the HUB ATS TLB flush and `uvm_pack_sysmem_leaf_tables=Y` patches + `transparent_hugepage=never`.
3. **Oversized Cilium BPF maps & missing GB10 host daemons:** Resolved declaratively with `CiliumNodeConfig` (`-450 MiB/node`) and three lightweight `system-node-critical` DaemonSets under `manifests/spark-runtime/`.

## Stack Layers

| Layer | Artifact in Repo | Function |
| --- | --- | --- |
| **Kernel & Initramfs** | `kernel/talos-dgx-kernel.lock.json`, `kernel/imager-open-64k.yaml` | `6.18.67-talos-dgx1022.13-64k`, NVIDIA open `580.178.04`, `realtek-firmware:20261124`, `util-linux-tools:2.42.2`, no `iscsi-tools` |
| **Boot Command Line** | `src/talos_dgx_spark/profiles.py` | Enforces `arm64.nobti`, `pci=pcie_bus_safe`, `initcall_blacklist=tegra234_cbb_init`, `transparent_hugepage=never`, and forbids `iommu.passthrough=1` |
| **Talos Machine Config** | `manifests/talos/spark-worker-base-patch.yaml` | Loads NVIDIA + `mlx5`/`rdma` modules, sets `vm.compaction_proactiveness=0`, unlimited `RLIMIT_MEMLOCK`, `64 MiB` `RLIMIT_STACK`, and dedicated `models` `UserVolumeConfig` |
| **CNI Memory Tuning** | `manifests/cilium/cilium-node-config-spark-bpf.yaml` | Caps Cilium CT/NAT maps on `node-role: inference` nodes (`~156 MiB` on 64K vs `~585 MiB` default) |
| **GB10 Clock Stability** | `manifests/spark-runtime/spark-gb10-clock-cap-daemonset.yaml` | Locks symmetric `300–2200 MHz` graphics ceiling (`~2190 MHz` under load) without uncapping on pod restart |
| **UMA OOM Protection** | `manifests/spark-runtime/spark-memguard-daemonset.yaml` | Monitors `MemAvailable` and terminates the highest-VRAM inference container via `cgroup.kill` before UMA exhaustion wedges the node |
| **RoCE v2 GID Hygiene** | `manifests/spark-runtime/spark-roce-gid-repair-daemonset.yaml` | Ensures ConnectX-7 `RoCE v2` IPv4 GID remains in slot `3` (`NCCL_IB_GID_INDEX=3`) across peer reboots |
| **Pre-Hardware QEMU Gate** | `src/talos_dgx_spark/qemu_harness.py`, `scripts/qemu-smoke.sh` | Boots `vmlinuz` + `initrd-0.img` in `qemu-system-aarch64` and asserts kernel version, 64K granule, HugeTLB, cmdline, `machined`/`containerd`, and zero fatal errors |

## Operational Notes

- **Paired TP=2 invariant:** Always roll both ranks of a tensor-parallel pair together so kernel page size and NVIDIA driver versions stay identical across ranks.
- **Non-destructive upgrades:** When booted via [Liferaft](https://github.com/KrystianMarek/liferaft) (`LIFERAFT-BOOT` Partition 2), swapping `vmlinuz`, `initrd-0.img`, and the signed `BootTarget` manifest leaves `STATE`, `EPHEMERAL`, and multi-terabyte model weight partitions untouched.

## References

- [ADR-0001: Open-64K Kernel & THP Never](../decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
- [Benchmarks: Talos 4K vs 64K vs DGX OS](../benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md)
- [Runbook: Build & QEMU Test](../runbooks/build-and-qemu-test.md)
- [Wiki Overview](../overview.md) · [Wiki Index](../index.md)
