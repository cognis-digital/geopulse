#!/usr/bin/env sh
# geopulse installer for Linux & macOS. Pure POSIX sh, idempotent.
# Creates a project virtualenv at ./.venv, installs geopulse editable
# (with dev extras), verifies the CLI, and prints next steps.
set -eu

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$HERE"

VENV="$HERE/.venv"
EXTRAS="${GEOPULSE_EXTRAS:-.[dev]}"

# --- locate a suitable Python (3.10+) --------------------------------------
PY=""
for cand in python3 python; do
  if command -v "$cand" >/dev/null 2>&1; then
    if "$cand" -c 'import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)' 2>/dev/null; then
      PY="$cand"; break
    fi
  fi
done
if [ -z "$PY" ]; then
  echo "error: Python 3.10+ is required but was not found on PATH." >&2
  exit 1
fi
echo "==> Using $("$PY" --version 2>&1) ($("$PY" -c 'import sys;print(sys.executable)'))"

# --- create venv (idempotent) ----------------------------------------------
if [ ! -x "$VENV/bin/python" ]; then
  echo "==> Creating virtualenv at $VENV"
  "$PY" -m venv "$VENV"
else
  echo "==> Reusing existing virtualenv at $VENV"
fi
VPY="$VENV/bin/python"

# --- install ----------------------------------------------------------------
echo "==> Upgrading pip"
"$VPY" -m pip install --upgrade pip >/dev/null
echo "==> Installing geopulse (editable) with extras: $EXTRAS"
"$VPY" -m pip install -e "$EXTRAS"

# --- verify -----------------------------------------------------------------
echo "==> Verifying the geopulse CLI"
"$VPY" -m geopulse list-sources >/dev/null && echo "    list-sources OK"

cat <<EOF

geopulse installed successfully.

Next steps:
  . "$VENV/bin/activate"                     # activate the venv (bash/zsh)
  geopulse list-sources                      # show wired public feeds
  geopulse --offline export -c all -f kmz -o sa.kmz    # Google Earth package
  geopulse --offline export -c all -f datapackage -o sa.zip  # ATAK data package

Or run without activating:
  "$VPY" -m geopulse list-sources
EOF
