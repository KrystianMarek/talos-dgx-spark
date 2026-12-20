# talos-dgx-spark

Optimized, immutable **Talos Linux** stack for **NVIDIA DGX Spark (GB10, `arm64`)** inference nodes: reproducible `64 KiB` kernel + NVIDIA open UVM page-table packing builds, sanitized Talos/Kubernetes runtime manifests, and an automated **`qemu-system-aarch64`** verification pipeline.

## Why This Exists

Stock `4 KiB` Talos `v1.14.7` on NVIDIA DGX Spark loses both CPU boost frequency (CPPC Enable bug locking Cortex-X925 cores at `1.38 GHz`) and `~1.8–2.1 GiB/node` of unified memory to GPU page-table overhead and oversized Cilium BPF maps. Combining Linux `6.18.67` (CPPC fix), `CONFIG_ARM64_64K_PAGES=y`, NVIDIA open `580.178.04` UVM leaf-table packing, `transparent_hugepage=never`, and GB10-specific runtime tuning makes immutable Talos **beat headless Ubuntu DGX OS 7.6.0 on usable RAM** while lifting deterministic TP=2 LLM decode throughput by **`+16.2%`** (`43.8 -> 50.9 tok/s`).

## Verified Results (2× DGX Spark GB10, TP=2, 3× 256 Tokens, `temp=0.0`)

| Metric | Talos `v1.14.7` (`6.18.65`, 4K) | Talos `v1.14.8` (`6.18.67`, 4K) | Talos `v1.14.8-dgx1022.13` (`open-64k`) |
| --- | --- | --- | --- |
| Page size | `4 KiB` | `4 KiB` | **`64 KiB` (`PAGESIZE=65536`)** |
| NVIDIA driver | `580.196.07` (nonfree) | `580.196.07` (nonfree) | **`580.178.04` (open + UVM pack)** |
| X925 Core 15 AMU freq | `1.38 GHz` | `3.89 GHz` | **`3.90 GHz`** |
| `MemTotal` per node | `123.17 GiB` | `123.17 GiB` | **`125.24 GiB` (`+2.07 GiB`)** |
| Serving `MemAvailable` (Rank 0 / 1) | `10.18 / 11.81 GiB` | `9.95 / 10.66 GiB` | **`11.54 / 12.60 GiB`** |
| TensorFold decode speed | `43.8 tok/s` | `45.5 tok/s` (`+3.9%`) | **`50.9 tok/s` (`+16.2%`)** |

Full methodology and hardware notes: [`doc/benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md`](doc/benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md).

## Repository Layout

- `src/talos_dgx_spark/` — Typed Python CLI & library (`profiles`, `artifacts`, `qemu_harness`, `upstream`, `cli`).
- `kernel/` — Pinned `kindlingai/talos-dgx-kernel` lockfile, mandatory upstream watchlist (`upstream-watchlist.json`), Sidero `imager` profile (`realtek-firmware` included, `iscsi-tools` excluded), and reproducible build script.
- `manifests/` — Parameterized Talos worker patch, `CiliumNodeConfig` BPF map rightsizing, `spark-gb10-clock-cap`, `spark-memguard`, and `spark-roce-gid-repair` DaemonSets.
- `scripts/qemu-smoke.sh` — One-command bundle + live `qemu-system-aarch64` boot verifier.
- `.github/workflows/ci.yaml` & `.forgejo/workflows/ci.yaml` — GitHub Actions and Forgejo Actions CI (lint, `mypy --strict`, `pytest`, and on-demand live QEMU boot test).
- `doc/` — Interlinked project LLM Wiki ([start at `doc/overview.md`](doc/overview.md)).

## Quickstart

```bash
# 1) Install dev dependencies and local git hooks (pre-commit + bd)
uv sync --group dev
./bootstrap.sh

# 2) Run fast verification suite + factory-gate R1 + falsifiability probe
uv run pytest -m "not qemu"
factory-gate verify --project-root . --tier R1 --intent talos-dgx-spark-verify
factory-gate probe --project-root .

# 3) Inspect canonical open-64k profile or validate a kernel cmdline
uv run talos-dgx-spark profile --name open-64k
uv run talos-dgx-spark verify-cmdline --profile open-64k \
  --cmdline "arm64.nobti pci=pcie_bus_safe initcall_blacklist=tegra234_cbb_init transparent_hugepage=never"

# 4) Check upstream kernel, NVIDIA drivers, CUDA, Spark firmware, and Cilium updates
uv run talos-dgx-spark check-upstream --offline
uv run talos-dgx-spark check-upstream

# 5) Run live QEMU aarch64 boot verification on built vmlinuz + initrd-0.img
./scripts/qemu-smoke.sh --profile open-64k --kernel /path/to/vmlinuz --initrd /path/to/initrd-0.img
```

## Documentation & Governance

- [Project Wiki Overview](doc/overview.md) · [Wiki Index](doc/index.md)
- [Architecture: Talos Spark 64K Stack](doc/architecture/talos-spark-64k-stack.md)
- [Runbook: Build & QEMU Verification](doc/runbooks/build-and-qemu-test.md)
- [Agent & Engineering Conventions](AGENTS.md) · [`AGENTS.engineering.md`](AGENTS.engineering.md)
