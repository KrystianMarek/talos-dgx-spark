# Upstream Audit Snapshot — 2026-12-20

- **Captured:** 2026-12-20
- **Command:** `uv run talos-dgx-spark check-upstream` (16/16 sources checked, 0 errors, 10 newer upstream releases detected)
- **Watchlist:** `kernel/upstream-watchlist.json` aligned with `kernel/talos-dgx-kernel.lock.json` (`v1.14.8-dgx1022.13` / `d3d61ed`)

## Summary Table

| Category | Source | Pinned / Baseline | Latest Upstream (2026-12-20) | Status | Notes |
| --- | --- | --- | --- | --- | --- |
| `kernel` | `kindlingai/talos-dgx-kernel` | `v1.14.8-dgx1022.13` (`d3d61ed`) | `v1.14.8-dgx1022.13` (2026-12-16) | `up_to_date` | Zero open PRs/issues on `main`; experimental `talos-1.15-linux-nvidia-7.0` branch last updated 2026-10-26 (`2d52298d6e`). |
| `kernel` | `siderolabs/talos` (1.14 LTS) | `v1.14.8` | `v1.14.8` (2026-12-09) | `up_to_date` | Latest 1.14 stable release. |
| `kernel` | `siderolabs/talos` (v1.15 track) | `v1.14.8` | `v1.15.0-rc.0` (2026-12-09) | `update_available` | Release candidate; `siderolabs/pkgs` already tagged `v1.15.0` and `main` tracks Linux `7.3.10`. |
| `kernel` | `siderolabs/pkgs` | `v1.14.0` | `v1.15.0` (2026-12-09) | `update_available` | `release-1.14` branch remains at `192ef2589327` (2026-12-09). |
| `kernel` | Linux `6.18.y` stable | `v6.18.67` | `v6.18.70` | `update_available` | 3 upstream stable patches ahead of `6.18.67`; Linux `7.0.9` / `7.3.9` active on 7.x. |
| `nvidia_driver` | `NVIDIA/open-gpu-kernel-modules` (R580 LTS) | `580.178.04` | `580.196.11` (2026-11-23) | `update_available` | `siderolabs/extensions` `release-1.14` uses `580.196.07`; verify both UVM patches before bumping from `580.178.04`. |
| `nvidia_driver` | `NVIDIA/open-gpu-kernel-modules` (latest) | `580.178.04` | `620.85.02` (2026-12-02) | `update_available` | `siderolabs/extensions` `main` moved LTS to `620.70.10` (with standalone Fabric Manager `2.0.0.rel106`); R621 beta is `621.73.07` (2026-12-18). |
| `cuda` | NVIDIA CUDA Toolkit | `13.0 Update 3` | `13.5 Update 1` (2026-12-09) | `update_available` | Existing CUDA `13.x` workloads run on `>=R580` under minor-version compatibility; CUDA `13.5` new features require `R620+`. |
| `cuda` | `NVIDIA/nvidia-container-toolkit` | `v1.19.1` | `v1.20.3` (2026-12-14) | `update_available` | Upstream container toolkit 1 minor + 3 patches ahead of `siderolabs/extensions` `release-1.14`. |
| `cuda` | `NVIDIA/nccl` | `v2.30.0` | `v2.32.7-1` (2026-11-24) | `update_available` | DGX OS 7.6.0 shipped `2.30u1`; upstream NCCL is on `2.32.7`. |
| `cuda` | `NVIDIA/k8s-device-plugin` | `v0.20.2` | `v0.20.2` (2026-11-17) | `up_to_date` | Latest release. |
| `spark_firmware` | NVIDIA DGX Spark Founders Edition Firmware & OS | DGX OS `7.6.0`, Driver `580.178.04`, CUDA `13.0.3`, Kernel `7.0.0-1019`, UEFI `1.111.17`, EC `3.13.7`, USB PD `0.5.25`, TPM `7.516.1`, SoC `2.158.15` | Identical (Oct 2026 release, notes updated 2026-12-16) | `up_to_date` | Canonical DGX OS 7.6.0 moved to Linux `7.0.0-1019` (large `pfnmap`, 1 GB EGM chunks, MPAM); UEFI `1.111.17` adds Dynamic Display Reserved Memory (`512 MB` headless min). |
| `spark_firmware` | `linux-firmware` (RTL8127 10GbE) | `20261124` | `20261124` | `up_to_date` | Matches `ghcr.io/siderolabs/realtek-firmware:20261124`. |
| `spark_firmware` | `siderolabs/extensions` (1.14 LTS) | `v1.14.8` | `v1.14.8` (2026-12-09) | `up_to_date` | `main` (1.15) bumps `rdma-core` `57.0 -> 65.1` and `util-linux-tools` `2.42.2 -> 2.42.4`. |
| `spark_firmware` | `NVIDIA/gdrcopy` | `v2.5.2` | `v2.7` (2026-11-16) | `update_available` | Upstream GPUDirect RDMA copy driver ahead of `siderolabs/extensions` `release-1.14`. |
| `networking` | `cilium/cilium` (v1.20) | `v1.20.5` | `v1.20.6` (2026-12-17) | `update_available` | Reference-only for 64K BPF map compatibility; cluster-wide Cilium CNI upgrades are handled by the Kubernetes cluster agent/operator, not `talos-dgx-spark`. |

## Actionable Recommendations (Talos, NVIDIA Stack & Spark Firmware Scope)

1. **No urgent bare-metal rebuild needed today:** `kindlingai/talos-dgx-kernel` (`v1.14.8-dgx1022.13` / `d3d61ed`), `siderolabs/talos` `v1.14.8`, `realtek-firmware:20261124`, and NVIDIA DGX Spark Founders Edition firmware (`UEFI 1.111.17` / `EC 3.13.7` / `SoC 2.158.15` / `Driver 580.178.04`) are all current.
2. **Low-risk near-term NVIDIA stack updates (independent of kernel rebuild):** Container workloads can safely adopt newer CUDA `13.x` libraries and NCCL `2.32.7` on the existing R580 driver via CUDA minor-version compatibility. *(Cluster-wide Cilium CNI upgrades are out of scope here and owned by the Kubernetes cluster agent/operator.)*
3. **Next major OS/kernel milestone to watch (`talos-dgx-spark-upstream-track`):** Talos `v1.15.0` GA + `kindlingai/talos-dgx-kernel` rebase onto `v1.15` / Linux `7.x` + NVIDIA R620 (`620.85.02+`) + `rdma-core 65.1` + `nvidia-container-toolkit v1.20.3`.

## Related

- [Upstream Tracking Runbook](../runbooks/upstream-tracking.md)
- [Plan: Codify and Automate Upstream Tracking Requirement](../plans/2026-12-20-upstream-tracking-requirement.md)
- [Wiki Index](../index.md) · [Status](../status.md) · [Log](../log.md)
