# Source Analysis: `siderolabs/extensions` (`release-1.14` / `v1.14.8`)

- **Clone path:** `external/extensions` (read-only, local-only)
- **Origin:** `https://github.com/siderolabs/extensions.git`
- **Pinned ref:** `release-1.14` / `v1.14.8` (`66323c2929a140163e6cbdea379887f590daff32`)
- **Date:** 2026-12-16

## Why Keep This Clone

Contains the official Talos system extension build recipes under `nvidia-gpu/`, `firmware/realtek-firmware/`, and `storage/iscsi-tools/`. Essential for maintaining our minimal, crash-free 6-extension Spark initramfs.

## Key Observed Paths

- `nvidia-gpu/{nvidia-modules,nonfree,nvidia-container-toolkit,nvidia-fabricmanager,nvidia-gdrdrv-device}/` — Official Sidero NVIDIA extension packaging (`580.196.07` LTS on `v1.14.8`).
- `firmware/realtek-firmware/` — Packages `rtl_nic/rtl8127a-1.fw` required by DGX Spark's Realtek RTL8127 10GbE management NIC (omitted from `kindlingai/talos-dgx-kernel`'s default ISO extension list).
- `storage/iscsi-tools/` — Confirmed source of the OpenSSL 4 (`libcrypto.so.4`) ABI mismatch against Talos `v1.14.8`'s OpenSSL 3 rootfs; omitted in `kernel/imager-open-64k.yaml`.

## Optimization Leads

1. Evaluate `nvidia-gdrdrv-device` applicability and upstream `nvidia-modules` open-64k support once Sidero tracks 64K ARM64 schematics.
2. Track `firmware/realtek-firmware` updates for RTL8127 stability.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [ADR-0001: Open-64K Kernel & THP Never](../decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
