#!/usr/bin/env python3
"""Render a blog hero image from a small scene description.

Usage: illustrate.py scene.json out.png

The look matches the existing blog art: dark navy backdrop, glowing blue
isometric objects, red for the threat path, green for the safe outcome.

scene.json:
{
  "accent": "blue",                       # backdrop tint: blue | red | teal | violet
  "elements": [
    {"id": "dev", "type": "laptop", "x": 300, "y": 520, "tone": "blue", "platform": true},
    {"id": "agent", "type": "robot", "x": 760, "y": 420, "tone": "blue", "badge": "check"},
    {"id": "bad", "type": "cube", "x": 1180, "y": 760, "tone": "red", "icon": "biohazard"}
  ],
  "links": [
    {"from": "dev", "to": "agent", "tone": "blue"},
    {"from": "agent", "to": "bad", "tone": "red", "dashed": true, "elbow": true}
  ]
}

Element types: server, cube, database, shield, cloud, robot, laptop, panel,
user, lock, key, bug, gear, chip, globe, warning, wheel, branch, cluster,
pipeline, terminal, envelope, card.
Common fields: x, y (center, canvas is 1536x1024), scale (default 1),
tone (blue | red | green | amber | violet | teal), platform (bool),
badge (check | x | warn | lock), icon (inner glyph for shield/panel/cube/card:
check, x, lock, user, bug, gear, branch, puzzle, key, biohazard, warn, cloud),
label (short mono text under the element, use sparingly).
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops, ImageFilter

W, H = 1536, 1024
COS, SIN = math.cos(math.radians(30)), 0.5

TONES = {
    #        top        left       right      stroke     glow
    "blue": ("#3b82f6", "#1e3a8a", "#1d4ed8", "#7cc4ff", "#3b9cff"),
    "red": ("#ef4444", "#7f1d1d", "#b91c1c", "#ff8a8a", "#ff3b3b"),
    "green": ("#22c55e", "#14532d", "#15803d", "#86efac", "#22e07a"),
    "amber": ("#f59e0b", "#78350f", "#b45309", "#fcd34d", "#ffb020"),
    "violet": ("#8b5cf6", "#3b0764", "#6d28d9", "#c4b5fd", "#a066ff"),
    "teal": ("#14b8a6", "#134e4a", "#0f766e", "#5eead4", "#22d3c5"),
}
BACKDROPS = {
    "blue": ("#0b1f4d", "#050b1f"),
    "red": ("#2a0d1c", "#07060f"),
    "teal": ("#06303a", "#04101a"),
    "violet": ("#1f1147", "#07061a"),
}


def t(tone: str) -> tuple[str, ...]:
    return TONES.get(tone, TONES["blue"])


def pts(*xy: float) -> str:
    return " ".join(f"{xy[i]:.1f},{xy[i + 1]:.1f}" for i in range(0, len(xy), 2))


# ---------------------------------------------------------------- primitives

def iso_box(cx: float, cy: float, size: float, h: float, tone: str, glass: bool = False) -> str:
    """Box whose ground footprint is centered on (cx, cy)."""
    top, left, right, stroke, _ = t(tone)
    a, b = size * COS, size * SIN
    op = ' fill-opacity="0.28"' if glass else ""
    return (
        f'<g filter="url(#soft)">'
        f'<polygon points="{pts(cx - a, cy - h, cx, cy + b - h, cx, cy + b, cx - a, cy)}" fill="{left}"{op} stroke="{stroke}" stroke-width="1.6" stroke-opacity="0.7"/>'
        f'<polygon points="{pts(cx, cy + b - h, cx + a, cy - h, cx + a, cy, cx, cy + b)}" fill="{right}"{op} stroke="{stroke}" stroke-width="1.6" stroke-opacity="0.7"/>'
        f'<polygon points="{pts(cx, cy - b - h, cx + a, cy - h, cx, cy + b - h, cx - a, cy - h)}" fill="{top}"{op} stroke="{stroke}" stroke-width="2"/>'
        f"</g>"
    )


def platform(cx: float, cy: float, size: float, tone: str) -> str:
    _, left, right, stroke, glow = t(tone)
    a, b = size * COS, size * SIN
    h = 18
    return (
        f'<ellipse cx="{cx}" cy="{cy + 10}" rx="{a * 1.15:.0f}" ry="{b * 1.15:.0f}" fill="{glow}" opacity="0.07"/>'
        f'<polygon points="{pts(cx - a, cy, cx, cy + b, cx, cy + b + h, cx - a, cy + h)}" fill="#0b1633"/>'
        f'<polygon points="{pts(cx, cy + b, cx + a, cy, cx + a, cy + h, cx, cy + b + h)}" fill="#0e1d42"/>'
        f'<polygon points="{pts(cx, cy - b, cx + a, cy, cx, cy + b, cx - a, cy)}" fill="#13254f" stroke="{stroke}" stroke-width="2" stroke-opacity="0.85" filter="url(#glow)"/>'
    )


def glyph(kind: str, cx: float, cy: float, s: float, color: str) -> str:
    """Small line icon centered at (cx, cy), roughly 2s wide."""
    sw = max(2.5, s * 0.16)
    g = f'fill="none" stroke="{color}" stroke-width="{sw:.1f}" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "check":
        return f'<polyline points="{pts(cx - s * .55, cy, cx - s * .15, cy + s * .4, cx + s * .6, cy - s * .45)}" {g}/>'
    if kind == "x":
        return (f'<line x1="{cx - s * .45}" y1="{cy - s * .45}" x2="{cx + s * .45}" y2="{cy + s * .45}" {g}/>'
                f'<line x1="{cx + s * .45}" y1="{cy - s * .45}" x2="{cx - s * .45}" y2="{cy + s * .45}" {g}/>')
    if kind == "lock":
        return (f'<rect x="{cx - s * .55}" y="{cy - s * .1}" width="{s * 1.1}" height="{s * .8}" rx="{s * .12}" {g}/>'
                f'<path d="M{cx - s * .32},{cy - s * .1} v{-s * .25} a{s * .32},{s * .32} 0 0 1 {s * .64},0 v{s * .25}" {g}/>')
    if kind == "user":
        return (f'<circle cx="{cx}" cy="{cy - s * .3}" r="{s * .3}" {g}/>'
                f'<path d="M{cx - s * .6},{cy + s * .6} a{s * .6},{s * .5} 0 0 1 {s * 1.2},0" {g}/>')
    if kind == "bug":
        return (f'<ellipse cx="{cx}" cy="{cy + s * .1}" rx="{s * .35}" ry="{s * .5}" {g}/>'
                f'<line x1="{cx}" y1="{cy - s * .2}" x2="{cx}" y2="{cy + s * .6}" {g}/>'
                + "".join(f'<line x1="{cx + d * s * .35}" y1="{cy + o * s}" x2="{cx + d * s * .7}" y2="{cy + o * s - s * .1}" {g}/>'
                          for d in (-1, 1) for o in (-.1, .15, .4)))
    if kind == "gear":
        teeth = "".join(
            f'<line x1="{cx + math.cos(i * math.pi / 4) * s * .45:.1f}" y1="{cy + math.sin(i * math.pi / 4) * s * .45:.1f}" '
            f'x2="{cx + math.cos(i * math.pi / 4) * s * .7:.1f}" y2="{cy + math.sin(i * math.pi / 4) * s * .7:.1f}" {g}/>'
            for i in range(8))
        return f'<circle cx="{cx}" cy="{cy}" r="{s * .42}" {g}/><circle cx="{cx}" cy="{cy}" r="{s * .15}" {g}/>' + teeth
    if kind == "branch":
        return (f'<circle cx="{cx - s * .35}" cy="{cy - s * .5}" r="{s * .15}" {g}/>'
                f'<circle cx="{cx - s * .35}" cy="{cy + s * .5}" r="{s * .15}" {g}/>'
                f'<circle cx="{cx + s * .4}" cy="{cy - s * .2}" r="{s * .15}" {g}/>'
                f'<line x1="{cx - s * .35}" y1="{cy - s * .35}" x2="{cx - s * .35}" y2="{cy + s * .35}" {g}/>'
                f'<path d="M{cx + s * .4},{cy - s * .05} q0,{s * .35} {-s * .75},{s * .45}" {g}/>')
    if kind == "puzzle":
        return (f'<path d="M{cx - s * .5},{cy - s * .3} h{s * .3} a{s * .15},{s * .15} 0 1 1 {s * .3},0 h{s * .3} v{s * .3} '
                f'a{s * .15},{s * .15} 0 1 1 0,{s * .3} v{s * .3} h{-s * 1.1} z" {g}/>')
    if kind == "key":
        return (f'<circle cx="{cx - s * .35}" cy="{cy}" r="{s * .28}" {g}/>'
                f'<path d="M{cx - s * .07},{cy} h{s * .7} m{-s * .2},0 v{s * .25} m{-s * .2},{-s * .25} v{s * .2}" {g}/>')
    if kind == "biohazard":
        parts = "".join(
            f'<circle cx="{cx + math.cos(a) * s * .3:.1f}" cy="{cy + math.sin(a) * s * .3:.1f}" r="{s * .3}" {g}/>'
            for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6))
        return parts + f'<circle cx="{cx}" cy="{cy}" r="{s * .12}" fill="{color}"/>'
    if kind == "warn":
        return (f'<polygon points="{pts(cx, cy - s * .6, cx + s * .65, cy + s * .5, cx - s * .65, cy + s * .5)}" {g}/>'
                f'<line x1="{cx}" y1="{cy - s * .2}" x2="{cx}" y2="{cy + s * .15}" {g}/>'
                f'<circle cx="{cx}" cy="{cy + s * .33}" r="{sw * .6:.1f}" fill="{color}"/>')
    if kind == "cloud":
        return f'<path d="{cloud_path(cx, cy, s * .9)}" {g}/>'
    return ""


def cloud_path(cx: float, cy: float, s: float) -> str:
    return (f"M{cx - s},{cy + s * .45} a{s * .45},{s * .45} 0 0 1 {s * .15},{-s * .85} "
            f"a{s * .6},{s * .6} 0 0 1 {s * 1.05},{-s * .25} a{s * .5},{s * .5} 0 0 1 {s * .75},{s * .55} "
            f"a{s * .3},{s * .3} 0 0 1 {s * .05},{s * .55} z")


# ---------------------------------------------------------------- elements

def el_server(e, cx, cy, s):
    out = []
    tone = e["tone"]
    stroke = t(tone)[3]
    unit = 34 * s
    for i in range(3):
        base = cy - i * (unit + 6 * s)
        out.append(iso_box(cx, base, 80 * s, unit, tone))
        a, b = 80 * s * COS, 80 * s * SIN
        for j, w in enumerate((0.25, 0.4, 0.15)):
            x0 = cx + a * (0.12 + j * 0.3)
            y0 = base + b - b * (0.12 + j * 0.3) - unit * 0.5
            out.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0 + a * w * .8:.1f}" y2="{y0 - b * w * .8:.1f}" '
                       f'stroke="{"#5eead4" if j != 1 else stroke}" stroke-width="{3 * s:.1f}" stroke-linecap="round" filter="url(#glow)"/>')
    return "".join(out), 3 * (unit + 6 * s) + 40 * s


def el_cube(e, cx, cy, s):
    out = iso_box(cx, cy, 95 * s, 95 * s, e["tone"], glass=True)
    out += iso_box(cx, cy - 22 * s, 52 * s, 50 * s, e["tone"])
    if e.get("icon"):
        out += glyph(e["icon"], cx, cy - 75 * s, 18 * s, "#ffffff")
    return out, 150 * s


def el_database(e, cx, cy, s):
    top, left, right, stroke, _ = t(e["tone"])
    rx, ry, h = 90 * s, 30 * s, 130 * s
    yt = cy - h
    out = [f'<defs><linearGradient id="db{id(e)}" x1="0" x2="1"><stop offset="0" stop-color="{left}"/><stop offset="1" stop-color="{right}"/></linearGradient></defs>',
           f'<g filter="url(#soft)"><path d="M{cx - rx},{yt} v{h} a{rx},{ry} 0 0 0 {2 * rx},0 v{-h}" fill="url(#db{id(e)})" stroke="{stroke}" stroke-width="2"/>']
    for k in (0.33, 0.66):
        out.append(f'<path d="M{cx - rx},{yt + h * k} a{rx},{ry} 0 0 0 {2 * rx},0" fill="none" stroke="{stroke}" stroke-width="2" opacity="0.8"/>')
    out.append(f'<ellipse cx="{cx}" cy="{yt}" rx="{rx}" ry="{ry}" fill="{top}" stroke="{stroke}" stroke-width="2"/></g>')
    return "".join(out), h + 40 * s


def el_shield(e, cx, cy, s):
    top, left, _, stroke, _ = t(e["tone"])
    w, h = 120 * s, 145 * s
    y0 = cy - h * .55
    d = (f"M{cx},{y0} L{cx + w / 2},{y0 + h * .18} L{cx + w / 2},{y0 + h * .5} "
         f"Q{cx + w / 2},{y0 + h * .85} {cx},{y0 + h} Q{cx - w / 2},{y0 + h * .85} {cx - w / 2},{y0 + h * .5} "
         f"L{cx - w / 2},{y0 + h * .18} Z")
    gid = f"sh{id(e)}"
    out = (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
           f'<stop offset="1" stop-color="{left}"/></linearGradient></defs>'
           f'<path d="{d}" fill="url(#{gid})" stroke="{stroke}" stroke-width="4" filter="url(#glow)"/>')
    out += glyph(e.get("icon", "check"), cx, y0 + h * .48, 30 * s, "#ffffff")
    return out, h * .5 + 20 * s


def el_cloud(e, cx, cy, s):
    top, left, _, stroke, _ = t(e["tone"])
    gid = f"cl{id(e)}"
    out = (f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
           f'<stop offset="1" stop-color="{left}"/></linearGradient></defs>'
           f'<path d="{cloud_path(cx, cy, 95 * s)}" fill="url(#{gid})" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>')
    if e.get("icon"):
        out += glyph(e["icon"], cx + 5 * s, cy, 24 * s, "#ffffff")
    return out, 70 * s


def el_robot(e, cx, cy, s):
    top, left, _, stroke, glow = t(e["tone"])
    w, h = 150 * s, 115 * s
    x, y = cx - w / 2, cy - h / 2 - 30 * s
    eye = "#e0f2ff" if e["tone"] != "red" else "#ffd1d1"
    out = (f'<rect x="{x - 18 * s}" y="{y + h * .3}" width="{22 * s}" height="{h * .4}" rx="{8 * s}" fill="{left}" stroke="{stroke}" stroke-width="2"/>'
           f'<rect x="{x + w - 4 * s}" y="{y + h * .3}" width="{22 * s}" height="{h * .4}" rx="{8 * s}" fill="{left}" stroke="{stroke}" stroke-width="2"/>'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{38 * s}" fill="#dbe7ff" stroke="{stroke}" stroke-width="3" filter="url(#soft)"/>'
           f'<rect x="{x + 16 * s}" y="{y + 18 * s}" width="{w - 32 * s}" height="{h - 36 * s}" rx="{26 * s}" fill="#0a1430"/>'
           f'<ellipse cx="{cx - 28 * s}" cy="{y + h / 2}" rx="{13 * s}" ry="{10 * s}" fill="{eye}" filter="url(#glow)"/>'
           f'<ellipse cx="{cx + 28 * s}" cy="{y + h / 2}" rx="{13 * s}" ry="{10 * s}" fill="{eye}" filter="url(#glow)"/>'
           f'<path d="M{cx - 55 * s},{y + h + 55 * s} q0,{-50 * s} {55 * s},{-50 * s} q{55 * s},0 {55 * s},{50 * s} z" fill="#c7d7f5" stroke="{stroke}" stroke-width="2"/>'
           f'<circle cx="{cx}" cy="{y + h + 25 * s}" r="{8 * s}" fill="{glow}" filter="url(#glow)"/>')
    return out, h / 2 + 60 * s


def el_laptop(e, cx, cy, s):
    _, left, _, stroke, _ = t(e["tone"])
    w, h = 210 * s, 135 * s
    x, y = cx - w / 2, cy - h - 10 * s
    lines = "".join(
        f'<line x1="{x + 22 * s}" y1="{y + (24 + i * 17) * s}" x2="{x + (22 + random.randint(40, 140)) * s}" y2="{y + (24 + i * 17) * s}" '
        f'stroke="{random.choice([stroke, "#5eead4", "#94a3b8"])}" stroke-width="{4 * s:.1f}" stroke-linecap="round" opacity="0.85"/>'
        for i in range(6))
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{10 * s}" fill="#0a1430" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>'
           + lines +
           f'<polygon points="{pts(x - 25 * s, cy + 20 * s, x + w + 25 * s, cy + 20 * s, x + w, cy - 8 * s, x, cy - 8 * s)}" fill="{left}" stroke="{stroke}" stroke-width="2"/>')
    return out, 45 * s


def el_panel(e, cx, cy, s):
    _, left, _, stroke, _ = t(e["tone"])
    w, h = 230 * s, 150 * s
    x, y = cx - w / 2, cy - h / 2
    dots = "".join(f'<circle cx="{x + (18 + i * 16) * s}" cy="{y + 18 * s}" r="{5 * s}" fill="{c}"/>'
                   for i, c in enumerate(("#f87171", "#fbbf24", "#4ade80")))
    lines = "".join(
        f'<line x1="{x + 22 * s}" y1="{y + (48 + i * 20) * s}" x2="{x + (22 + random.randint(50, 120)) * s}" y2="{y + (48 + i * 20) * s}" '
        f'stroke="{random.choice([stroke, "#94a3b8", "#5eead4"])}" stroke-width="{4.5 * s:.1f}" stroke-linecap="round" opacity="0.85"/>'
        for i in range(5))
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{12 * s}" fill="#0b1633" fill-opacity="0.92" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>'
           + dots + lines)
    if e.get("icon"):
        out += (f'<rect x="{x + w - 70 * s}" y="{y + h - 70 * s}" width="{50 * s}" height="{50 * s}" rx="{8 * s}" fill="{left}"/>'
                + glyph(e["icon"], x + w - 45 * s, y + h - 45 * s, 16 * s, stroke))
    return out, h / 2 + 20 * s


def el_terminal(e, cx, cy, s):
    _, _, _, stroke, _ = t(e["tone"])
    w, h = 240 * s, 150 * s
    x, y = cx - w / 2, cy - h / 2
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{12 * s}" fill="#050a18" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>'
           f'<polyline points="{pts(x + 24 * s, y + 40 * s, x + 44 * s, y + 55 * s, x + 24 * s, y + 70 * s)}" fill="none" stroke="#4ade80" stroke-width="{5 * s:.1f}" stroke-linecap="round"/>'
           f'<line x1="{x + 56 * s}" y1="{y + 72 * s}" x2="{x + 90 * s}" y2="{y + 72 * s}" stroke="#4ade80" stroke-width="{5 * s:.1f}" stroke-linecap="round"/>')
    for i in range(3):
        out += (f'<line x1="{x + 24 * s}" y1="{y + (98 + i * 18) * s}" x2="{x + (24 + random.randint(60, 170)) * s}" y2="{y + (98 + i * 18) * s}" '
                f'stroke="{stroke}" stroke-width="{4 * s:.1f}" stroke-linecap="round" opacity="0.6"/>')
    return out, h / 2 + 20 * s


def el_card(e, cx, cy, s):
    _, left, _, stroke, _ = t(e["tone"])
    w, h = 150 * s, 190 * s
    x, y = cx - w / 2, cy - h / 2
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{16 * s}" fill="#0b1633" fill-opacity="0.9" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>'
           f'<circle cx="{cx}" cy="{y + 70 * s}" r="{38 * s}" fill="{left}"/>'
           + glyph(e.get("icon", "user"), cx, y + 72 * s, 26 * s, "#ffffff") +
           f'<line x1="{x + 30 * s}" y1="{y + 135 * s}" x2="{x + w - 30 * s}" y2="{y + 135 * s}" stroke="{stroke}" stroke-width="{4 * s:.1f}" stroke-linecap="round" opacity="0.7"/>'
           f'<line x1="{x + 45 * s}" y1="{y + 158 * s}" x2="{x + w - 45 * s}" y2="{y + 158 * s}" stroke="#94a3b8" stroke-width="{4 * s:.1f}" stroke-linecap="round" opacity="0.6"/>')
    return out, h / 2 + 20 * s


def _round_icon(kind):
    def draw(e, cx, cy, s):
        top, left, _, stroke, _ = t(e["tone"])
        r = 62 * s
        gid = f"ri{id(e)}"
        out = (f'<defs><radialGradient id="{gid}"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{left}"/></radialGradient></defs>'
               f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid})" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>')
        if kind == "globe":
            out += (f'<g fill="none" stroke="#ffffff" stroke-width="{3 * s:.1f}" opacity="0.9">'
                    f'<circle cx="{cx}" cy="{cy}" r="{r * .6}"/><ellipse cx="{cx}" cy="{cy}" rx="{r * .27}" ry="{r * .6}"/>'
                    f'<line x1="{cx - r * .6}" y1="{cy}" x2="{cx + r * .6}" y2="{cy}"/></g>')
        elif kind == "wheel":
            out = (f'<polygon points="{pts(*sum(([cx + math.cos(-math.pi / 2 + i * 2 * math.pi / 7) * r, cy + math.sin(-math.pi / 2 + i * 2 * math.pi / 7) * r] for i in range(7)), []))}" '
                   f'fill="{top}" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>')
            out += f'<circle cx="{cx}" cy="{cy}" r="{r * .42}" fill="none" stroke="#fff" stroke-width="{5 * s:.1f}"/>'
            out += "".join(
                f'<line x1="{cx}" y1="{cy}" x2="{cx + math.cos(i * math.pi / 4) * r * .62:.1f}" y2="{cy + math.sin(i * math.pi / 4) * r * .62:.1f}" stroke="#fff" stroke-width="{4 * s:.1f}" stroke-linecap="round"/>'
                for i in range(8))
            out += f'<circle cx="{cx}" cy="{cy}" r="{r * .14}" fill="#fff"/>'
        elif kind == "chip":
            out = (f'<rect x="{cx - r * .8}" y="{cy - r * .8}" width="{r * 1.6}" height="{r * 1.6}" rx="{10 * s}" fill="{left}" stroke="{stroke}" stroke-width="3" filter="url(#glow)"/>'
                   f'<rect x="{cx - r * .45}" y="{cy - r * .45}" width="{r * .9}" height="{r * .9}" rx="{6 * s}" fill="{top}"/>')
            for i in range(4):
                o = -r * .55 + i * r * .37
                out += (f'<line x1="{cx + o}" y1="{cy - r * .8}" x2="{cx + o}" y2="{cy - r * 1.05}" stroke="{stroke}" stroke-width="{4 * s:.1f}"/>'
                        f'<line x1="{cx + o}" y1="{cy + r * .8}" x2="{cx + o}" y2="{cy + r * 1.05}" stroke="{stroke}" stroke-width="{4 * s:.1f}"/>'
                        f'<line x1="{cx - r * .8}" y1="{cy + o}" x2="{cx - r * 1.05}" y2="{cy + o}" stroke="{stroke}" stroke-width="{4 * s:.1f}"/>'
                        f'<line x1="{cx + r * .8}" y1="{cy + o}" x2="{cx + r * 1.05}" y2="{cy + o}" stroke="{stroke}" stroke-width="{4 * s:.1f}"/>')
        elif kind == "envelope":
            out += (f'<rect x="{cx - r * .55}" y="{cy - r * .35}" width="{r * 1.1}" height="{r * .7}" rx="{4 * s}" fill="none" stroke="#fff" stroke-width="{3.5 * s:.1f}"/>'
                    f'<polyline points="{pts(cx - r * .55, cy - r * .35, cx, cy + r * .05, cx + r * .55, cy - r * .35)}" fill="none" stroke="#fff" stroke-width="{3.5 * s:.1f}"/>')
        else:
            out += glyph(kind, cx, cy, r * .5, "#ffffff")
        return out, r + 20 * s
    return draw


def el_cluster(e, cx, cy, s):
    """Three containers sitting in a glass enclosure, like a node pool."""
    out = iso_box(cx, cy, 230 * s, 70 * s, e["tone"], glass=True)
    for dx, dy in ((-95, 0), (0, 52), (95, 0), (0, -52)):
        out += iso_box(cx + dx * s, cy + dy * s - 70 * s, 48 * s, 48 * s, e["tone"])
    return out, 120 * s


def el_pipeline(e, cx, cy, s):
    """Row of stage blocks joined by arrows, like a CI/CD run."""
    stroke = t(e["tone"])[3]
    out = ""
    stages = e.get("stages", 4)
    gap = 120 * s
    x0 = cx - gap * (stages - 1) / 2
    for i in range(stages):
        x = x0 + i * gap
        tone = e.get("fail_at") == i and "red" or e["tone"]
        out += iso_box(x, cy, 55 * s, 40 * s, tone)
        if i < stages - 1:
            out += (f'<line x1="{x + 40 * s}" y1="{cy - 20 * s}" x2="{x + gap - 45 * s}" y2="{cy - 20 * s}" stroke="{stroke}" '
                    f'stroke-width="{4 * s:.1f}" marker-end="url(#arrow-{e["tone"]})" filter="url(#glow)"/>')
    return out, 70 * s


ELEMENTS = {
    "server": el_server, "cube": el_cube, "database": el_database, "shield": el_shield,
    "cloud": el_cloud, "robot": el_robot, "laptop": el_laptop, "panel": el_panel,
    "terminal": el_terminal, "card": el_card, "cluster": el_cluster, "pipeline": el_pipeline,
    "user": _round_icon("user"), "lock": _round_icon("lock"), "key": _round_icon("key"),
    "bug": _round_icon("bug"), "gear": _round_icon("gear"), "warning": _round_icon("warn"),
    "branch": _round_icon("branch"), "globe": _round_icon("globe"), "wheel": _round_icon("wheel"),
    "chip": _round_icon("chip"), "envelope": _round_icon("envelope"),
}


def badge(kind: str, cx: float, cy: float) -> str:
    color = {"check": "#22c55e", "x": "#ef4444", "warn": "#f59e0b", "lock": "#3b82f6"}.get(kind, "#22c55e")
    return (f'<circle cx="{cx}" cy="{cy}" r="24" fill="{color}" stroke="#ffffff" stroke-width="3" filter="url(#glow)"/>'
            + glyph(kind, cx, cy, 13, "#ffffff"))


# ---------------------------------------------------------------- scene

def backdrop(accent: str, rng: random.Random) -> str:
    inner, outer = BACKDROPS.get(accent, BACKDROPS["blue"])
    hexes = []
    for _ in range(7):
        x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(80, 190)
        p = [v for i in range(6) for v in (x + r * math.cos(math.pi / 6 + i * math.pi / 3), y + r * math.sin(math.pi / 6 + i * math.pi / 3))]
        hexes.append(f'<polygon points="{pts(*p)}" fill="#ffffff" fill-opacity="0.025" stroke="#8ab4ff" stroke-opacity="0.06" stroke-width="2"/>')
    grid = "".join(
        f'<line x1="{W / 2 + (i - 10) * 160}" y1="{H}" x2="{W / 2 + (i - 10) * 40}" y2="{H * 0.62}" stroke="#6ea8ff" stroke-opacity="0.05" stroke-width="2"/>'
        for i in range(21))
    return (f'<defs><radialGradient id="bg" cx="0.5" cy="0.42" r="0.75"><stop offset="0" stop-color="{inner}"/>'
            f'<stop offset="1" stop-color="{outer}"/></radialGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#bg)"/>' + "".join(hexes) + grid)


def defs() -> str:
    markers = "".join(
        f'<marker id="arrow-{name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{tone[3]}"/></marker>'
        for name, tone in TONES.items())
    return (
        "<defs>"
        '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="soft" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>'
        + markers + "</defs>"
    )


def link(a: dict, b: dict, spec: dict) -> str:
    tone = spec.get("tone", "blue")
    stroke = t(tone)[3]
    dash = ' stroke-dasharray="14 12"' if spec.get("dashed") else ""
    x1, y1, x2, y2 = a["x"], a["y"], b["x"], b["y"]
    # Trim both ends so lines stop short of the objects.
    ra, rb = 95 * a.get("scale", 1), 95 * b.get("scale", 1)
    if spec.get("elbow"):
        d = f"M{x1},{y1 + (ra if y2 > y1 else -ra) * 0.8} V{y2} H{x2 - (rb if x2 > x1 else -rb)}"
    else:
        dist = math.hypot(x2 - x1, y2 - y1) or 1
        ux, uy = (x2 - x1) / dist, (y2 - y1) / dist
        d = f"M{x1 + ux * ra:.1f},{y1 + uy * ra:.1f} L{x2 - ux * rb:.1f},{y2 - uy * rb:.1f}"
    end = "" if spec.get("arrow") is False else f' marker-end="url(#arrow-{tone})"'
    out = (f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="4" stroke-linecap="round"{dash}{end} filter="url(#glow)"/>')
    if spec.get("block"):
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        out += badge("x", mx, my)
    return out


def render(scene: dict) -> str:
    rng = random.Random(json.dumps(scene, sort_keys=True))
    random.seed(rng.random())
    body = [backdrop(scene.get("accent", "blue"), rng)]
    els = {e.get("id", str(i)): e for i, e in enumerate(scene["elements"])}
    for e in els.values():
        e.setdefault("tone", "blue")
        e.setdefault("scale", 1)
    links = [link(els[l["from"]], els[l["to"]], l) for l in scene.get("links", [])]
    body += links  # links sit behind the objects
    # Draw back to front so lower objects overlap higher ones.
    for e in sorted(els.values(), key=lambda e: e["y"]):
        cx, cy, s = e["x"], e["y"], e["scale"]
        if e.get("platform"):
            body.append(platform(cx, cy + 35 * s, 190 * s, e["tone"]))
        draw = ELEMENTS.get(e["type"])
        if not draw:
            raise SystemExit(f"unknown element type {e['type']!r}")
        svg, half = draw(e, cx, cy, s)
        body.append(svg)
        if e.get("badge"):
            body.append(badge(e["badge"], cx + 70 * s, cy - half + 10 * s))
        if e.get("label"):
            body.append(f'<text x="{cx}" y="{cy + 95 * s}" text-anchor="middle" font-family="DejaVu Sans Mono, monospace" '
                        f'font-size="{22 * s:.0f}" fill="{t(e["tone"])[3]}" opacity="0.9">{e["label"]}</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{defs()}{"".join(body)}</svg>'


def bloom(png: Path) -> None:
    """Fake the neon glow: blur the bright parts and screen them back on top."""
    img = Image.open(png).convert("RGB")
    bright = img.point(lambda v: max(0, v - 70) * 2)
    halo = ImageChops.add(bright.filter(ImageFilter.GaussianBlur(28)), bright.filter(ImageFilter.GaussianBlur(9)))
    out = ImageChops.screen(img, halo.point(lambda v: int(v * 0.55)))
    out.save(png, optimize=True)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    scene = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    svg = render(scene)
    png = Path(argv[1])
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(png), output_width=W, output_height=H)
    bloom(png)
    print(f"wrote {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
