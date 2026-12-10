#!/usr/bin/env bash
# Make sure the blog tooling venv exists, then print its python path.
# Works on the laptop and in a fresh cloud checkout.
set -euo pipefail
VENV="${BLOG_VENV:-$HOME/.local/share/majdrezik-blog/venv}"
if ! "$VENV/bin/python" -c "import cairosvg, PIL, requests" 2>/dev/null; then
  python3 -m venv "$VENV" >&2
  "$VENV/bin/pip" install -q cairosvg pillow requests >&2
fi
echo "$VENV/bin/python"
