# external/

Reference clones of third-party repositories this project integrates with,
investigates for performance optimizations, or compares against. Clones are
local working aids, never part of the project.

**The clones are read-only; this file is not.** Together with
`external/.gitignore`, this manifest pair is all that gets committed in
`external/`, and `external/readme.md` is expected to be maintained: every
clone added or removed must be reflected in the index table below, so a fresh
checkout stays reproducible.

## Rules

- **Clones are read-only.** Never modify, patch, or build from inside a
  clone. Record findings in `doc/` instead.
- **Never a dependency.** Code here must never be imported, vendored, copied,
  or symlinked into the project. If a clone contains something you need, add a
  real pinned dependency instead.
- **Clones are never committed.** The `.gitignore` in this directory ignores
  everything except this manifest pair (`.gitignore` and `readme.md`), so
  clones stay local. The index table below is the manifest that makes a fresh
  checkout reproducible: anyone (or any agent) can re-clone the exact ref from
  the table.
- **Keep the index current.** Whenever a clone is added or removed, update
  the table in the same change.
- **Every clone gets an analysis page.** Pair each clone with a dated page in
  `doc/sources/` (`YYYY-MM-DD-<repo>-analysis.md`) recording what was learned
  and why the clone was worth keeping.

## Adding a clone

```bash
git clone --depth 1 --branch <tag-or-branch> <origin-url> external/<directory>
git -C external/<directory> rev-parse HEAD   # record this ref in the table
```

Then add a row below and create the analysis page in `doc/sources/`.

## Index

| Directory | Origin URL | Ref (commit/tag) | Cloned | Why | Analysis page |
| --- | --- | --- | --- | --- | --- |
| `talos` | `https://github.com/siderolabs/talos.git` | `v1.14.8` (`e3d06c54ff64`) | 2026-12-16 | Talos `machined`, `initramfs`/squashfs RAM footprint, KSPP sysctls, volume/CRI defaults | [2026-12-16-talos-analysis.md](../doc/sources/2026-12-16-talos-analysis.md) |
| `pkgs` | `https://github.com/siderolabs/pkgs.git` | `release-1.14` (`192ef2589327`) | 2026-12-16 | Official Talos `arm64` kernel config, patches, OpenSSL/musl ABI, containerd/runc build flags | [2026-12-16-pkgs-analysis.md](../doc/sources/2026-12-16-pkgs-analysis.md) |
| `extensions` | `https://github.com/siderolabs/extensions.git` | `release-1.14` / `v1.14.8` (`66323c2929a1`) | 2026-12-16 | Official NVIDIA, Realtek firmware, and storage (`iscsi-tools`) system extension recipes | [2026-12-16-extensions-analysis.md](../doc/sources/2026-12-16-extensions-analysis.md) |
| `talos-dgx-kernel` | `https://github.com/kindlingai/talos-dgx-kernel.git` | `v1.14.8-dgx1022.13` (`e072648cd897`) | 2026-12-16 | Upstream `open-64k` kernel config (`config-64k`), UVM patches, `dispram`, `sparkos-fabric`, toolkit fixes | [2026-12-16-talos-dgx-kernel-analysis.md](../doc/sources/2026-12-16-talos-dgx-kernel-analysis.md) |
| `open-gpu-kernel-modules` | `https://github.com/NVIDIA/open-gpu-kernel-modules.git` | `580.196.11` (`853787f5371e`) | 2026-12-16 | NVIDIA open `nvidia-uvm` ATS/HMM/page-table internals and newer `580.196.11` delta vs `580.178.04` | [2026-12-16-open-gpu-kernel-modules-analysis.md](../doc/sources/2026-12-16-open-gpu-kernel-modules-analysis.md) |
| `linux` | `https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git` | `linux-6.18.y` / `v6.18.68` (`a3c82e3f4eda`) | 2026-12-16 | Linux `6.18` `arm64/mm`, `cppc_cpufreq`, `arm-smmu-v3`, `mlx5`, `mm/compaction`, and BPF JIT source | [2026-12-16-linux-analysis.md](../doc/sources/2026-12-16-linux-analysis.md) |
| `cilium` | `https://github.com/cilium/cilium.git` | `v1.20.5` (`150121410c14`) | 2026-12-16 | Cilium BPF map dynamic sizing (`bpf-map-dynamic-size-ratio`) and per-CPU map footprint on 64K ARM64 | [2026-12-16-cilium-analysis.md](../doc/sources/2026-12-16-cilium-analysis.md) |

## Related

- [doc/sources/README.md](../doc/sources/README.md) — where analysis pages live
- [doc/architecture/qemu-spark-simulation.md](../doc/architecture/qemu-spark-simulation.md) — QEMU simulation design for testing optimization hypotheses
- [doc/index.md](../doc/index.md) — wiki catalog
