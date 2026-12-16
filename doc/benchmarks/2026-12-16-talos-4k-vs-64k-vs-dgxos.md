# Benchmark: Talos 4K vs Open-64K vs Headless DGX OS 7.6.0 on 2× DGX Spark

**Date:** 2026-12-16
**Hardware:** 2× NVIDIA DGX Spark (GB10, `arm64`, `128 GiB` unified memory, dual ConnectX-7 200 GbE RoCE v2 back-to-back, `2190 / 2184 MHz` symmetric SM clock cap)
**Workload:** TensorFold TP=2 inference (deterministic `3× 256 tokens`, `temperature=0.0`, identical `135/212` `63.7%` DFlash2 speculative acceptance across all runs)

## Apples-to-Apples Results

| Metric | Talos `v1.14.7` (`6.18.65`, 4K) | Talos `v1.14.8` (`6.18.67`, 4K) | Talos `v1.14.8-dgx1022.13` (`open-64k`) | Headless Ubuntu DGX OS 7.6.0 (reference) |
| --- | --- | --- | --- | --- |
| Base page size | `4 KiB` | `4 KiB` | **`64 KiB` (`PAGESIZE=65536`)** | `4 KiB` |
| NVIDIA driver | `580.196.07` (nonfree) | `580.196.07` (nonfree) | **`580.178.04` (open + UVM pack)** | `580` (open) |
| THP | `madvise` | `madvise` | **`never`** | `madvise` |
| X925 Core 15 AMU freq | `1.38 GHz` | `3.89 GHz` (`2.83×`) | **`3.90 GHz` (`2.83×`)** | `~3.90 GHz` |
| 20M Python loop (1T) | `2.743 s` | `0.979 s` | **`0.963 s` (`2.85×`)** | `~0.96 s` |
| `MemTotal` per node | `123.17 GiB` | `123.17 GiB` | **`125.24 GiB` (`+2.07 GiB`)** | `~123.2 GiB` |
| Serving `MemAvailable` (Rank 0 / 1) | `10.18 / 11.81 GiB` | `9.95 / 10.66 GiB` | **`11.54 / 12.60 GiB`** | `11.17 / 12.47 GiB` |
| `VmallocUsed` (Rank 0 / 1) | `986 / 984 MiB` | `988 / 985 MiB` | **`782 / 778 MiB`** | — |
| Decode throughput | `43.8 tok/s` | `45.5 tok/s` (`+3.9%`) | **`50.9 tok/s` (`+16.2%`)** | — |
| Wall time (256 tokens) | `6.07 s` | `5.84 s` | **`5.22–5.26 s` (`-13.7%`)** | — |
| NVRM Xids / failing Talos services | `0` / `0` | `0` / `0` | **`0` / `0`** | — |

## Key Takeaways

1. **Stage 1 (CPPC boost fix alone)** recovered `2.83×` single-core CPU clock (`1.38 -> 3.89 GHz`) and lifted decode throughput by `+3.9%` (`43.8 -> 45.5 tok/s`).
2. **Stage 2 (`open-64k` + UVM leaf-table packing + `THP=never`)** added `+2.07 GiB/node` of `MemTotal`, lifted serving `MemAvailable` above headless Ubuntu DGX OS 7.6.0 (`11.54 / 12.60 GiB` vs `11.17 / 12.47 GiB`), reduced `VmallocUsed` by `~206 MiB/node`, and delivered a further `+11.9%` decode jump (`45.5 -> 50.9 tok/s`, **`+16.2%` total**).

## References

- [Architecture: Talos Spark 64K Stack](../architecture/talos-spark-64k-stack.md)
- [ADR-0001: Open-64K Kernel & THP Never](../decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
- [Wiki Overview](../overview.md) · [Wiki Index](../index.md)
