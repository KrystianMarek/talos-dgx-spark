# Source Analysis: `kindlingai/talos-dgx-kernel` (`v1.14.8-dgx1022.13`)

- **Clone path:** `external/talos-dgx-kernel` (read-only, local-only)
- **Origin:** `https://github.com/kindlingai/talos-dgx-kernel.git`
- **Pinned ref:** `v1.14.8-dgx1022.13` (`e072648cd897866a6a186081144957763d410dcf`)
- **Date:** 2026-12-16

## Why Keep This Clone

Upstream reference for our active `6.18.67-talos-dgx1022.13-64k` build (`kernel/talos-dgx-kernel.lock.json`). Diffing `kernel/config-4k` against `kernel/config-64k` directly reveals the exact kernel-level memory and page-table knobs driving Spark performance.

## Key Observed Findings (`config-4k` vs `config-64k` Diff)

- **3-level page tables:** `CONFIG_PGTABLE_LEVELS=3` (down from `4` on 4K) with `CONFIG_ARM64_64K_PAGES=y`, `CONFIG_ARM64_CONT_PTE_SHIFT=5`, and `CONFIG_ARCH_FORCE_MAX_ORDER=13`.
- **UVM patches in `extension/patches/`:**
  - `0001-nvidia-uvm-flush-gpu-tlb-after-hub-ats-faults.patch` (HUB ATS TLB invalidation fix).
  - `0002-nvidia-uvm-pack-user-leaf-page-tables.patch` (256 B packed user leaf tables -> `+2.07 GiB/node` `MemTotal` / `+1.6–1.9 GiB` `MemAvailable`).
- **Notable tuning candidates still enabled in `config-64k`:**
  - `CONFIG_CMA_SIZE_MBYTES=1024` (up from `128` on 4K — reserves `1 GiB` CMA at boot).
  - `CONFIG_NUMA_BALANCING=y` + `CONFIG_NUMA_BALANCING_DEFAULT_ENABLED=y` (active despite GB10 being a single-NUMA-node UMA SoC).
  - `CONFIG_SQUASHFS_DECOMP_SINGLE=y` (single-threaded squashfs decompressor on Talos rootfs).
  - `CONFIG_ARM_SMMU_V3_SVA=y` + `CONFIG_ARM_SMMU_DISABLE_BYPASS_BY_DEFAULT=y`.

## Optimization Leads

1. Benchmark `cma=256M` / `cma=512M` and `numa_balancing=disable` in QEMU `spark-sim` first, then on physical Sparks, to test additional RAM reclaim and tail-latency reduction.
2. Evaluate `CONFIG_SQUASHFS_DECOMP_MULTI_PERCPU=y` for faster cold container/rootfs reads.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [Architecture: QEMU Spark Simulation](../architecture/qemu-spark-simulation.md)
