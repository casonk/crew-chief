#!/usr/bin/env bash
# scripts/install_serve_swap_systemd.sh — render and install the llama-swap service as a
# user-level systemd unit via the shared clockwork scheduler utility.
#
# The unit is neither enabled nor started: while it runs it holds an ecu GPU lease the size
# of its largest model, so start it only when you want it.
#
# Usage:
#   scripts/install_serve_swap_systemd.sh [--render-only] [--unit-dir DIR] [--clockwork-repo PATH]

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMPLATE_PATH="${REPO_ROOT}/config/clockwork/crew-chief-serve-swap.toml.template"
UNIT_TARGET_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
CLOCKWORK_REPO_DEFAULT="${REPO_ROOT}/../clockwork"
CLOCKWORK_REPO="${CLOCKWORK_REPO:-${CLOCKWORK_REPO_DEFAULT}}"
RENDER_ONLY=0

usage() {
  cat <<EOF
Usage: install_serve_swap_systemd.sh [options]

Render the llama-swap service as a user-level systemd unit via clockwork.
It is not enabled or started.

Options:
  --render-only         Write the unit file only; skip daemon-reload.
  --unit-dir DIR        Override the target unit directory.
  --clockwork-repo PATH Override the sibling clockwork repo path fallback.
  --help                Show this help text.
EOF
}

fail() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

escape_sed_replacement() {
  printf '%s' "$1" | sed 's/[&|]/\\&/g'
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --render-only)
      RENDER_ONLY=1
      shift
      ;;
    --unit-dir)
      UNIT_TARGET_DIR="$2"
      shift 2
      ;;
    --clockwork-repo)
      CLOCKWORK_REPO="$2"
      shift 2
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      fail "unknown argument: $1"
      ;;
  esac
done

command -v python3 >/dev/null 2>&1 || fail "python3 not found"
[[ -f "${TEMPLATE_PATH}" ]] || fail "missing template: ${TEMPLATE_PATH}"

# Resolve clockwork command.
if command -v clockwork >/dev/null 2>&1; then
  CLOCKWORK_CMD=(clockwork)
else
  [[ -d "${CLOCKWORK_REPO}/src/clockwork" ]] || \
    fail "clockwork not found at ${CLOCKWORK_REPO} and not on PATH"
  export PYTHONPATH="${CLOCKWORK_REPO}/src${PYTHONPATH:+:${PYTHONPATH}}"
  CLOCKWORK_CMD=(python3 -m clockwork)
fi

# Substitute placeholders into a temp manifest.
# Use XDG_RUNTIME_DIR (e.g. /run/user/1000) if /tmp is unavailable.
_TMPDIR="${TMPDIR:-${XDG_RUNTIME_DIR:-${HOME}/.cache/crew-chief}}"
mkdir -p "${_TMPDIR}"
TMP_MANIFEST="$(mktemp -p "${_TMPDIR}")"
trap 'rm -f "${TMP_MANIFEST}"' EXIT

sed \
  -e "s|__REPO_ROOT__|$(escape_sed_replacement "${REPO_ROOT}")|g" \
  "${TEMPLATE_PATH}" > "${TMP_MANIFEST}"

"${CLOCKWORK_CMD[@]}" install \
  --manifest "${TMP_MANIFEST}" \
  --target systemd-user \
  --unit-dir "${UNIT_TARGET_DIR}"

if (( RENDER_ONLY == 1 )); then
  exit 0
fi

export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
systemctl --user daemon-reload
echo ""
echo "Installed. Set CREW_CHIEF_SWAP_MODELS in ~/.config/crew-chief/serve-swap.env, then:"
echo "  XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user start crew-chief-serve-swap.service"
