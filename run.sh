#!/usr/bin/env bash
set -euo pipefail
LUMA_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$LUMA_ROOT/.venv/bin/python" ]]; then
  echo "Run $LUMA_ROOT/scripts/install.sh first." >&2
  exit 1
fi
exec "$LUMA_ROOT/.venv/bin/python" -m wallpaper_maker.app "$@"
