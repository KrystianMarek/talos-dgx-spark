# ADR-0001: Standardize DGX Spark on `open-64k` Talos Kernel, `transparent_hugepage=never`, and `realtek-firmware` Without `iscsi-tools`

## Status

Accepted

## Date

2026-12-16

## Context

Running stock `4 KiB` Talos Linux on NVIDIA DGX Spark (GB10) left two measurable regressions versus headless Ubuntu DGX OS 7.6.0:

1. Talos `v1.14.7` (`6.18.65`) lacked mainline commit `7cca01c39cc8` (`cpufreq: CPPC`), pinning Cortex-X925 cores to `1.38 GHz`.
2. Even after upgrading to official `4 KiB` Talos `v1.14.8` (`6.18.67`), Talos's RAM-resident squashfs layers plus 4K GPU page tables left `~0.5–1.5 GiB/node` less `MemAvailable` than headless Ubuntu and suffered higher TLB pressure during TP=2 LLM decode.

Additionally, assembling a custom Talos `v1.14.8` initramfs surfaced two operational constraints:

- `kindlingai/talos-dgx-kernel`'s default extension list omits `siderolabs/realtek-firmware` (required for the Spark's Realtek RTL8127 10GbE NIC: `rtl_nic/rtl8127a-1.fw`).
- Including `siderolabs/iscsi-tools:v0.2.0` causes `iscsid` to crash-loop with `libcrypto.so.4: No such file or directory` against Talos `v1.14.8`'s OpenSSL 3 rootfs.

## Decision

Standardize DGX Spark Talos deployments on the **`open-64k`** profile (`v1.14.8-dgx1022.13`, pinned at release commit `d3d61ed`, which includes `kindlingai/talos-dgx-kernel#13` so unconfigured `sparkos-fabric` exits `0` instead of blocking Talos `StartAllServices` for 70 minutes):

1. Build Linux `6.18.67-talos-dgx1022.13-64k` with `CONFIG_ARM64_64K_PAGES=y` and NVIDIA open `580.178.04` carrying both UVM patches (HUB ATS TLB flush + `uvm_pack_sysmem_leaf_tables=Y`).
2. Enforce `arm64.nobti pci=pcie_bus_safe initcall_blacklist=tegra234_cbb_init transparent_hugepage=never` in boot manifests and **forbid** `iommu.passthrough=1` (which breaks GB10 `RmInitAdapter`).
3. Include `ghcr.io/siderolabs/realtek-firmware:20261124` and `ghcr.io/siderolabs/util-linux-tools:2.42.2`, and **exclude** `siderolabs/iscsi-tools` on dedicated inference Spark nodes.
4. Gate every built `(vmlinuz, initrd-0.img)` pair through `talos-dgx-spark verify-bundle` and `qemu-system-aarch64` boot verification before bare-metal rollout.

## Consequences

### Positive

- Reclaims `+2.07 GiB/node` `MemTotal` and puts serving `MemAvailable` ahead of headless Ubuntu DGX OS 7.6.0.
- Delivers `+16.2%` deterministic TP=2 decode throughput (`43.8 -> 50.9 tok/s`).
- Eliminates `khugepaged` 512 MiB THP reservation waste and `iscsi-tools` `libcrypto.so.4` service failures.

### Negative

- Requires building and signing the `open-64k` kernel + NVIDIA open kmods on `aarch64` Docker when tracking new Talos releases (until upstream Sidero publishes official 64K Spark schematics).
- Apple Silicon developer machines cannot run 64K guests under HVF (missing ARMv8 `TGran64`) and must execute QEMU boot tests under TCG (`~15 s` per boot).

### Risks

- Upstream Talos ABI bumps require re-auditing NVIDIA open UVM patches and verifying zero `libcrypto` / extension mismatches in QEMU before rollout.

## Alternatives Considered

- **Official Talos `v1.14.8` 4K (`official-4k` profile):** Kept as a supported, zero-compile fallback profile in `src/talos_dgx_spark/profiles.py`, but leaves `~1.6–1.9 GiB/node` of RAM and `~11.9%` decode speed on the table.

## References

- [Architecture: Talos Spark 64K Stack](../architecture/talos-spark-64k-stack.md)
- [Benchmarks: Talos 4K vs 64K vs DGX OS](../benchmarks/2026-12-16-talos-4k-vs-64k-vs-dgxos.md)
- [Runbook: Build & QEMU Test](../runbooks/build-and-qemu-test.md)
- [Wiki Index](../index.md)
