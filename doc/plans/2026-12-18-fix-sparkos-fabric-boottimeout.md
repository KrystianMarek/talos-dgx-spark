# Plan: Fix `sparkos-fabric` 70-Minute `BootTimeout` Reboot Loop on Unconfigured `open-64k` Nodes

## Objective

Eliminate the 70-minute Talos `StartAllServices` `BootTimeout` reboot loop on `open-64k` DGX Spark nodes that configure ConnectX-7 statically via Talos machine config (without an `ExtensionServiceConfig` for `sparkos-fabric`), add a pre-hardware `verify-bundle` regression guard, rebuild `initrd-0.img` preserving the existing signed kernel and NVIDIA modules, and prove the fix live in QEMU `spark-sim`.

## Root Cause

`initrd-0.img` built from `kindlingai/talos-dgx-kernel` commit `e072648` bundles `sparkos-fabric` with:

```yaml
depends:
  - configuration: true
restart: always
```

Talos's `StartAllServices` sequencer waits for every loaded extension service to reach `Running` or `Finished` within `BootTimeout` (70 minutes). Without an `ExtensionServiceConfig` named `sparkos-fabric`, `ext-sparkos-fabric` remains in `Waiting` forever, keeping `MachineStatus` in `stage: booting` until `machined` reboots at boot + 70 minutes (`kindlingai/talos-dgx-kernel#12`).

Upstream fixed this in commit `6f61d046cf` ("fabric: exit 0 when unconfigured instead of blocking Talos boot (#13)"), included in the published `v1.14.8-dgx1022.13` release commit `d3d61edbaac2f0846f62fa5ef526d8c0b5d366c2`: `sparkos-fabric.yaml` switches to `depends: [service: apid]` and `restart: untilSuccess`, and `sparkos-fabric.c` exits `0` (`Finished`) when unconfigured without touching ConnectX interfaces.

## Scope

- **Included:**
  - Bump `kernel/talos-dgx-kernel.lock.json` and `kernel/build-open-64k.sh` to `d3d61ed` (`v1.14.8-dgx1022.13` release commit with `#13`).
  - Add `sparkos-fabric` boot-safety inspection (`depends: configuration: true` rejection) to `talos_dgx_spark.artifacts.verify_bundle` and `cli.py`, plus unit/regression tests in `tests/test_artifacts.py`.
  - Rebuild only `common/fabric-extension` from `d3d61edbaac2f0846f62fa5ef526d8c0b5d366c2` and reassemble `initrd-0.img` via `talos-dgx-kernel/imager:v1.14.8-64k`, keeping `vmlinuz` and signed NVIDIA modules unchanged.
  - Reproduce the `ext-sparkos-fabric` `Waiting` bug on the old `initrd-0.img` and verify `Finished` + clean `StartAllServices` completion on the rebuilt `initrd-0.img` in live QEMU `spark-sim`.
  - Update project wiki (`doc/plans/README.md`, `doc/decisions/ADR-0001-open-64k-kernel-and-thp-never.md`, `doc/status.md`, `doc/log.md`, `doc/index.md`).
- **Excluded:**
  - Kernel recompile or NVIDIA driver version bump (tracked separately in `talos-dgx-spark-upstream-track` and `talos-dgx-spark-kernel-mm-tuning`).
  - Bare-metal Spark node rollout (performed separately after verification).

## Tasks

- [x] Reproduce `ext-sparkos-fabric` `Waiting` state on the pre-fix `initrd-0.img` in QEMU `spark-sim`.
- [x] Bump `kernel/talos-dgx-kernel.lock.json` and `kernel/build-open-64k.sh` to `d3d61ed`.
- [x] Add `fabric_boot_safe` squashfs/cpio check to `src/talos_dgx_spark/artifacts.py`, wire into `cli.py`, raise QEMU default guest RAM to `4096 MiB` so all 6 extensions mount cleanly, add `rootfs image is not initramfs` and `Waiting for extension service config` to QEMU `FATAL_MARKERS`, and add regression tests in `tests/test_artifacts.py` and `tests/test_qemu_harness.py`.
- [x] Rebuild `common/fabric-extension` from `d3d61edbaac2f0846f62fa5ef526d8c0b5d366c2` (OCI digest `sha256:56601a99fe33c6038868f09c37eb8cf63658c865419fafa15c9f8f7b91e2b6de`) and assemble the fixed `initrd-0.img` with `talos-dgx-kernel/imager:v1.14.8-64k`.
- [x] Prove `verify-bundle` and `qemu-test` fail on pre-fix `initrd-0.img` and pass on rebuilt `initrd-0.img`; prove live QEMU `spark-sim` boot + `talosctl apply-config` transitions `ext-sparkos-fabric` to `Finished` (`sparkos-fabric: not configured, disabled`).
- [x] Update wiki pages, run all quality gates (`ruff`, `mypy`, `pytest`, `pre-commit`, `factory-gate probe`), close `talos-dgx-spark-fabric-boottimeout`, commit, and push.

## Milestones

1. Pre-fix symptom reproduced in QEMU `spark-sim`.
2. Fixed `initrd-0.img` built with byte-identical `vmlinuz` and upstream-matching `fabric-extension` OCI digest.
3. Regression guard, live QEMU `spark-sim` proof, and full repo quality gates passing.

## Dependencies

- Local Docker BuildKit builder (`talos-dgx-kernel`) and `talos-dgx-kernel/imager:v1.14.8-64k`.
- Cached OCI layouts from the prior `open-64k` build.
- `qemu-system-aarch64`, `talosctl`, and `zstd` on PATH.

## Success Criteria

- `talos-dgx-spark verify-bundle` rejects the pre-fix `initrd-0.img` and accepts the rebuilt `initrd-0.img` (6/6 checks).
- `./scripts/qemu-smoke.sh --profile open-64k --topology spark-sim` passes 12/12 checks on the rebuilt bundle.
- Applying an unconfigured Talos machine config in live QEMU `spark-sim` logs `sparkos-fabric: not configured, disabled` and transitions `ext-sparkos-fabric` to `Finished` (instead of `Waiting`).
- All linters, strict `mypy`, `pytest -m "not qemu"`, `pre-commit`, and `factory-gate probe` pass with zero private-infrastructure leaks.

## Related

- [ADR-0001: Open-64K Kernel & THP Never](../decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
- [Architecture: QEMU Spark Simulation](../architecture/qemu-spark-simulation.md)
- [Wiki Index](../index.md) · [Status](../status.md) · [Log](../log.md)
