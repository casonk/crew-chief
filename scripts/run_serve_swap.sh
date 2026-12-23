#!/usr/bin/env bash
# scripts/run_serve_swap.sh — foreground entrypoint of crew-chief-serve-swap.service.
# The models come from CREW_CHIEF_SWAP_MODELS (space-separated policy names), set in the
# environment or in ~/.config/crew-chief/serve-swap.env. CREW_CHIEF_SWAP_PORT and
# CREW_CHIEF_SWAP_TTL are optional.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/crew-chief/serve-swap.env"
if [[ -f "${ENV_FILE}" ]]; then
  set -a
  # shellcheck disable=SC1090
  . "${ENV_FILE}"
  set +a
fi

read -r -a MODELS <<<"${CREW_CHIEF_SWAP_MODELS:-}"
if ((${#MODELS[@]} == 0)); then
  echo "error: set CREW_CHIEF_SWAP_MODELS in ${ENV_FILE}" >&2
  exit 2
fi

export PYTHONPATH="${REPO_ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}"
exec python3 -m crew_chief serve --swap \
  --port "${CREW_CHIEF_SWAP_PORT:-8085}" --ttl "${CREW_CHIEF_SWAP_TTL:-300}" "${MODELS[@]}"
