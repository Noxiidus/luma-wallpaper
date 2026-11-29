#!/usr/bin/env bash
set -euo pipefail
LUMA_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$LUMA_ROOT"
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv --without-pip .venv
fi
if .venv/bin/python -m pip --version >/dev/null 2>&1; then
  LUMA_PIP=(.venv/bin/python -m pip)
elif python3 -m pip --version >/dev/null 2>&1; then
  LUMA_PIP=(python3 -m pip --python "$LUMA_ROOT/.venv/bin/python")
else
  .venv/bin/python -m ensurepip || {
    echo "Install python3-pip and python3-venv with your distribution's package manager, then rerun." >&2
    exit 1
  }
  LUMA_PIP=(.venv/bin/python -m pip)
fi
"${LUMA_PIP[@]}" install -r requirements.lock
"${LUMA_PIP[@]}" install --no-build-isolation -e '.[dev]'
# Qt needs libxcb-cursor0, which some Zorin installations omit. Keep an
# unprivileged copy beside the app instead of modifying system packages.
if ! ldconfig -p 2>/dev/null | grep -q libxcb-cursor.so.0; then
  if command -v apt >/dev/null && command -v dpkg-deb >/dev/null; then
    mkdir -p .runtime/downloads
    (cd .runtime/downloads && apt download libxcb-cursor0)
    for package in .runtime/downloads/libxcb-cursor0_*.deb; do
      dpkg-deb -x "$package" .runtime
    done
  else
    echo "Please install your distribution's xcb-cursor package before launching." >&2
  fi
fi
.venv/bin/python scripts/install_launcher.py
echo "Installed Luma. Launch it from your application menu or run $LUMA_ROOT/run.sh"
