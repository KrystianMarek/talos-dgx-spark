# Runbook: Build & QEMU `aarch64` Verification

## Purpose

Build or validate a DGX Spark Talos `v1.14.8` (`open-64k` or `official-4k`) `vmlinuz` + `initrd-0.img` bundle and prove it boots cleanly inside `qemu-system-aarch64` before staging onto physical hardware.

## When to Use

- After rebuilding `open-64k` kernel or NVIDIA open modules.
- After changing Talos system extensions (`realtek-firmware`, `util-linux-tools`, etc.) or kernel command-line parameters.
- Before publishing a new release bundle or staging onto [Liferaft](https://github.com/KrystianMarek/liferaft) (`LIFERAFT-BOOT`).

## Prerequisites

- `uv` (Python 3.12+), `zstd`, and `qemu-system-aarch64` installed locally.
- For building from source: native `aarch64` Docker engine (`>= 32 GiB` RAM) and a local PEM module signing key stored **outside** the git repository.

## Procedure

### Step 1 — Run Fast Unit, Contract, and Policy Gates

```bash
uv sync --group dev
uv run pytest -m "not qemu"
factory-gate verify --project-root . --tier R1 --intent talos-dgx-spark-qemu-pipeline
factory-gate probe --project-root .
```

### Step 2 — (Optional) Build `open-64k` From Source

```bash
MODULE_SIGNING_KEY=/path/to/private/spark-64k-module-signing.pem \
  ./kernel/build-open-64k.sh
```

Assemble `vmlinuz` and `initrd-0.img` using `kernel/imager-open-64k.yaml`.

### Step 3 — Verify Bundle & Boot in Live `qemu-system-aarch64`

```bash
./scripts/qemu-smoke.sh \
  --profile open-64k \
  --kernel /path/to/vmlinuz \
  --initrd /path/to/initrd-0.img \
  --save-log /tmp/spark-qemu-serial.log
```

Or run via `pytest`:

```bash
SPARK_PROFILE=open-64k \
SPARK_KERNEL=/path/to/vmlinuz \
SPARK_INITRD=/path/to/initrd-0.img \
  uv run pytest -m qemu -v
```

Expected JSON output (default `--topology spark-sim`) ends with `"status": "ok"`, `"checks_passed": 12`, `"checks_total": 12`, `"page_size_verified": true`, `"hugetlb_verified": true`, `"smmuv3_verified": true`, `"nvme_verified": true`, `"nic_count_observed": 3`, and `"reached_maintenance": true`. See [QEMU Spark Simulation Architecture](../architecture/qemu-spark-simulation.md) for `--topology minimal` and `--talos-api-port` options.

## Verification

Confirm the serial log contains:

1. `Linux version 6.18.67-talos-dgx1022.13-64k`
2. `Total pages: 32768` (at `2048 MiB` guest RAM -> `64 KiB` page granule)
3. `HugeTLB: registered 512 MiB page size`
4. `[talos] [initramfs] booting Talos v1.14.8`
5. `service[machined](Running): Health check successful` and `service[containerd](Running): Health check successful`
6. `entering maintenance service` with zero `Kernel panic`, `BUG:`, `Oops:`, or `libcrypto.so.4` lines.

## Rollback

Keep the last verified `official-4k` bundle alongside `open-64k`. If a new build fails `verify-bundle` or `qemu-smoke.sh`, do not stage it; revert to the pinned lockfile commit in `kernel/talos-dgx-kernel.lock.json`.

## Gotchas

- **Apple Silicon macOS HVF cannot boot 64K guests:** Apple Silicon CPUs omit ARMv8 `TGran64` (`64 KiB` translation granule). `talos-dgx-spark` automatically selects `-accel tcg -cpu max` for `open-64k` on macOS (`~15 s` boot time) while using `-accel hvf -cpu host` for `official-4k`.
- **Never commit module signing keys:** Pass `MODULE_SIGNING_KEY` from a gitignored or external path only.

## Related

- [Architecture: Talos Spark 64K Stack](../architecture/talos-spark-64k-stack.md)
- [ADR-0001: Open-64K Kernel & THP Never](../decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
- [Benchmarks: Talos 4K vs 64K vs DGX OS](../benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md)
- [Wiki Index](../index.md)
