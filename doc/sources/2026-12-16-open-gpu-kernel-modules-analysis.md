# Source Analysis: `NVIDIA/open-gpu-kernel-modules` (`580.196.11`)

- **Clone path:** `external/open-gpu-kernel-modules` (read-only, local-only)
- **Origin:** `https://github.com/NVIDIA/open-gpu-kernel-modules.git`
- **Pinned ref:** `580.196.11` (`853787f5371efe9ddcaf02b139e68b5032045d7d`)
- **Date:** 2026-12-16

## Why Keep This Clone

Our active `open-64k` kernel ships NVIDIA open `580.178.04` with two out-of-tree `nvidia-uvm` patches. Keeping the latest `580.196.11` upstream source locally lets us check whether NVIDIA upstreamed HUB ATS TLB flushing or 64K leaf page-table packing, and prepare clean forward-ports to `580.196+` or `590+`.

## Key Observed Paths (`kernel-open/nvidia-uvm/`)

- `uvm_blackwell_mmu.c`, `uvm_mmu.c`, `uvm_pmm_sysmem.c` — Blackwell GB10 GPU page-table allocation and system-memory backing on UMA.
- `uvm_ats.c`, `uvm_ats_faults.c`, `uvm_ats_sva.c`, `uvm_hmm.c` — ATS/SVA fault batching and TLB invalidation paths relevant to `0001-nvidia-uvm-flush-gpu-tlb-after-hub-ats-faults.patch`.
- `uvm_va_range.c` — PDE1 pre-population on ATS systems.

## Optimization Leads

1. Diff `580.178.04` vs `580.196.11` across `nvidia-uvm/` to test whether both `talos-dgx-kernel` patches apply cleanly to `580.196.11` and whether upstream fixed any Blackwell UMA regressions.
2. Audit `uvm_pmm_sysmem.c` sysmem chunk allocation order on `64 KiB` kernels for fragmentation under long-running KV-cache workloads.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [2026-12-16-talos-dgx-kernel-analysis.md](2026-12-16-talos-dgx-kernel-analysis.md)
