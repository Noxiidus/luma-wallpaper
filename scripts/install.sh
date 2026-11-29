#!/usr/bin/env bash
set -euo pipefail
LUMA_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$LUMA_ROOT"
# Override the interpreter with LUMA_PYTHON=python3.12 ./scripts/install.sh
LUMA_PYTHON="${LUMA_PYTHON:-python3}"
if ! "$LUMA_PYTHON" -c 'import sys; raise SystemExit(sys.version_info < (3, 11))' 2>/dev/null; then
  echo "Luma needs Python 3.11 or newer. On macOS: brew install python@3.12, then LUMA_PYTHON=python3.12 $0" >&2
  exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
  "$LUMA_PYTHON" -m venv --without-pip .venv
fi
if .venv/bin/python -m pip --version >/dev/null 2>&1; then
  LUMA_PIP=(.venv/bin/python -m pip)
elif "$LUMA_PYTHON" -m pip --version >/dev/null 2>&1; then
  LUMA_PIP=("$LUMA_PYTHON" -m pip --python "$LUMA_ROOT/.venv/bin/python")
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
# macOS uses Qt's Cocoa backend and needs no X11 libraries.
if [[ "$(uname -s)" == "Linux" ]] && ! ldconfig -p 2>/dev/null | grep -q libxcb-cursor.so.0; then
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
if [[ "$(uname -s)" == "Darwin" ]]; then
  echo "Installed Luma. Open it from ~/Applications (Launchpad / Spotlight) or run $LUMA_ROOT/run.sh"
else
  echo "Installed Luma. Launch it from your application menu or run $LUMA_ROOT/run.sh"
fi
