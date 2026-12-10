#!/usr/bin/env bash
# Check, illustrate, build and deploy one post.
#   publish.sh "assets/blogs/<Title>"            check + build + commit + push
#   publish.sh "assets/blogs/<Title>" --dry-run  check + build only
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
PY="$HOME/.local/share/majdrezik-blog/venv/bin/python"
DIR="${1:?usage: publish.sh assets/blogs/<Title> [--dry-run]}"
DRY="${2:-}"
cd "$REPO"
DIR="${DIR%/}"
TITLE="$(basename "$DIR")"

[ -f "$DIR/blog.md" ] || { echo "missing $DIR/blog.md"; exit 1; }
[ -f "$DIR/meta.json" ] || { echo "missing $DIR/meta.json"; exit 1; }
[ -f "$DIR/scene.json" ] || { echo "missing $DIR/scene.json"; exit 1; }

LI_ARGS=()
SLUG="$("$PY" -c 'import sys; sys.path.insert(0, "scripts"); import importlib; b = importlib.import_module("build-blogs"); print(b.slugify(sys.argv[1]))' "$TITLE")"
LI="scripts/blog/linkedin-queue/$(date +%F)-$SLUG.txt"
[ -f "$LI" ] && LI_ARGS=(--linkedin "$LI")

"$PY" scripts/blog/style_guard.py "$DIR/blog.md" "${LI_ARGS[@]}"
"$PY" scripts/blog/illustrate.py "$DIR/scene.json" "$DIR/$TITLE.png"
"$PY" scripts/build-blogs.py

if [ "$DRY" = "--dry-run" ]; then
  echo "dry run: built locally, nothing committed"
  exit 0
fi

git add "$DIR" blogs index.html sitemap.xml scripts/blog
git commit -q -m "Blog: $TITLE"
git pull -q --rebase origin main
git push -q origin main
echo "published https://majdrezik.com/blogs/$SLUG.html"
