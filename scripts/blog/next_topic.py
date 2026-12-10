#!/usr/bin/env python3
"""Print today's category, its angles, and recent titles to avoid repeating."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main() -> None:
    topics = json.loads((HERE / "topics.json").read_text())["categories"]
    history = []
    for meta in (ROOT / "assets/blogs").glob("*/meta.json"):
        m = json.loads(meta.read_text())
        history.append((m.get("date", ""), m.get("category", ""), meta.parent.name))
    history.sort(reverse=True)

    last_used = {}
    for date, cat, _ in history:
        last_used.setdefault(cat, date)
    # Never used beats used long ago; ties keep topics.json order.
    pick = min(topics, key=lambda c: last_used.get(c, ""))

    print(json.dumps({
        "category": pick,
        "angles": topics[pick],
        "last_used": last_used.get(pick),
        "recent_titles": [t for _, _, t in history[:20]],
    }, indent=2))


if __name__ == "__main__":
    main()
