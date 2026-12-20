# Goals

Long-horizon (north star) and short-horizon (current cycle) goals for `talos-dgx-spark`.

## North star (long horizon)

- Make immutable Talos Linux the highest-performing, lowest-overhead, and safest Kubernetes OS for NVIDIA DGX Spark (GB10) inference clusters, beating stock DGX OS on both usable unified memory and deterministic token decode throughput.
- Catch every kernel, extension, command-line, and shared-library regression automatically in QEMU `aarch64` CI before any artifact is staged onto bare-metal Sparks.
- Continuously audit upstream repositories and vendor release notes as a standing project requirement via `talos-dgx-spark check-upstream` and weekly CI, focusing upgrade decisions on **Talos Linux / kernel, the NVIDIA stack (open drivers, CUDA, container toolkit, NCCL, GDRCopy), and Spark-specific firmware** (while tracking Cilium reference-only for 64K BPF compatibility, since cluster-wide CNI upgrades are owned by the Kubernetes cluster agent/operator).

## Current cycle (short horizon)

- [ ] Track upstream Talos `v1.15` and NVIDIA `590+` open-64k kernel compatibility (`talos-dgx-spark-upstream-track`).
- [ ] Add automated release / OCI publishing for verified `open-64k` bundles and SHA-256 attestations (`talos-dgx-spark-oci-publish`).
- [ ] Add optional hardware-in-the-loop (HIL) benchmark runner comparing live Spark nodes against recorded baselines (`talos-dgx-spark-hil-bench`).

## Achieved

- [x] Packaged complete DGX Spark Talos `v1.14.8-dgx1022.13` `open-64k` build definitions, parameterized Kubernetes/Talos manifests, verified benchmarks, and LLM Wiki (`talos-dgx-spark-extract`).
- [x] Implemented and verified live `qemu-system-aarch64` TCG boot testing proving `6.18.67-talos-dgx1022.13-64k`, `64 KiB` pages (`Total pages: 32768` + `512 MiB` HugeTLB), and clean Talos maintenance startup (`talos-dgx-spark-qemu-pipeline`).

## Related

- [overview.md](overview.md) · [status.md](status.md) · [index.md](index.md)
- [vision/](vision/README.md) · [plans/](plans/README.md)
