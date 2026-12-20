# Upstream Tracking Runbook

## Purpose

Ensure `talos-dgx-spark` continuously tracks upstream updates across every layer of the NVIDIA DGX Spark (GB10, `arm64`) stack—Talos/kernel, NVIDIA open GPU drivers, CUDA and container runtime components, and Spark-specific firmware (UEFI, EC, SoC, TPM, USB PD, Realtek RTL8127 `linux-firmware`, ConnectX-7/RDMA)—so security fixes, GB10 hardware improvements, and ABI shifts are caught proactively before bare-metal builds.

## Update Ownership Boundary

- **Owned by `talos-dgx-spark` (upgrade focus):**
  - **Talos Linux & Kernel:** `kindlingai/talos-dgx-kernel`, `siderolabs/talos`, `siderolabs/pkgs`, `linux-6.18.y`, `siderolabs/extensions`.
  - **NVIDIA Stack:** `NVIDIA/open-gpu-kernel-modules`, CUDA Toolkit, `NVIDIA/nvidia-container-toolkit`, `NVIDIA/nccl`, `NVIDIA/k8s-device-plugin`, `NVIDIA/gdrcopy`.
  - **Spark-Specific Firmware:** NVIDIA DGX Spark Founders Edition UEFI, EC, SoC, TPM, USB PD, DGX OS baselines, and `linux-firmware` RTL8127 10GbE firmware.
- **Out of scope for upgrades (reference-only):**
  - **Cilium (cluster-wide CNI):** Cilium upgrades are handled by the separate agent/operator managing the Kubernetes cluster. `talos-dgx-spark` only provides Spark-specific node tuning (`manifests/cilium/cilium-node-config-spark-bpf.yaml`) and checks `cilium/cilium` strictly for 64K ARM64 BPF map compatibility awareness—do **not** plan or drive cluster-wide Cilium upgrades from this repository.

## When to Use

- **Mandatory project requirement:** Run before starting any kernel rebuild, driver bump, firmware update, or release cycle.
- **Automated cadence:** Runs weekly via `.github/workflows/upstream-check.yaml` (Mondays 09:00 UTC) and on manual `workflow_dispatch`.
- **Every PR / commit:** Offline schema, mandatory-category coverage, and lockfile alignment run automatically in `.github/workflows/ci.yaml` and `.forgejo/workflows/ci.yaml`.

## Prerequisites

- `uv` synced (`uv sync --group dev`)
- `git` on `PATH` (used for `git ls-remote` against kernel.org)
- Optional: `GITHUB_TOKEN` environment variable or authenticated `gh` CLI to avoid unauthenticated GitHub API rate limits

## Procedure

### Step 1 — Validate Watchlist Integrity Offline

```shell
uv run talos-dgx-spark check-upstream --offline
```

Expected output: JSON envelope with `"status": "ok"`, `"errors": []`, and all 5 mandatory categories (`kernel`, `nvidia_driver`, `cuda`, `spark_firmware`, `networking`) verified against `kernel/talos-dgx-kernel.lock.json`.

### Step 2 — Run the Live Upstream Audit

```shell
uv run talos-dgx-spark check-upstream
```

To fail with a non-zero exit code when any tracked upstream has a newer release (useful for alerting):

```shell
uv run talos-dgx-spark check-upstream --fail-on-updates
```

### Step 3 — Triage Findings by Domain

1. **Kernel (`kernel`):**
   - `kindlingai/talos-dgx-kernel`: Check new tags/commits for GB10 config, UVM patches, `dispram`, and `sparkos-fabric` updates.
   - `siderolabs/talos` & `siderolabs/pkgs`: Track `1.14.x` patch releases and `v1.15` GA readiness.
   - `linux-6.18-stable`: Review `v6.18.x` changelogs for `arm64/mm`, `cppc_cpufreq`, `arm-smmu-v3`, or `mlx5` fixes.
2. **NVIDIA Drivers (`nvidia_driver`):**
   - Compare `nvidia-open-gpu-r580-lts` (R580 LTS) and `nvidia-open-gpu-latest` (R595/R620+).
   - Never bump the driver version in `kernel/talos-dgx-kernel.lock.json` until both UVM patches (`0001-nvidia-uvm-flush-gpu-tlb-after-hub-ats-faults.patch` and `0002-nvidia-uvm-pack-user-leaf-page-tables.patch`) are verified against the new source tree.
3. **CUDA & Runtime (`cuda`):**
   - Track `nvidia-cuda-toolkit`, `nvidia-container-toolkit`, `nvidia-nccl`, and `nvidia-k8s-device-plugin`.
   - Confirm CUDA minor-version compatibility against the deployed NVIDIA driver branch (CUDA `13.x` runs on `>=R580`; CUDA `13.5` new features require `R620+`).
4. **Spark-Specific Firmware & Extensions (`spark_firmware`):**
   - Review `dgx-spark-firmware-and-os` (`UEFI`, `EC`, `SoC`, `TPM`, `USB PD`, `DGX OS`, `Canonical Kernel`) for GB10 platform updates (e.g., Dynamic Display Reserved Memory, fan/thermal curves, ConnectX-7 power management).
   - Track `linux-firmware-rtl8127` (`rtl_nic/rtl8127a-1.fw`), `siderolabs/extensions`, and `NVIDIA/gdrcopy`.
5. **Networking (`networking` — reference-only, compatibility awareness):**
   - Check `cilium/cilium` release notes only for changes affecting 64K ARM64 BPF map sizing or `CiliumNodeConfig` keys. Cluster-wide Cilium CNI upgrades are owned by the Kubernetes cluster agent/operator, not `talos-dgx-spark`.

### Step 4 — Record Significant Audits in the Wiki

When an audit reveals actionable upgrades or major upstream shifts:

1. Save a dated snapshot in `doc/sources/YYYY-MM-DD-upstream-audit.md` and register it in `doc/sources/README.md` and `doc/index.md`.
2. Append a chronological entry in `doc/log.md`.
3. Update `kernel/upstream-watchlist.json` whenever `kernel/talos-dgx-kernel.lock.json` pins change (enforced automatically by `--offline` CI checks).

## Verification

```shell
uv run talos-dgx-spark check-upstream --offline
uv run pytest tests/test_upstream.py
```

## Rollback

Revert edits to `kernel/upstream-watchlist.json` or `kernel/talos-dgx-kernel.lock.json` and re-run `uv run talos-dgx-spark check-upstream --offline`.

## Gotchas

- **GitHub API rate limits:** Unauthenticated requests are limited to 60 req/hr per IP. Export `GITHUB_TOKEN` or sign in with `gh auth login`; `check-upstream` automatically picks up `GITHUB_TOKEN`, `GH_TOKEN`, or `gh auth token`.
- **NVIDIA HTML table changes:** If NVIDIA changes column names on `docs.nvidia.com/dgx/dgx-spark/release-notes.html`, `web_spark_table` fails loudly rather than silently reporting `up_to_date`. Update `SPARK_TABLE_FIELDS` in `src/talos_dgx_spark/upstream.py` and add a regression fixture in `tests/test_upstream.py`.

## Related

- [2026-12-20 Upstream Audit](../sources/2026-12-20-upstream-audit.md)
- [Runbook: Build & QEMU Test](build-and-qemu-test.md)
- [ADR-0001: Open-64K Kernel & THP Never](../decisions/ADR-0001-open-64k-kernel-and-thp-never.md)
- [Wiki Index](../index.md) · [Goals](../goals.md) · [Status](../status.md)
