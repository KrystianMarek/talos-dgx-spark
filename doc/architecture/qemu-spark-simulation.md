# QEMU Architecture: Simulating NVIDIA DGX Spark (GB10) for Optimization Research

## Purpose

Defines how `talos-dgx-spark` uses `qemu-system-aarch64` to simulate the NVIDIA DGX Spark hardware and OS topology as closely as software emulation permits — separating what can be iterated rapidly in QEMU from what requires bare-metal GB10 validation.

## Hardware-to-QEMU Fidelity Matrix

| DGX Spark (GB10) Subsystem | QEMU `spark-sim` Representation | Fidelity | What We Can Test & Optimize in QEMU |
| --- | --- | --- | --- |
| **`arm64` CPU (`64 KiB` pages, 3-level PT)** | `-accel tcg -cpu max` (`TGran64=0`, `-smp 4` or `-smp 20`) | **High** (functional + MM accounting) | `64 KiB` vs `4 KiB` `MemTotal`, `VmallocUsed`, `Slab`, `Shmem`, `Total pages`, `512 MiB` HugeTLB, `transparent_hugepage=never`, `cma=`, `numa_balancing=disable`, KSPP sysctls |
| **ARM SMMUv3 + GICv3 ITS + 64-bit PCIe** | `-M virt,gic-version=3,its=on,iommu=smmuv3,highmem=on,highmem-ecam=on,highmem-mmio=on` + 4× `pcie-root-port` | **High** | Real `arm-smmu-v3` probe, `iommu: Default domain type: Translated` assertion (immediately catches accidental `iommu.passthrough=1`!), `pci=pcie_bus_safe` enumeration, IOMMU groups `0..9` |
| **System NVMe (`STATE`, `EPHEMERAL`, `u-models`)** | `-device nvme,bus=rp0,drive=nvme0,serial=SPARKNVME0` (sparse raw image) | **High** | Talos NVMe device discovery (`nvme0n1`), `VolumeConfig` (`EPHEMERAL` `grow: false`), `UserVolumeConfig` (`models` ext4), non-destructive partition layout |
| **1× Management NIC + 2× ConnectX-7 RoCE NICs** | 3× `virtio-net-pci` on `rp1`–`rp3` (slirp `mgmt0` + 2× fabric `hubport` / `socket` netdevs) | **Medium** (L2/L3 topology & MTU 9000; not hardware `mlx5_ib` RDMA) | Multi-NIC Talos network config, MTU `9000`, `arp_ignore=1`/`arp_announce=2`, `talosctl` live API via `--talos-api-port`, 2-node socket-linked cluster & Cilium 64K BPF map sizing |
| **UEFI + [Liferaft](https://github.com/KrystianMarek/liferaft) `LIFERAFT-BOOT` chain** | `edk2-aarch64-code.fd` + `acpi=on` (optional UEFI harness tier) | **High** | ACPI/IORT memory map, EFI stub boot, signed `BootTarget` manifest swaps |
| **Blackwell GB10 GPU & `nvidia-uvm` ATS** | _Not emulated_ (no virtual GB10 silicon in QEMU) | **None** (hardware-only) | Verify module/GSP presence in `initrd-0.img` via `verify-bundle`; measure VRAM, `uvm_pack_sysmem_leaf_tables`, `2190 MHz` clock cap, and TensorFold tok/s on bare-metal Sparks |
| **Cortex-X925 CPPC AMU Boost (`3.90 GHz`)** | _Not emulated_ (TCG has no CPPC firmware table) | **None** (hardware-only) | Verify Linux `>= 6.18.67` kernel release in QEMU; measure AMU `cpuinfo_avg_freq` on bare-metal Sparks |
| **ConnectX-7 Hardware RoCE v2 GID & RTL8127 PHY** | _Not emulated_ | **None** (hardware-only) | Verify `rtl8127a-1.fw` in `initrd-0.img` and `mlx5_ib` module load config; measure line-rate 200 GbE NCCL on bare-metal Sparks |

## Two Built-In QEMU Topologies (`qemu_harness.py`)

1. **`spark-sim` (default in `scripts/qemu-smoke.sh` and `talos-dgx-spark qemu-test`):**
   - Boots `-M virt,gic-version=3,its=on,iommu=smmuv3,highmem=on,highmem-ecam=on,highmem-mmio=on` with 4 PCIe root ports, NVMe (`nvme0`), 3× `virtio-net-pci` (`ens2` management + `ens3`/`ens4` dual fabric), and `virtio-rng-pci`.
   - Asserts **12 checks** (`9` core kernel/Talos checks + `smmuv3_verified` with `Translated` default domain + `nvme_verified` + `nic_count_observed >= 3`) in `~14–16 s` on Apple Silicon macOS under TCG.
   - Supports `--talos-api-port <port>` (`hostfwd=tcp:127.0.0.1:<port>-:50000`) to attach `talosctl` directly to the booted VM for interactive `apply-config`, `/proc/meminfo`, `/proc/vmallocinfo`, `bpftool`, and sysctl profiling.
2. **`minimal` (`--topology minimal`):**
   - Fast bare `-M virt,gic-version=3` smoke check (`9` core assertions) for minimal CI environments.

## Planned Advanced Simulation Modes (Research Roadmap)

1. **Two-Node Socket-Linked Spark Pair (`talos-dgx-spark-qemu-pair-sim`):**
   - Launch two `spark-sim` VMs (`rank0` and `rank1`) with `roce0` and `roce1` wired back-to-back over QEMU `stream`/`dgram` Unix sockets (`198.51.100.1/30 <-> .2/30` and `198.51.100.5/30 <-> .6/30`, MTU `9000`) plus Soft-RoCE (`rdma_rxe`) or Cilium 2-node BPF map profiling on `20` vCPUs (`-smp 20`) to measure exact 64K per-CPU BPF map memory.
2. **Kernel Memory & Boot-Time Experimentation (`talos-dgx-spark-kernel-mm-tuning`):**
   - Use `spark-sim` + `--talos-api-port` to A/B test kernel command-line and `config-64k` candidates discovered in `external/`:
     - `cma=256M` / `cma=512M` vs default `CONFIG_CMA_SIZE_MBYTES=1024` (up to `+768 MiB` potential `MemAvailable` reclaim)
     - `numa_balancing=disable` (eliminating single-node UMA NUMA-balancing overhead)
     - `CONFIG_SQUASHFS_DECOMP_MULTI_PERCPU=y` (faster cold rootfs/container decompression)
     - Cilium explicit `bpf-lb-map-max` / `bpf-neigh-global-max` caps under `64 KiB` pages.

## Why Apple Silicon Uses TCG for 64K Guests

Apple Silicon CPUs omit ARMv8 `TGran64` (`ID_AA64MMFR0_EL1.TGran64 = 0xF`), so macOS HVF cannot execute a `64 KiB` guest kernel. `select_accelerator()` automatically chooses `-accel tcg -cpu max` for `open-64k` on macOS (and x86_64 CI runners), `-accel hvf -cpu host` for `official-4k` on macOS, and `-accel kvm -cpu host` on native `aarch64` Linux hosts with `TGran64` + `/dev/kvm`.

## References

- [Architecture: Talos Spark 64K Stack](talos-spark-64k-stack.md)
- [Runbook: Build & QEMU Verification](../runbooks/build-and-qemu-test.md)
- [Reference Clones (`external/readme.md`)](../../external/readme.md)
- [Wiki Overview](../overview.md) · [Wiki Index](../index.md)
