# Plan: DGX Spark Talos Optimization Stack & QEMU Verification Pipeline

**Tickets:** `talos-dgx-spark-extract`, `talos-dgx-spark-qemu-pipeline`
**Status:** Complete
**Date:** 2026-12-16

## Objective

Package the NVIDIA DGX Spark (GB10, `arm64`) Talos Linux optimization stack (`64 KiB` kernel + NVIDIA open UVM page-table packing build config, parameterized Talos/Kubernetes runtime manifests, verified benchmarks, and operational documentation) into a standalone open-source repository with an automated `qemu-system-aarch64` boot verification pipeline.

## Scope

- Included:
  - Typed Python package `talos_dgx_spark` (`profiles`, `artifacts`, `qemu_harness`, `cli`) passing `mypy --strict`, `ruff`, `pytest`, and `factory-gate`.
  - Live `qemu-system-aarch64` smoke test runner (`scripts/qemu-smoke.sh`) supporting `spark-sim` (ARM SMMUv3, NVMe, 3× PCIe NICs) and `minimal` topologies, plus CI workflows (`.github/workflows/ci.yaml` and `.forgejo/workflows/ci.yaml`).
  - Parameterized `manifests/` (Cilium BPF rightsizing, GB10 clock cap, `spark-memguard`, RoCE GID repair, Talos worker patch) and `kernel/` build definitions.
- Excluded:
  - Private LAN IPs, hardware MAC addresses, cluster kubeconfigs, and Ed25519 / kernel module signing private keys.

## Tasks

- [x] Initialize standalone repository structure, LLM Wiki (`doc/`), `pre-commit`, and `bd` task tracking.
- [x] Implement `src/talos_dgx_spark/` and full `tests/` suite (including live `@pytest.mark.qemu`).
- [x] Package parameterized `manifests/`, `kernel/`, `scripts/qemu-smoke.sh`, and CI workflows.
- [x] Populate LLM Wiki (`doc/`) and verify zero orphan pages.
- [x] Prove live `qemu-system-aarch64` boot of `6.18.67-talos-dgx1022.13-64k` + `initrd-0.img` under `spark-sim`.
- [x] Pass `pre-commit run --all-files`, `ruff`, `mypy --strict`, `pytest`, and `factory-gate probe`.

## Success Criteria

- Live `./scripts/qemu-smoke.sh --topology spark-sim` returns `"status": "ok"` (`12/12` checks) on real `6.18.67-talos-dgx1022.13-64k` artifacts.
- Zero private network addresses, MAC addresses, or secrets anywhere in tracked files.

## Related

- [Wiki Overview](../overview.md) · [Wiki Index](../index.md) · [Status](../status.md)
- [Architecture: Talos Spark 64K Stack](../architecture/talos-spark-64k-stack.md)
- [Runbook: Build & QEMU Test](../runbooks/build-and-qemu-test.md)
