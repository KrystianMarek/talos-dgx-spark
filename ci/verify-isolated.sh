#!/usr/bin/env bash
# ci/verify-isolated.sh — Run factory-gate inside an ephemeral, non-root container.
# Usage: ./ci/verify-isolated.sh [R1|R2] [intent-id] [optional-factory-gate-wheel-path] [--target all|<name>]
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${FACTORY_TARGET:-all}"
POSITIONAL=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      if [[ $# -lt 2 ]]; then
        echo "verify-isolated.sh: --target requires a value" >&2
        exit 2
      fi
      TARGET="$2"
      shift 2
      ;;
    --target=*)
      TARGET="${1#*=}"
      shift
      ;;
    *)
      POSITIONAL+=("$1")
      shift
      ;;
  esac
done

TIER="${POSITIONAL[0]:-R2}"
INTENT="${POSITIONAL[1]:-container-ci}"
WHEEL_PATH="${POSITIONAL[2]:-${FACTORY_GATE_WHEEL:-}}"
IMAGE_TAG="factory-gate-ci-talos-dgx-spark:local"

if ! command -v docker >/dev/null 2>&1; then
  echo "verify-isolated.sh: docker is required for isolated container verification" >&2
  exit 2
fi

# Workspace mode: delegate to each matching package's ci/verify-isolated.sh when root has no Containerfile.
if [[ ! -f "$PROJECT_DIR/ci/Containerfile" ]]; then
  MATCHED=0
  CANDIDATES=()
  for dir in "$PROJECT_DIR"/* "$PROJECT_DIR"/services/* "$PROJECT_DIR"/packages/* "$PROJECT_DIR"/languages/* "$PROJECT_DIR"/apps/* "$PROJECT_DIR"/profiles/*; do
    if [[ -d "$dir" && -f "$dir/gate.toml" && -f "$dir/ci/Containerfile" && -x "$dir/ci/verify-isolated.sh" ]]; then
      CANDIDATES+=("$dir")
    fi
  done

  for pkg_dir in "${CANDIDATES[@]}"; do
    rel_path="${pkg_dir#"$PROJECT_DIR"/}"
    base_name="$(basename "$pkg_dir")"
    if [[ "$TARGET" == "all" || ",$TARGET," == *",$base_name,"* || ",$TARGET," == *",$rel_path,"* ]]; then
      echo "[ci] workspace target: $rel_path" >&2
      "$pkg_dir/ci/verify-isolated.sh" "$TIER" "$INTENT" "$WHEEL_PATH"
      MATCHED=$((MATCHED + 1))
    fi
  done

  if [[ "$MATCHED" -eq 0 ]]; then
    echo "verify-isolated.sh: no workspace targets matched '$TARGET' under $PROJECT_DIR" >&2
    exit 2
  fi
  exit 0
fi

BUILD_CTX="$(mktemp -d)"
cleanup() { rm -rf "$BUILD_CTX"; }
trap cleanup EXIT

cp -f "$PROJECT_DIR/ci/Containerfile" "$BUILD_CTX/Containerfile"
if [[ -n "$WHEEL_PATH" && -f "$WHEEL_PATH" ]]; then
  cp -f "$WHEEL_PATH" "$BUILD_CTX/$(basename "$WHEEL_PATH")"
  HAS_LOCAL_WHEEL=1
else
  HAS_LOCAL_WHEEL=0
fi

echo "[ci] building ephemeral image $IMAGE_TAG ..." >&2
docker build \
  --quiet \
  --build-arg "HAS_LOCAL_WHEEL=$HAS_LOCAL_WHEEL" \
  -t "$IMAGE_TAG" \
  -f "$BUILD_CTX/Containerfile" \
  "$BUILD_CTX" >/dev/null

echo "[ci] running isolated factory-gate verify (tier=$TIER, intent=$INTENT) ..." >&2
COPYFILE_DISABLE=1 tar -C "$PROJECT_DIR" \
  --exclude='.venv' \
  --exclude='.factory-gate' \
  --exclude='dist' \
  --exclude='node_modules' \
  --exclude='target' \
  --exclude='.pytest_cache' \
  --exclude='.mypy_cache' \
  --exclude='.ruff_cache' \
  --exclude='__pycache__' \
  -cf - . \
| docker run \
  --rm \
  -i \
  --cap-drop=ALL \
  --security-opt=no-new-privileges:true \
  -e "FACTORY_ISOLATED=1" \
  -e "FACTORY_EXECUTOR_ID=ephemeral-container-ci" \
  "$IMAGE_TAG" \
  bash -euo pipefail -c '
    tar -C /workspace --no-same-owner -xf - >&2
    cd /workspace
    if [[ -f /workspace/ci/container-prepare.sh ]]; then
      bash /workspace/ci/container-prepare.sh >&2
    fi
    factory-gate verify --project-root /workspace --tier "'"$TIER"'" --intent "'"$INTENT"'" --isolated
  '
