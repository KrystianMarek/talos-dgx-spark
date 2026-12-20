# Wiki Log

Append-only chronological record of wiki activity. **Newest entries at the top.**

Each entry starts with a consistent prefix so the log is greppable:

```
## [YYYY-MM-DD] <type> | <title>
```

Types: `ingest`, `decision`, `progress`, `lint`.
Timeline: `grep "^## \[" doc/log.md | head`.

---

## [2026-12-20] decision | Scoped update ownership to Talos, NVIDIA stack, and Spark firmware (Cilium CNI out of scope)

Clarified in [AGENTS.md](../AGENTS.md), [overview.md](overview.md), [goals.md](goals.md), [upstream-tracking.md](runbooks/upstream-tracking.md), [2026-12-20-upstream-audit.md](sources/2026-12-20-upstream-audit.md), and `kernel/upstream-watchlist.json` that `talos-dgx-spark` owns upgrades only for **Talos Linux / kernel, the NVIDIA stack, and Spark-specific firmware**; **Cilium** is the cluster-wide CNI upgraded separately by the Kubernetes cluster agent/operator and is tracked here strictly as reference-only for 64K BPF map compatibility.

## [2026-12-20] ingest | Codified mandatory upstream tracking requirement and ran 16-source live audit

Established upstream release and firmware tracking as a mandatory project requirement across 5 domains (`kernel`, `nvidia_driver`, `cuda`, `spark_firmware`, `networking`) via `kernel/upstream-watchlist.json`, `talos-dgx-spark check-upstream`, weekly `.github/workflows/upstream-check.yaml`, and offline CI lockfile checks; recorded the full 16-source live audit in [2026-12-20-upstream-audit.md](sources/2026-12-20-upstream-audit.md) and documented operational triage in [upstream-tracking.md](runbooks/upstream-tracking.md) ([plan](plans/2026-12-20-upstream-tracking-requirement.md)).

## [2026-12-18] progress | Fixed sparkos-fabric 70m BootTimeout reboot loop and hardened verify-bundle + QEMU gates

Pinned `open-64k` build definitions to `kindlingai/talos-dgx-kernel` `d3d61ed` (commit `6f61d046cf` / PR #13: `depends: [service: apid]`, `restart: untilSuccess`, exit `0` when unconfigured), rebuilt `initrd-0.img` keeping `vmlinuz` and signed NVIDIA kmods byte-identical, added `fabric_boot_safe` checking to `verify-bundle`, raised QEMU `spark-sim` default guest RAM to `4096 MiB` with fatal markers for `Waiting for extension service config` and initramfs tmpfs exhaustion, and proved the fix back-to-back in live QEMU `spark-sim` ([plan](plans/2026-12-18-fix-sparkos-fabric-boottimeout.md), [ADR-0001](decisions/ADR-0001-open-64k-kernel-and-thp-never.md)).

## [2026-12-16] ingest | Cloned and analyzed 7 upstream repos in external/ and added QEMU spark-sim topology

Indexed and cloned `talos`, `pkgs`, `extensions`, `talos-dgx-kernel`, `open-gpu-kernel-modules`, `linux` (`6.18.68`), and `cilium` in [`external/readme.md`](../external/readme.md) with 7 paired analysis pages in `doc/sources/`, documented the hardware-vs-QEMU fidelity matrix in [QEMU Spark Simulation Architecture](architecture/qemu-spark-simulation.md), and upgraded `qemu_harness.py` + `scripts/qemu-smoke.sh` with the `spark-sim` topology (ARM SMMUv3, NVMe, 3× PCIe NICs, `--talos-api-port`).

## [2026-12-16] decision | ADR-0001 accepted: open-64k kernel, THP never, Realtek firmware, omit iscsi-tools

Recorded [ADR-0001](decisions/ADR-0001-open-64k-kernel-and-thp-never.md) capturing the verified kernel, driver, firmware, and cmdline invariants for NVIDIA DGX Spark on Talos `v1.14.8`.

## [2026-12-16] progress | Extracted Talos DGX Spark optimization stack and verified live QEMU aarch64 pipeline

Initialized `talos-dgx-spark` with parameterized manifests and `open-64k` build lockfiles, implemented the `talos-dgx-spark` verification CLI and `qemu-system-aarch64` boot harness, verified a live 64K Talos boot in QEMU TCG (`~15 s`), and recorded [benchmarks](benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md), [architecture](architecture/talos-spark-64k-stack.md), and the [build/QEMU runbook](runbooks/build-and-qemu-test.md).
