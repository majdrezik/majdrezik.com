#!/usr/bin/env python3
"""Check every HTML page for broken local links and images, and basic tags.

Usage: check_site.py   (prints problems, exit 1 if any, else "site check: clean")
"""
from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {"apps", "projects", "assets", ".git"}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[tuple[str, str]] = []
        self.title = False
        self.imgs_without_alt = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for key in ("href", "src"):
            if a.get(key):
                self.refs.append((tag, a[key]))
        if tag == "title":
            self.title = True
        if tag == "img" and not a.get("alt"):
            self.imgs_without_alt += 1


def local_target(page: Path, ref: str) -> Path | None:
    u = urlparse(ref)
    if u.scheme or ref.startswith(("#", "mailto:", "tel:", "javascript:", "//")):
        return None
    path = unquote(u.path)
    if not path:
        return None
    target = (ROOT / path.lstrip("/")) if path.startswith("/") else (page.parent / path)
    if target.is_dir() or path.endswith("/"):
        target = target / "index.html"
    return target


def main() -> int:
    problems = []
    pages = [p for p in ROOT.rglob("*.html") if not SKIP_DIRS & set(p.relative_to(ROOT).parts[:1])]
    for page in pages:
        parser = Page()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        rel = page.relative_to(ROOT)
        if not parser.title and page.name != "maintenance.html":
            problems.append(f"{rel}: no <title>")
        if parser.imgs_without_alt:
            problems.append(f"{rel}: {parser.imgs_without_alt} <img> without alt")
        for tag, ref in parser.refs:
            target = local_target(page, ref)
            if target is not None and not target.exists():
                problems.append(f"{rel}: broken {tag} -> {ref}")
    for p in problems:
        print(p)
    print("site check: clean" if not problems else f"site check: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
