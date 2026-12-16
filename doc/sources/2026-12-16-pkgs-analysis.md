# Source Analysis: `siderolabs/pkgs` (`release-1.14`)

- **Clone path:** `external/pkgs` (read-only, local-only)
- **Origin:** `https://github.com/siderolabs/pkgs.git`
- **Pinned ref:** `release-1.14` (`192ef2589327f90619c521e8e6683786c444a1eb`)
- **Date:** 2026-12-16

## Why Keep This Clone

`siderolabs/pkgs` defines the canonical Sidero `arm64` Linux kernel configuration (`kernel/build/config-arm64`), kernel patch stack, OpenSSL version (explaining the `libcrypto.so.4` mismatch against `iscsi-tools:v0.2.0`), and userspace toolchain (`containerd`, `runc`, `musl`).

## Key Observed Settings in `kernel/build/config-arm64`

- `CONFIG_ARM64_4K_PAGES=y`, `CONFIG_TRANSPARENT_HUGEPAGE_MADVISE=y`, `CONFIG_CMA=y` (`CONFIG_CMA_AREAS=7`).
- `CONFIG_PREEMPT_NONE=y`, `CONFIG_HZ_250=y` (throughput-oriented server scheduling).
- `CONFIG_BPF_JIT_ALWAYS_ON=y`, `CONFIG_BPF_LSM=y`.
- `CONFIG_MLX5_CORE=m`, `CONFIG_MLX5_HW_STEERING=y`, `CONFIG_MLX5_SW_STEERING=y`, `CONFIG_INFINIBAND_ON_DEMAND_PAGING=y`.
- `CONFIG_ACPI_CPPC_CPUFREQ=y`, `CONFIG_ACPI_CPPC_CPUFREQ_FIE=y`.

## Optimization Leads

1. Compare `pkgs/kernel/build/config-arm64` against `talos-dgx-kernel/kernel/config-64k` on every Talos point release to avoid drift in security or `mlx5`/RDMA options.
2. Audit `pkgs` OpenSSL/glibc/musl versions whenever evaluating new Talos system extensions.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [2026-12-16-talos-dgx-kernel-analysis.md](2026-12-16-talos-dgx-kernel-analysis.md)
