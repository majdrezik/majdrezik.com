#!/usr/bin/env python3
"""Reject blog drafts that read like generated text.

Usage: style_guard.py <path/to/blog.md> [--linkedin path/to/linkedin.txt]
Exit 0 when clean, 1 with a list of problems otherwise.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Characters that give generated text away, or that the author never types.
BANNED_CHARS = {
    "—": "em dash",
    "–": "en dash",
    "―": "horizontal bar",
    "→": "arrow",
    "…": "ellipsis character (type ... if you need it)",
    "•": "bullet character (use '- ')",
    "“": "curly double quote",
    "”": "curly double quote",
    "‘": "curly single quote",
    "’": "curly apostrophe",
}

# Phrases that scream template. Matched case-insensitively on word boundaries.
BANNED_PHRASES = [
    "delve", "delves", "delving", "tapestry", "testament to", "in today's",
    "fast-paced", "ever-evolving", "ever-changing", "landscape", "realm",
    "game-changer", "game changer", "paradigm shift", "unlock", "unleash",
    "elevate", "empower", "seamless", "seamlessly", "robust", "leverage",
    "leveraging", "harness", "navigate the", "navigating the", "embark",
    "journey", "dive into", "deep dive", "let's dive", "let's explore",
    "in conclusion", "to sum up", "in summary", "furthermore", "moreover",
    "additionally", "it's worth noting", "it is worth noting", "it's important to note",
    "it is important to note", "crucial", "pivotal", "vital role", "plays a key role",
    "cutting-edge", "state-of-the-art", "revolutionize", "revolutionizing",
    "transformative", "holistic", "synergy", "a myriad of", "plethora",
    "stands as", "serves as a reminder", "not just about", "it's not just",
    "it's not about", "the real question is", "here's the thing", "here's why",
    "buckle up", "spoiler alert", "the takeaway?", "the result?", "the catch?",
    "picture this", "imagine a world", "at the end of the day", "in a world where",
    "whether you're", "look no further", "rest assured", "fostering", "foster",
    "bustling", "meticulous", "meticulously", "underscores", "underscore",
    "intricate", "multifaceted", "nuanced", "comprehensive guide",
]

# Hype openers and patterns.
BANNED_PATTERNS = [
    (r"^\s*(so|well|alright),", "filler opener"),
    (r"\bnot only\b.*\bbut also\b", "'not only ... but also' construction"),
    (r"\b(isn't|is not|wasn't|was not) just\b[^.]*,\s*(it's|it is)\b", "'X isn't just Y, it's Z' construction"),
    (r"!\s*$", "exclamation mark at line end"),
    (r"[\U0001F300-\U0001FAFF☀-➿]", "emoji"),
]

MIN_WORDS, MAX_WORDS = 200, 650


def check_text(text: str, label: str, body_only: bool) -> list[str]:
    problems: list[str] = []
    for ch, name in BANNED_CHARS.items():
        for n, line in enumerate(text.splitlines(), 1):
            if ch in line:
                problems.append(f"{label}:{n}: {name} {ch!r}")
    low = text.lower()
    for phrase in BANNED_PHRASES:
        if re.search(rf"(?<![a-z]){re.escape(phrase)}(?![a-z])", low):
            problems.append(f"{label}: banned phrase '{phrase}'")
    for n, line in enumerate(text.splitlines(), 1):
        for pat, name in BANNED_PATTERNS:
            if re.search(pat, line, flags=re.IGNORECASE):
                problems.append(f"{label}:{n}: {name}")

    lines = [l for l in text.splitlines() if l.strip()]
    # Wall of one-line "punch" paragraphs is the classic LinkedIn-bot shape.
    short = sum(1 for l in lines if len(l.split()) <= 6 and not l.startswith(("#", "- ", "Source")))
    if lines and short / len(lines) > 0.35:
        problems.append(f"{label}: too many tiny one-liners ({short}/{len(lines)}), write real paragraphs")
    # Three bullet lists in one short post is a template, not a blog.
    lists = len(re.findall(r"(?:^- .*\n?)+", text, flags=re.MULTILINE))
    if lists > 2:
        problems.append(f"{label}: {lists} bullet lists, keep it to two at most")
    if body_only:
        words = len(re.findall(r"\b\w+\b", text))
        if not MIN_WORDS <= words <= MAX_WORDS:
            problems.append(f"{label}: {words} words, aim for {MIN_WORDS}-{MAX_WORDS}")
    return problems


def check_blog(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    problems: list[str] = []
    if not lines or not lines[0].strip():
        return [f"{path}: first line must be the title"]
    title = lines[0].strip()
    if title != path.parent.name:
        problems.append(f"{path}: first line '{title}' must equal the folder name '{path.parent.name}'")
    if re.search(r"[:/\\?#%*|\"<>]", title):
        problems.append(f"{path}: title has characters unsafe for a folder or URL")
    if not any(l.startswith(("Source:", "Sources:")) for l in lines):
        problems.append(f"{path}: missing a 'Source:' or 'Sources:' line")
    if not any(l.startswith("#") for l in lines[1:]):
        problems.append(f"{path}: missing hashtag line")
    problems += check_text("\n".join(lines[1:]), str(path), body_only=True)
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    problems = check_blog(Path(argv[0]))
    if "--linkedin" in argv:
        li = Path(argv[argv.index("--linkedin") + 1])
        problems += check_text(li.read_text(encoding="utf-8"), str(li), body_only=False)
    for p in problems:
        print(p)
    if not problems:
        print("style guard: clean")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
