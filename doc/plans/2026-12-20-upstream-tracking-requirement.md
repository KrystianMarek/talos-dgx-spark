# Plan: Codify and Automate Upstream Tracking Requirement

## Objective

Make tracking upstream updates across every layer of the NVIDIA DGX Spark Talos stack—kernel, Talos/Sidero packages, NVIDIA open GPU drivers, CUDA & container runtime components, Spark-specific firmware (UEFI, EC, SoC, TPM, USB PD, RTL8127 `linux-firmware`, ConnectX-7/RDMA), and Cilium networking—a formal, automated project requirement enforced in code, CLI, CI, and documentation.

## Scope

- **Included:**
  - Machine-readable upstream manifest: `kernel/upstream-watchlist.json` declaring all mandatory categories (`kernel`, `nvidia_driver`, `cuda`, `spark_firmware`, `networking`), pinned versions, upstream sources, and check strategies.
  - Typed Python checker module `src/talos_dgx_spark/upstream.py` supporting both hermetic `--offline` validation (schema, required category coverage, and cross-check against `kernel/talos-dgx-kernel.lock.json`) and live network checks (GitHub releases, kernel.org `git ls-remote` tags, and NVIDIA DGX Spark + CUDA release notes parsing).
  - New CLI subcommand `talos-dgx-spark check-upstream` in `src/talos_dgx_spark/cli.py` and updated `schemas/cli-contract.schema.json`.
  - Unit and regression tests in `tests/test_upstream.py` proving required categories cannot be dropped, lockfile drift is rejected, and version/HTML parsers work cleanly.
  - CI integration: offline integrity gate in `.github/workflows/ci.yaml` and `.forgejo/workflows/ci.yaml`, plus weekly scheduled + dispatchable `.github/workflows/upstream-check.yaml`.
  - Project requirement & wiki updates: `AGENTS.md`, `doc/runbooks/upstream-tracking.md`, `doc/runbooks/README.md`, `doc/sources/2026-12-20-upstream-audit.md`, `doc/sources/README.md`, `doc/goals.md`, `doc/status.md`, `doc/log.md`, `doc/index.md`, `doc/plans/README.md`, and `README.md`.
- **Excluded:**
  - Upgrading the live `open-64k` kernel or driver version in this change (upgrades are evaluated separately after upstream check reports are triaged).

## Tasks

- [x] Add `kernel/upstream-watchlist.json` covering all 5 required domains (`kernel`, `nvidia_driver`, `cuda`, `spark_firmware`, `networking`).
- [x] Implement `src/talos_dgx_spark/upstream.py` and wire `check-upstream` into `src/talos_dgx_spark/cli.py` + `schemas/cli-contract.schema.json`.
- [x] Add unit & regression tests in `tests/test_upstream.py`.
- [x] Wire `--offline` check into `.github/workflows/ci.yaml` and `.forgejo/workflows/ci.yaml`, and add `.github/workflows/upstream-check.yaml`.
- [x] Codify the upstream-check requirement in `AGENTS.md`, create `doc/runbooks/upstream-tracking.md` and `doc/sources/2026-12-20-upstream-audit.md`, and update wiki indexes/status/log/goals.
- [x] Run live `uv run talos-dgx-spark check-upstream`, verify all quality gates (`ruff`, `mypy`, `pytest`, `pre-commit`, `factory-gate probe`), commit, and push.

## Milestones

1. Offline watchlist validation and lockfile cross-check passing in unit tests and CI.
2. Live `talos-dgx-spark check-upstream` cleanly checking every upstream source (kernel, NVIDIA driver, CUDA, Spark firmware, Cilium) with 0 errors.
3. Project requirement codified in `AGENTS.md`, runbook, dated audit source, and scheduled CI workflow.

## Dependencies

- Python 3.12+ standard library (`urllib.request`, `subprocess`, `json`, `re`) and `git` on PATH for `git ls-remote`.
- Optional `GITHUB_TOKEN` (or `gh auth token`) for higher GitHub API rate limits during live checks.

## Success Criteria

- `uv run talos-dgx-spark check-upstream --offline` exits `0` and verifies all 5 mandatory domains plus lockfile alignment.
- `uv run talos-dgx-spark check-upstream` runs live and reports exact upstream status across all tracked sources with `0` fetch/parse errors.
- `ruff`, `mypy --strict`, `pytest -m "not qemu"`, `pre-commit run --all-files`, and `factory-gate probe` all pass with zero private-infrastructure leaks.

## Related

- [Upstream Tracking Runbook](../runbooks/upstream-tracking.md)
- [2026-12-20 Upstream Audit](../sources/2026-12-20-upstream-audit.md)
- [Goals](../goals.md) · [Status](../status.md) · [Index](../index.md)
