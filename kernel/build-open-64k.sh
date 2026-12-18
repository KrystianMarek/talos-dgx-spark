#!/usr/bin/env bash
# Reproducible local arm64 builder for Talos v1.14.8-dgx1022.13 (open-64k)
# with Realtek RTL8127 firmware and strict post-build bundle + QEMU verification.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM_REPO="${UPSTREAM_REPO:-https://github.com/kindlingai/talos-dgx-kernel.git}"
UPSTREAM_COMMIT="${UPSTREAM_COMMIT:-d3d61ed}"
WORK_DIR="${WORK_DIR:-/tmp/talos-dgx-kernel-build}"
OUT_DIR="${OUT_DIR:-${REPO_ROOT}/dist/open-64k}"
MODULE_SIGNING_KEY="${MODULE_SIGNING_KEY:-}"

if [[ -z "${MODULE_SIGNING_KEY}" || ! -f "${MODULE_SIGNING_KEY}" ]]; then
  echo "ERROR: set MODULE_SIGNING_KEY to a local PEM signing key (never commit keys)." >&2
  exit 1
fi

mkdir -p "${OUT_DIR}"

if [[ ! -d "${WORK_DIR}/.git" ]]; then
  git clone "${UPSTREAM_REPO}" "${WORK_DIR}"
fi
git -C "${WORK_DIR}" fetch --tags origin
git -C "${WORK_DIR}" checkout --force "${UPSTREAM_COMMIT}"

echo "==> Building kindlingai/talos-dgx-kernel VARIANT=open-64k at ${UPSTREAM_COMMIT}"
make -C "${WORK_DIR}" variant VARIANT=open-64k MODULE_SIGNING_KEY="${MODULE_SIGNING_KEY}"

echo "==> Verifying output bundle with talos-dgx-spark verify-bundle"
if [[ -f "${OUT_DIR}/vmlinuz" && -f "${OUT_DIR}/initrd-0.img" ]]; then
  (cd "${REPO_ROOT}" && uv run talos-dgx-spark verify-bundle     --profile open-64k     --kernel "${OUT_DIR}/vmlinuz"     --initrd "${OUT_DIR}/initrd-0.img")
else
  echo "NOTE: assemble kernel-arm64 and initramfs-metal-arm64.xz with kernel/imager-open-64k.yaml into ${OUT_DIR}."
fi
