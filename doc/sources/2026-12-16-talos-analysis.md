# Source Analysis: `siderolabs/talos` (`v1.14.8`)

- **Clone path:** `external/talos` (read-only, local-only)
- **Origin:** `https://github.com/siderolabs/talos.git`
- **Pinned ref:** `v1.14.8` (`e3d06c54ff647f9d532478881b710e6d02f25853`)
- **Date:** 2026-12-16

## Why Keep This Clone

`siderolabs/talos` owns `machined`, the initramfs rootfs mount pipeline, KSPP sysctl enforcement, containerd/CRI base runtime limits, and Talos volume/network controllers. Inspecting its source lets us quantify and reduce OS-level RAM overhead (`Shmem` squashfs footprint, controller services) and keep our worker patches aligned with Talos `v1.14+` schemas.

## Key Optimization Surfaces Located

- `pkg/machinery/kernel/kernel.go` — Default KSPP sysctls and kernel parameters enforced at boot (`enforceKSPPRequirements`).
- `internal/app/machined/pkg/runtime/v1alpha1/` — Boot sequencer phases (`systemRequirements`, `earlyServices`, `meta`, `dashboard`, `config`) and initramfs rootfs mount lifecycle (`~434 MiB` RAM-resident squashfs layers on Spark).
- `pkg/machinery/config/types/runtime/` — `CRIBaseRuntimeSpecConfig` (`RLIMIT_MEMLOCK`, `RLIMIT_STACK`) and extension service lifecycle.

## Optimization Leads

1. Measure exact `Shmem` and tmpfs/overlay overhead in QEMU `spark-sim` when trimming unused initramfs extensions or non-inference services.
2. Track Talos `v1.15` volume/extension API changes before bumping `talosVersion` in `manifests/talos/spark-worker-base-patch.yaml`.

## Related

- [external/readme.md](../../external/readme.md) · [doc/index.md](../index.md)
- [Architecture: Talos Spark 64K Stack](../architecture/talos-spark-64k-stack.md)
