#!/usr/bin/env bash
# bootstrap.sh — Initialize local git hooks (pre-commit + bd) in this rendered starter.
# Safe to re-run in any fresh checkout.
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROLE="maintainer"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --role) ROLE="$2"; shift 2 ;;
    --help|-h)
      echo "Usage: ./bootstrap.sh [--role maintainer|contributor]"
      exit 0
      ;;
    *) echo "Unknown flag: $1" >&2; exit 2 ;;
  esac
done

git -C "$PROJECT_DIR" rev-parse --git-dir >/dev/null 2>&1 || git -C "$PROJECT_DIR" init -q

if command -v pre-commit >/dev/null 2>&1; then
  if [[ ! -f "$PROJECT_DIR/.git/hooks/pre-commit" ]] || ! grep -q "BEGIN BEADS INTEGRATION" "$PROJECT_DIR/.git/hooks/pre-commit"; then
    (cd "$PROJECT_DIR" && pre-commit install)
  fi
fi

ensure_beads_markers() {
  local agents="$PROJECT_DIR/AGENTS.md"
  [[ -f "$agents" ]] || return 0
  if grep -q 'BEADS-INTEGRATION:BEGIN' "$agents"; then
    return 0
  fi
  local tmp
  tmp="$(mktemp "$agents.bootstrap.XXXXXX")"
  cat "$agents" > "$tmp"
  cat >> "$tmp" <<'EOF'

<!-- BEADS-INTEGRATION:BEGIN -->
<!-- Managed by bd (beads). Do not hand-edit between these markers. -->
<!-- Region reserved by bootstrap.sh because 'bd init' updateAgentFile panicked; -->
<!-- a subsequent successful 'bd init' will populate this block. -->
<!-- BEADS-INTEGRATION:END -->
EOF
  mv -f "$tmp" "$agents"
}

wire_bd_hook() {
  local hook="$PROJECT_DIR/.git/hooks/pre-commit"
  local source="$PROJECT_DIR/.beads/hooks/pre-commit"
  [[ -f "$hook" && -f "$source" ]] || return 0
  if grep -q "BEGIN BEADS INTEGRATION" "$hook"; then
    return 0
  fi
  local beads_block current
  beads_block="$(sed -n '/BEGIN BEADS INTEGRATION/,/END BEADS INTEGRATION/p' "$source")"
  [[ -n "$beads_block" ]] || return 0
  current="$(cat "$hook")"
  if [[ "$current" == '#!'*$'
'* ]]; then
    current="${current#*$'
'}"
  fi
  {
    printf '#!/usr/bin/env bash\n'
    printf '%s\n\n' "$beads_block"
    printf '%s\n' "$current"
  } > "$hook.new"
  mv -f "$hook.new" "$hook"
  chmod +x "$hook"
  git -C "$PROJECT_DIR" config --unset core.hooksPath 2>/dev/null || true
}

if command -v bd >/dev/null 2>&1 && command -v dolt >/dev/null 2>&1; then
  if [[ ! -f "$PROJECT_DIR/.beads/config.yaml" ]]; then
    (cd "$PROJECT_DIR" && bd init) || true
  fi
  ensure_beads_markers
  wire_bd_hook
  git -C "$PROJECT_DIR" config beads.role "$ROLE"
fi

echo "Bootstrap complete for $PROJECT_DIR."
