# Source Analysis: Stable Linux Kernel (`linux-6.18.y` / `v6.18.68`)

- **Clone path:** `external/linux` (read-only, local-only)
- **Origin:** `https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git`
- **Pinned ref:** `linux-6.18.y` / `v6.18.68` (`a3c82e3f4eda6662daba4bc5b67b4078cc76aa60`)
- **Date:** 2026-12-16

## Why Keep This Clone

Provides the exact Linux `6.18` kernel source behind Talos `v1.14.8` (`6.18.67`) and `v6.18.68` so kernel MM, CPPC, SMMUv3, ConnectX-7 (`mlx5`), and eBPF optimizations can be inspected at source level and tested in QEMU `aarch64`.

## Key Verified Subsystems

- `drivers/cpufreq/cppc_cpufreq.c` (lines `585–674`) — Verified `cppc_set_enable(cpu, true)` inside `cppc_cpufreq_cpu_init()` (mainline fix `7cca01c39cc8` that restored Spark X925 AMU boost from `1.38 GHz` to `3.90 GHz`).
- `drivers/iommu/arm/arm-smmu-v3/` — ARM SMMUv3 + SVA translation path exercised live by our QEMU `spark-sim` topology (`-M virt,iommu=smmuv3`).
- `arch/arm64/mm/` & `mm/{huge_memory.c,compaction.c}` — `64 KiB` 3-level page-table layout, `512 MiB` PMD hugepages (`transparent_hugepage=never`), and `vm.compaction_proactiveness=0`.
- `drivers/net/ethernet/mellanox/mlx5/` — ConnectX-7 200 GbE + RoCE v2 driver and GID table population.

## Optimization Leads

1. Investigate `mm/cma.c` and `CONFIG_CMA_SIZE_MBYTES` behavior on 64K ARM64 (`1024 MiB` boot reservation).
2. Inspect `kernel/sched/` preemption (`PREEMPT_NONE` vs `PREEMPT_VOLUNTARY`, `HZ=250` vs `NO_HZ_FULL`) for TP=2 NCCL collective jitter.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [Architecture: QEMU Spark Simulation](../architecture/qemu-spark-simulation.md)
