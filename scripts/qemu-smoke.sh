#!/usr/bin/env bash
# Boot-test a Talos DGX Spark (vmlinuz, initrd-0.img) bundle inside qemu-system-aarch64
# and verify kernel release, 64K/4K page granule, HugeTLB registration, GB10 cmdline,
# ARM SMMUv3 + NVMe + 3x PCIe NICs (in spark-sim topology), machined + containerd health,
# and zero fatal/shared-library errors.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROFILE="${SPARK_PROFILE:-open-64k}"
TOPOLOGY="${SPARK_QEMU_TOPOLOGY:-spark-sim}"
KERNEL="${SPARK_KERNEL:-}"
INITRD="${SPARK_INITRD:-}"
MEM_MIB="${SPARK_QEMU_MEM_MIB:-2048}"
SMP="${SPARK_QEMU_SMP:-4}"
TIMEOUT="${SPARK_QEMU_TIMEOUT:-60}"
LOG_OUT="${SPARK_QEMU_LOG:-}"

usage() {
  cat <<'USAGE'
Usage: ./scripts/qemu-smoke.sh --kernel <vmlinuz> --initrd <initrd-0.img> [--profile open-64k|official-4k] [--topology spark-sim|minimal] [--save-log <path>]

Environment equivalents: SPARK_KERNEL, SPARK_INITRD, SPARK_PROFILE, SPARK_QEMU_TOPOLOGY, SPARK_QEMU_MEM_MIB, SPARK_QEMU_SMP, SPARK_QEMU_TIMEOUT, SPARK_QEMU_LOG.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --kernel) KERNEL="$2"; shift 2 ;;
    --initrd) INITRD="$2"; shift 2 ;;
    --profile) PROFILE="$2"; shift 2 ;;
    --topology) TOPOLOGY="$2"; shift 2 ;;
    --memory-mib) MEM_MIB="$2"; shift 2 ;;
    --smp) SMP="$2"; shift 2 ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --save-log) LOG_OUT="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "${KERNEL}" || -z "${INITRD}" ]]; then
  echo "ERROR: --kernel and --initrd (or SPARK_KERNEL/SPARK_INITRD) are required." >&2
  usage >&2
  exit 2
fi

if ! command -v qemu-system-aarch64 >/dev/null 2>&1; then
  echo "ERROR: qemu-system-aarch64 not found on PATH (install qemu)." >&2
  exit 1
fi

cd "${REPO_ROOT}"

echo "==> 1) Verifying bundle integrity (kernel header, extensions, firmware)..." >&2
uv run talos-dgx-spark verify-bundle \
  --profile "${PROFILE}" \
  --kernel "${KERNEL}" \
  --initrd "${INITRD}"

echo "==> 2) Booting under qemu-system-aarch64 (profile=${PROFILE}, topology=${TOPOLOGY}, mem=${MEM_MIB}MiB, smp=${SMP})..." >&2
args=(
  uv run talos-dgx-spark qemu-test
  --profile "${PROFILE}"
  --topology "${TOPOLOGY}"
  --kernel "${KERNEL}"
  --initrd "${INITRD}"
  --memory-mib "${MEM_MIB}"
  --smp "${SMP}"
  --timeout "${TIMEOUT}"
)
if [[ -n "${LOG_OUT}" ]]; then
  args+=(--save-log "${LOG_OUT}")
fi

"${args[@]}"
