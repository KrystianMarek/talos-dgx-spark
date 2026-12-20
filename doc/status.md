# Status

Current progress snapshot — the narrative complement to `bd status`. For the live work queue, run `bd ready` and `bd status`.

_Last updated: 2026-12-20_

## In progress

- _none — upstream tracking requirement codified and automated; ready for next backlog item._

## Done recently

- Made upstream update tracking a formal project requirement focused on **Talos / kernel**, the **NVIDIA stack** (drivers, CUDA, toolkit, NCCL, GDRCopy), and **Spark-specific firmware**—with **Cilium** explicitly marked reference-only because cluster-wide CNI upgrades are owned by the Kubernetes cluster agent/operator (`AGENTS.md`, `kernel/upstream-watchlist.json`, `talos-dgx-spark check-upstream`, weekly `.github/workflows/upstream-check.yaml`, offline CI alignment gate, [runbook](runbooks/upstream-tracking.md), and [2026-12-20 live audit](sources/2026-12-20-upstream-audit.md)).

- Fixed P1 `sparkos-fabric` 70-minute `BootTimeout` reboot loop on unconfigured `open-64k` nodes by bumping `kernel/talos-dgx-kernel.lock.json` + `kernel/build-open-64k.sh` to `d3d61ed` (`kindlingai/talos-dgx-kernel#13`), adding static `fabric_boot_safe` verification in `verify-bundle`, raising default QEMU RAM to `4096 MiB` so all 6 extensions mount cleanly, adding `Waiting for extension service config` and `rootfs image is not initramfs` to QEMU `FATAL_MARKERS`, and proving `Waiting` -> `Finished` back-to-back in live QEMU `spark-sim` (`talos-dgx-spark-fabric-boottimeout`).

- Initialized standalone `talos-dgx-spark` repository with `open-64k` build definitions, parameterized manifests, and LLM Wiki (`talos-dgx-spark-extract`).
- Implemented `talos-dgx-spark` Python CLI, pure-Python initramfs cpio/extension verifier, BootTarget manifest validator, and `qemu-system-aarch64` boot harness (`talos-dgx-spark-qemu-pipeline`).
- Verified live `qemu-system-aarch64 -accel tcg -cpu max` boot of `6.18.67-talos-dgx1022.13-64k` + `420 MiB` `initrd-0.img` in `~15 s`, confirming `64 KiB` page granule, `512 MiB` HugeTLB, GB10 cmdline, healthy `machined` + `containerd`, and zero fatal or `libcrypto.so.4` errors.
- Indexed and cloned 7 upstream optimization reference repos (`talos`, `pkgs`, `extensions`, `talos-dgx-kernel`, `open-gpu-kernel-modules`, `linux`, `cilium`) in `external/readme.md` with paired `doc/sources/` analysis pages (`talos-dgx-spark-research-setup`).
- Added `spark-sim` QEMU topology (ARM SMMUv3 `Translated` domain, GICv3 ITS, 4× PCIe root ports, virtual NVMe `nvme0`, 3× PCIe NICs, optional `--talos-api-port`) and verified 12/12 assertions live on `6.18.67-talos-dgx1022.13-64k`.
- Passed `pre-commit run --all-files`, `factory-gate verify --tier R1`, and `factory-gate probe`.

## Blocked / waiting

- _none_

## Next up

- `talos-dgx-spark-oci-publish` — Publish verified `open-64k` kernel + initrd artifacts and checksums via GitHub / OCI releases.
- `talos-dgx-spark-upstream-track` — Track upstream `talos-dgx-kernel` and Sidero Talos `v1.15` releases.
- `talos-dgx-spark-kernel-mm-tuning` — Evaluate `cma=`, `numa_balancing=disable`, `CONFIG_SQUASHFS_DECOMP_MULTI_PERCPU`, and 64K Cilium BPF maps in QEMU `spark-sim` + live Sparks.
- `talos-dgx-spark-qemu-pair-sim` — Add 2-node socket-linked QEMU `spark-sim` pair recipe for dual-NIC MTU 9000 and Cilium multi-node testing.
- `talos-dgx-spark-hil-bench` — Add reproducible hardware-in-the-loop Spark benchmark capture script.

## Related

- [goals.md](goals.md) · [log.md](log.md) · [index.md](index.md) · [overview.md](overview.md)
