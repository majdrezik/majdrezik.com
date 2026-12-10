#!/usr/bin/env python3
"""Generate /blogs/*.html pages and a posts manifest from assets/blogs/."""
from __future__ import annotations

import datetime as dt
import json
import re
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
BLOGS_DIR = ROOT / "assets" / "blogs"
OUT_DIR = ROOT / "blogs"
SITE = "https://majdrezik.com"
HOME = ROOT / "index.html"
CAROUSEL_START = "<!-- BLOG-CAROUSEL:START -->"
CAROUSEL_END = "<!-- BLOG-CAROUSEL:END -->"
CAROUSEL_SIZE = 10


def slugify(title: str) -> str:
    s = title.lower().strip()
    s = (
        s.replace('"', "")
        .replace("'", "")
        .replace("“", "")
        .replace("”", "")
        .replace("—", "-")
        .replace("–", "-")
    )
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def md_to_html(body: str) -> str:
    """Lightweight markdown: paragraphs, bullets, hashtags, source line."""
    lines = body.splitlines()
    blocks: list[str] = []
    list_items: list[str] = []
    tags: list[str] = []
    source = ""

    def flush_list():
        nonlocal list_items
        if list_items:
            items = "".join(f"<li>{esc(i)}</li>" for i in list_items)
            blocks.append(f"<ul>{items}</ul>")
            list_items = []

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped:
            flush_list()
            continue
        if stripped.startswith(("Source:", "Sources:")):
            flush_list()
            source = stripped
            continue
        if stripped.startswith("#") and all(t.startswith("#") for t in stripped.split()):
            # hashtag line like #DevOps #Kubernetes
            flush_list()
            tags = [t for t in stripped.split() if t.startswith("#")]
            continue
        if stripped.startswith("- "):
            list_items.append(stripped[2:])
            continue
        flush_list()
        blocks.append(f"<p>{esc(stripped)}</p>")

    flush_list()
    if tags:
        tag_html = " ".join(f'<span class="blog-tag">{esc(t)}</span>' for t in tags)
        blocks.append(f'<div class="blog-tags">{tag_html}</div>')
    if source:
        blocks.append(f'<p class="blog-source">{esc(source)}</p>')
    return "\n".join(blocks)


def parse_blog(folder: Path) -> dict:
    title = folder.name
    md = folder / "blog.md"
    body_lines: list[str] = []
    if md.exists():
        lines = md.read_text(encoding="utf-8").splitlines()
        start = 1 if lines and lines[0].strip() else 0
        body_lines = lines[start:]
        while body_lines and not body_lines[0].strip():
            body_lines.pop(0)

    img = None
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        candidate = folder / f"{title}{ext}"
        if candidate.exists():
            img = candidate
            break
    if not img:
        for p in folder.iterdir():
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                img = p
                break

    body = "\n".join(body_lines).strip()
    excerpt = "Read the full article."
    for para in body.split("\n"):
        p = para.strip()
        if not p or p.startswith("#") or p.startswith("Source") or p.startswith("- "):
            continue
        excerpt = p
        break
    if len(excerpt) > 160:
        excerpt = excerpt[:157].rsplit(" ", 1)[0] + "…"

    meta = {}
    meta_file = folder / "meta.json"
    if meta_file.exists():
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
    date = meta.get("date") or dt.date.fromtimestamp(folder.stat().st_mtime).isoformat()

    return {
        "title": title,
        "slug": slugify(title),
        "folder": title,
        "image": img.name if img else None,
        "body": body,
        "excerpt": excerpt,
        "date": date,
        "kind": meta.get("kind", "daily"),
        "cve": meta.get("cve"),
    }


ARTICLE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | Majd Rezik</title>
  <meta name="description" content="{excerpt}">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{url}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{excerpt}">
  <meta property="og:image" content="{image_url}">
  <meta property="article:published_time" content="{date}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="alternate" type="application/rss+xml" title="Majd Rezik blog" href="{site}/blogs/feed.xml">
  <script type="application/ld+json">{jsonld}</script>
  <link href="../assets/img/favicon.ico" rel="icon">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link href="../assets/vendor/bootstrap-icons/bootstrap-icons.css" rel="stylesheet">
  <link href="../assets/css/command-center.css" rel="stylesheet">
</head>
<body class="blog-page">
  <nav class="cc-nav" aria-label="Primary">
    <a href="../index.html" class="cc-nav__brand">
      <span class="cc-nav__status" aria-hidden="true"></span>
      majdrezik@cloud:~
    </a>
    <ul class="cc-nav__links">
      <li><a href="../index.html#hero">/boot</a></li>
      <li><a href="../index.html#about">/about</a></li>
      <li><a href="../index.html#blogs" class="active">/blogs</a></li>
      <li><a href="../index.html#skills">/skills</a></li>
      <li><a href="../index.html#broadcasts">/radio</a></li>
    </ul>
  </nav>

  <main class="blog-article">
    <div class="cc-container blog-article__inner">
      <a class="blog-back" href="index.html"><i class="bi bi-arrow-left"></i> Back to blogs</a>
      <article class="blog-post panel">
        <div class="panel-header">
          <div class="panel-dots"><span></span><span></span><span></span></div>
          <span>~/blogs/{slug}.md</span>
        </div>
        <div class="panel-body blog-post__body">
          {hero_img}
          <div class="section-label">blog.post</div>
          <h1 class="blog-post__title">{title}</h1>
          <div class="blog-post__meta"><time datetime="{date}">{date_human}</time>{badge}</div>
          <div class="blog-post__content">
            {content}
          </div>
        </div>
      </article>
    </div>
  </main>

  <footer id="footer">
    <div class="cc-container">
      <h3>majdrezik@cloud:~$</h3>
      <div class="copyright">&copy; Copyright <strong>Majd Rezik</strong>. All Rights Reserved</div>
    </div>
  </footer>
</body>
</html>
"""

INDEX_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Blogs | Majd Rezik</title>
  <meta name="description" content="DevOps, cloud, Kubernetes, and AI infrastructure notes by Majd Rezik.">
  <link rel="canonical" href="https://majdrezik.com/blogs/">
  <link rel="alternate" type="application/rss+xml" title="Majd Rezik blog" href="https://majdrezik.com/blogs/feed.xml">
  <link href="../assets/img/favicon.ico" rel="icon">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link href="../assets/vendor/bootstrap-icons/bootstrap-icons.css" rel="stylesheet">
  <link href="../assets/css/command-center.css" rel="stylesheet">
</head>
<body class="blog-page">
  <nav class="cc-nav" aria-label="Primary">
    <a href="../index.html" class="cc-nav__brand">
      <span class="cc-nav__status" aria-hidden="true"></span>
      majdrezik@cloud:~
    </a>
    <ul class="cc-nav__links">
      <li><a href="../index.html#hero">/boot</a></li>
      <li><a href="../index.html#about">/about</a></li>
      <li><a href="../index.html#blogs" class="active">/blogs</a></li>
      <li><a href="../index.html#skills">/skills</a></li>
    </ul>
  </nav>

  <main class="blog-index">
    <div class="cc-container">
      <div class="section-label">blog.stream</div>
      <h1 class="section-title">Blogs</h1>
      <p class="section-lead">Notes on DevOps, security, cloud, and AI. A new one most days, plus quick write-ups when a serious CVE drops.</p>
      <div class="blog-index-grid">
        {cards}
      </div>
    </div>
  </main>

  <footer id="footer">
    <div class="cc-container">
      <h3>majdrezik@cloud:~$</h3>
      <div class="copyright">&copy; Copyright <strong>Majd Rezik</strong>. All Rights Reserved</div>
    </div>
  </footer>
</body>
</html>
"""


def human_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.strftime('%b')} {d.day}, {d.year}"


def card_meta(p: dict) -> str:
    label = f"CVE · {p['cve']}" if p["kind"] == "cve" and p.get("cve") else "POST · ARTICLE"
    return f"{label} · {human_date(p['date']).upper()}"


def card_html(p: dict, prefix: str, heading: str, indent: str) -> str:
    img_html = ""
    if p["image"]:
        src = f"{prefix}assets/blogs/{quote(p['folder'])}/{quote(p['image'])}"
        img_html = (
            f'<div class="blog-card__img"><img src="{src}" alt="{esc(p["title"])}" loading="lazy"></div>'
        )
    # Pages under /blogs link siblings directly; the homepage links into blogs/
    href = f"{'' if prefix else 'blogs/'}{esc(p['slug'])}.html"
    lines = [
        f'<a class="blog-card" href="{href}">',
        f"  {img_html}",
        '  <div class="blog-card__content">',
        f'    <div class="blog-card__meta">{esc(card_meta(p))}</div>',
        f"    <{heading}>{esc(p['title'])}</{heading}>",
        f"    <p>{esc(p['excerpt'])}</p>",
        '    <span class="blog-card__cta">Read article <i class="bi bi-arrow-right"></i></span>',
        "  </div>",
        "</a>",
    ]
    return "\n".join(indent + l for l in lines)


def update_home_carousel(posts: list[dict]) -> None:
    html = HOME.read_text(encoding="utf-8")
    if CAROUSEL_START not in html or CAROUSEL_END not in html:
        print("index.html has no carousel markers, skipping homepage update")
        return
    indent = " " * 12
    cards = "\n\n".join(card_html(p, "", "h3", indent) for p in posts[:CAROUSEL_SIZE])
    before, rest = html.split(CAROUSEL_START, 1)
    _, after = rest.split(CAROUSEL_END, 1)
    HOME.write_text(f"{before}{CAROUSEL_START}\n{cards}\n{indent}{CAROUSEL_END}{after}", encoding="utf-8")


def write_feed(posts: list[dict]) -> None:
    items = []
    for p in posts[:30]:
        d = dt.datetime.fromisoformat(p["date"] if "T" in p["date"] else p["date"] + "T08:00:00+02:00")
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        url = f"{SITE}/blogs/{p['slug']}.html"
        items.append(
            "    <item>\n"
            f"      <title>{esc(p['title'])}</title>\n"
            f"      <link>{url}</link>\n"
            f"      <guid>{url}</guid>\n"
            f"      <pubDate>{format_datetime(d)}</pubDate>\n"
            f"      <description>{esc(p['excerpt'])}</description>\n"
            "    </item>"
        )
    (OUT_DIR / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n  <channel>\n'
        "    <title>Majd Rezik blog</title>\n"
        f"    <link>{SITE}/blogs/</link>\n"
        "    <description>DevOps, security, cloud, and AI notes by Majd Rezik.</description>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n",
        encoding="utf-8",
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    posts = []
    for folder in BLOGS_DIR.iterdir():
        if folder.is_dir():
            posts.append(parse_blog(folder))
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)

    # Clean old generated html (keep posts.json optional)
    for old in OUT_DIR.glob("*.html"):
        old.unlink()

    cards = []
    for p in posts:
        url = f"{SITE}/blogs/{p['slug']}.html"
        if p["image"]:
            src = f"../assets/blogs/{quote(p['folder'])}/{quote(p['image'])}"
            hero = f'<div class="blog-post__hero"><img src="{src}" alt="{esc(p["title"])}"></div>'
            image_url = f"{SITE}/assets/blogs/{quote(p['folder'])}/{quote(p['image'])}"
        else:
            hero = ""
            image_url = f"{SITE}/assets/img/profile-img.jpg"
        jsonld = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "BlogPosting",
                "headline": p["title"],
                "description": p["excerpt"],
                "image": image_url,
                "datePublished": p["date"],
                "mainEntityOfPage": url,
                "author": {"@type": "Person", "name": "Majd Rezik", "url": f"{SITE}/"},
            },
            ensure_ascii=False,
        ).replace("</", "<\\/")
        badge = (
            f' <span class="blog-post__badge">{esc(p["cve"])}</span>'
            if p["kind"] == "cve" and p.get("cve")
            else ""
        )

        page = ARTICLE_TEMPLATE.format(
            title=esc(p["title"]),
            excerpt=esc(p["excerpt"]),
            slug=esc(p["slug"]),
            hero_img=hero,
            content=md_to_html(p["body"]),
            url=url,
            image_url=image_url,
            date=esc(p["date"]),
            date_human=human_date(p["date"]),
            badge=badge,
            site=SITE,
            jsonld=jsonld,
        )
        (OUT_DIR / f"{p['slug']}.html").write_text(page, encoding="utf-8")
        cards.append(card_html(p, "../", "h2", " " * 8))

    index = INDEX_TEMPLATE.format(cards="\n\n".join(cards))
    (OUT_DIR / "index.html").write_text(index, encoding="utf-8")

    # Manifest for homepage carousel (paths relative to site root)
    manifest = []
    for p in posts:
        manifest.append(
            {
                "title": p["title"],
                "slug": p["slug"],
                "date": p["date"],
                "kind": p["kind"],
                "href": f"blogs/{p['slug']}.html",
                "image": f"assets/blogs/{p['folder']}/{p['image']}" if p["image"] else None,
                "excerpt": p["excerpt"],
            }
        )
    (OUT_DIR / "posts.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    write_feed(posts)
    update_home_carousel(posts)

    # Sitemap for search engines
    entries = [(f"{SITE}/", posts[0]["date"] if posts else None), (f"{SITE}/blogs/", posts[0]["date"] if posts else None)]
    entries += [(f"{SITE}/blogs/{p['slug']}.html", p["date"]) for p in posts]
    sitemap = "\n".join(
        f"  <url><loc>{u}</loc>" + (f"<lastmod>{d[:10]}</lastmod>" if d else "") + "</url>" for u, d in entries
    )
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{sitemap}\n</urlset>\n",
        encoding="utf-8",
    )
    print(f"Generated {len(posts)} blog pages + index + posts.json + feed.xml + sitemap.xml")


if __name__ == "__main__":
    main()
