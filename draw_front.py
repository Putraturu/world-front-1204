#!/usr/bin/env python3
"""Deterministic 1024x1024 world-news front page PNG generator (stdlib only)."""

from __future__ import annotations

import os
import struct
import zlib
from pathlib import Path

WIDTH = 1024
HEIGHT = 1024

# 5x7 bitmap font for ASCII 32-126. Each char is 7 rows, 5 bits wide (MSB left).
FONT_5X7 = {
    " ": [0, 0, 0, 0, 0, 0, 0],
    "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
    '"': [0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00],
    "#": [0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A],
    "$": [0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04],
    "%": [0x18, 0x19, 0x02, 0x04, 0x08, 0x13, 0x03],
    "&": [0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D],
    "'": [0x06, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00],
    "(": [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02],
    ")": [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08],
    "*": [0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00],
    "+": [0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00],
    ",": [0x00, 0x00, 0x00, 0x00, 0x06, 0x04, 0x08],
    "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
    ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x06, 0x06],
    "/": [0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
    "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
    ":": [0x00, 0x06, 0x06, 0x00, 0x06, 0x06, 0x00],
    ";": [0x00, 0x06, 0x06, 0x00, 0x06, 0x04, 0x08],
    "<": [0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02],
    "=": [0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00],
    ">": [0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08],
    "?": [0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04],
    "@": [0x0E, 0x11, 0x01, 0x0D, 0x15, 0x15, 0x0E],
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    "C": [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
    "D": [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "G": [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F],
    "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "J": [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    "N": [0x11, 0x11, 0x19, 0x15, 0x13, 0x11, 0x11],
    "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A],
    "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "[": [0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E],
    "\\": [0x10, 0x10, 0x08, 0x04, 0x02, 0x01, 0x01],
    "]": [0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E],
    "^": [0x04, 0x0A, 0x11, 0x00, 0x00, 0x00, 0x00],
    "_": [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F],
    "`": [0x08, 0x04, 0x02, 0x00, 0x00, 0x00, 0x00],
    "a": [0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F],
    "b": [0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x1E],
    "c": [0x00, 0x00, 0x0E, 0x10, 0x10, 0x11, 0x0E],
    "d": [0x01, 0x01, 0x0D, 0x13, 0x11, 0x11, 0x0F],
    "e": [0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E],
    "f": [0x06, 0x09, 0x08, 0x1C, 0x08, 0x08, 0x08],
    "g": [0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E],
    "h": [0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x11],
    "i": [0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E],
    "j": [0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C],
    "k": [0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12],
    "l": [0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "m": [0x00, 0x00, 0x1A, 0x15, 0x15, 0x11, 0x11],
    "n": [0x00, 0x00, 0x16, 0x19, 0x11, 0x11, 0x11],
    "o": [0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E],
    "p": [0x00, 0x00, 0x1E, 0x11, 0x1E, 0x10, 0x10],
    "q": [0x00, 0x00, 0x0D, 0x13, 0x0F, 0x01, 0x01],
    "r": [0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10],
    "s": [0x00, 0x00, 0x0E, 0x10, 0x0E, 0x01, 0x1E],
    "t": [0x08, 0x08, 0x1C, 0x08, 0x08, 0x09, 0x06],
    "u": [0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D],
    "v": [0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "w": [0x00, 0x00, 0x11, 0x11, 0x15, 0x15, 0x0A],
    "x": [0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11],
    "y": [0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E],
    "z": [0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F],
    "{": [0x02, 0x04, 0x04, 0x08, 0x04, 0x04, 0x02],
    "|": [0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "}": [0x08, 0x04, 0x04, 0x02, 0x04, 0x04, 0x08],
    "~": [0x00, 0x08, 0x15, 0x02, 0x00, 0x00, 0x00],
}


class Canvas:
    def __init__(self, width: int, height: int, bg=(245, 242, 235)):
        self.width = width
        self.height = height
        self.pixels = bytearray(width * height * 3)
        r, g, b = bg
        for i in range(0, len(self.pixels), 3):
            self.pixels[i] = r
            self.pixels[i + 1] = g
            self.pixels[i + 2] = b

    def set_pixel(self, x: int, y: int, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i] = color[0]
            self.pixels[i + 1] = color[1]
            self.pixels[i + 2] = color[2]

    def fill_rect(self, x: int, y: int, w: int, h: int, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            row = (yy * self.width + x0) * 3
            for xx in range(x0, x1):
                i = row + (xx - x0) * 3
                self.pixels[i] = r
                self.pixels[i + 1] = g
                self.pixels[i + 2] = b

    def rect_outline(self, x: int, y: int, w: int, h: int, color, thickness=1):
        for t in range(thickness):
            self.hline(x, x + w - 1, y + t, color)
            self.hline(x, x + w - 1, y + h - 1 - t, color)
            self.vline(y, y + h - 1, x + t, color)
            self.vline(y, y + h - 1, x + w - 1 - t, color)

    def hline(self, x0: int, x1: int, y: int, color):
        if y < 0 or y >= self.height:
            return
        if x0 > x1:
            x0, x1 = x1, x0
        x0 = max(0, x0)
        x1 = min(self.width - 1, x1)
        r, g, b = color
        row = y * self.width * 3
        for x in range(x0, x1 + 1):
            i = row + x * 3
            self.pixels[i] = r
            self.pixels[i + 1] = g
            self.pixels[i + 2] = b

    def vline(self, y0: int, y1: int, x: int, color):
        if x < 0 or x >= self.width:
            return
        if y0 > y1:
            y0, y1 = y1, y0
        y0 = max(0, y0)
        y1 = min(self.height - 1, y1)
        for y in range(y0, y1 + 1):
            self.set_pixel(x, y, color)

    def draw_char(self, ch: str, x: int, y: int, color, scale=1):
        glyph = FONT_5X7.get(ch, FONT_5X7["?"])
        for ry, rowbits in enumerate(glyph):
            for cx in range(5):
                if rowbits & (1 << (4 - cx)):
                    if scale == 1:
                        self.set_pixel(x + cx, y + ry, color)
                    else:
                        self.fill_rect(x + cx * scale, y + ry * scale, scale, scale, color)

    def draw_text(self, text: str, x: int, y: int, color, scale=1, spacing=1):
        cx = x
        advance = (5 * scale) + spacing
        for ch in text:
            self.draw_char(ch, cx, y, color, scale)
            cx += advance

    def text_width(self, text: str, scale=1, spacing=1) -> int:
        if not text:
            return 0
        advance = (5 * scale) + spacing
        return len(text) * advance - spacing


def wrap_text(text: str, max_chars: int):
    words = text.split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def draw_icon(canvas: Canvas, kind: str, x: int, y: int, size: int, color):
    # simple deterministic icons
    if kind == "alert":
        canvas.fill_rect(x + size // 2 - 2, y + 4, 4, size - 14, color)
        canvas.fill_rect(x + size // 2 - 2, y + size - 8, 4, 4, color)
        # triangle outline
        for i in range(size // 2):
            yy = y + 2 + i
            canvas.hline(x + size // 2 - i, x + size // 2 + i, yy, color)
        # hollow-ish by overpainting inside
        inner = (230, 230, 225)
        for i in range(size // 2 - 3):
            yy = y + 5 + i
            if yy < y + size - 4:
                canvas.hline(x + size // 2 - i, x + size // 2 + i, yy, inner)
        canvas.fill_rect(x + size // 2 - 2, y + 8, 4, size - 20, color)
        canvas.fill_rect(x + size // 2 - 2, y + size - 10, 4, 4, color)
    elif kind == "ship":
        canvas.fill_rect(x + 4, y + size - 14, size - 8, 8, color)
        for i in range(10):
            canvas.hline(x + 4 + i, x + size - 5 - i, y + size - 6 + i // 2, color)
        canvas.fill_rect(x + size // 2 - 2, y + 6, 4, size - 20, color)
        canvas.fill_rect(x + size // 2 + 2, y + 10, 10, 12, color)
    elif kind == "shield":
        for yy in range(size - 6):
            w = min(yy + 4, size // 2)
            canvas.hline(x + size // 2 - w, x + size // 2 + w, y + 2 + yy, color)
        for yy in range(size - 10):
            w = min(yy + 2, size // 2 - 3)
            canvas.hline(x + size // 2 - w, x + size // 2 + w, y + 4 + yy, (245, 242, 235))
        canvas.fill_rect(x + size // 2 - 2, y + 8, 4, 16, color)
        canvas.fill_rect(x + size // 2 - 8, y + 14, 16, 4, color)
    elif kind == "capitol":
        canvas.fill_rect(x + 4, y + size - 10, size - 8, 6, color)
        for i in range(4):
            canvas.fill_rect(x + 8 + i * 10, y + 18, 5, size - 30, color)
        for i in range(size // 2):
            canvas.hline(x + size // 2 - i, x + size // 2 + i, y + 4 + i // 2, color)
    elif kind == "globe":
        cx, cy, r = x + size // 2, y + size // 2, size // 2 - 4
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                if xx * xx + yy * yy <= r * r:
                    canvas.set_pixel(cx + xx, cy + yy, color)
        for yy in range(-r + 2, r - 1):
            for xx in range(-r + 2, r - 1):
                if xx * xx + yy * yy <= (r - 2) * (r - 2):
                    canvas.set_pixel(cx + xx, cy + yy, (245, 242, 235))
        canvas.hline(cx - r, cx + r, cy, color)
        canvas.vline(cy - r, cy + r, cx, color)
    elif kind == "leaf":
        cx, cy, r = x + size // 2, y + size // 2, size // 2 - 4
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                if xx * xx + yy * yy <= r * r and yy >= -xx // 2 - 2:
                    canvas.set_pixel(cx + xx, cy + yy, color)
        canvas.hline(x + 8, x + size - 8, y + size - 10, (245, 242, 235))
    elif kind == "chart":
        canvas.rect_outline(x + 4, y + 4, size - 8, size - 8, color, 2)
        bars = [12, 20, 10, 24, 16]
        for i, bh in enumerate(bars):
            bx = x + 8 + i * 7
            canvas.fill_rect(bx, y + size - 8 - bh, 5, bh, color)
    else:
        canvas.rect_outline(x + 4, y + 4, size - 8, size - 8, color, 2)


STORIES = [
    {
        "tag": "UKRAINE (LIVE)",
        "icon": "alert",
        "color": (166, 44, 44),
        "headline": "Russian strikes kill 10 in Kyiv; day of mourning declared",
        "lines": [
            "Overnight drone/missile attacks hit Kyiv; Oasis mall struck earlier.",
            "Russia summoned UK/France envoys; Rubio: Moscow not serious on peace.",
        ],
    },
    {
        "tag": "IRAN / HORMUZ (LIVE)",
        "icon": "ship",
        "color": (28, 78, 128),
        "headline": "Naval mines hit tankers leaving Strait of Hormuz",
        "lines": [
            "UN: 150+ commercial vessels attacked in Middle East this year.",
            "Saudi coalition intercepted Houthi missile over Riyadh; US blockade holds.",
        ],
    },
    {
        "tag": "GAZA",
        "icon": "shield",
        "color": (78, 88, 52),
        "headline": "500-strong stabilization force could deploy in 60 days",
        "lines": [
            "US Maj Gen Jeffers outlines initial International Stabilization Force.",
            "Board of Peace criticizes Hamas over civilian exploitation in storms.",
        ],
    },
    {
        "tag": "USA",
        "icon": "capitol",
        "color": (62, 54, 112),
        "headline": "Congress passes funding extension through Dec 11",
        "lines": [
            "Bipartisan CR averts immediate shutdown; House recessed early.",
            "Recount confirms Democrat Jake Johnson flipped Minnesota 1st District.",
        ],
    },
    {
        "tag": "LATIN AMERICA",
        "icon": "globe",
        "color": (150, 92, 28),
        "headline": "Lula and Milei share hall at Mercosur summit",
        "lines": [
            "Leaders meet amid growing doubts over the EU-Mercosur trade deal.",
            "Summit tests regional unity as negotiations face political headwinds.",
        ],
    },
    {
        "tag": "CLIMATE",
        "icon": "leaf",
        "color": (34, 110, 72),
        "headline": "November 2026 first month > +2C above pre-industrial",
        "lines": [
            "Study: climate change made record-breaking El Nino six times more likely.",
            "UN states fund climate reports but fail to agree on a timetable.",
        ],
    },
    {
        "tag": "MARKETS",
        "icon": "chart",
        "color": (120, 48, 88),
        "headline": "Bitcoin tumbles 8-14% on quantum security alert",
        "lines": [
            "BTC -8-14%: quantum/encryption security alert triggers selloff.",
            "DOW: ended 7-day win streak  |  WTI crude: -3% overnight.",
            "ASIA: stocks posted modest gains despite crypto-led risk-off.",
        ],
    },
]

STATS = [
    {"value": "10+", "caption": "killed in Kyiv overnight"},
    {"value": "150+", "caption": "vessels attacked in 2026"},
    {"value": "500", "caption": "troops to Gaza in 60 days"},
    {"value": "8-14%", "caption": "Bitcoin drop overnight"},
]


def draw_story(canvas: Canvas, story: dict, x: int, y: int, w: int, h: int):
    tag_color = story["color"]
    canvas.fill_rect(x, y, w, h, (250, 248, 242))
    canvas.rect_outline(x, y, w, h, (70, 70, 70), 2)
    canvas.fill_rect(x, y, w, 28, tag_color)
    canvas.draw_text(story["tag"], x + 10, y + 7, (255, 255, 255), scale=2, spacing=1)

    icon_size = 44
    icon_x = x + w - icon_size - 10
    icon_y = y + 36
    draw_icon(canvas, story["icon"], icon_x, icon_y, icon_size, tag_color)

    # Reserve top-right icon zone: text must not enter it.
    headline_x = x + 12
    headline_y = y + 38
    text_right_limit = icon_x - 12
    max_head_px = text_right_limit - headline_x
    head_scale = 2
    max_head_chars = max(10, max_head_px // ((5 * head_scale) + 1))
    head_lines = wrap_text(story["headline"], max_head_chars)
    # If wrapping still too tall near icon, shrink scale.
    if len(head_lines) > 3:
        head_scale = 1
        max_head_chars = max(10, max_head_px // ((5 * head_scale) + 1))
        head_lines = wrap_text(story["headline"], max_head_chars)
    head_lines = head_lines[:3]
    head_line_h = 7 * head_scale + 4
    for i, hl in enumerate(head_lines):
        canvas.draw_text(hl, headline_x, headline_y + i * head_line_h, (20, 20, 20), scale=head_scale, spacing=1)

    body_y = headline_y + len(head_lines) * head_line_h + 6
    # Keep body clear of icon while beside it.
    icon_bottom = icon_y + icon_size + 6
    full_body_chars = max(10, (w - 24) // 6)
    narrow_body_chars = max(10, (text_right_limit - headline_x) // 6)
    line_y = body_y
    for ln in story["lines"]:
        for wrapped in wrap_text(ln, full_body_chars):
            if line_y <= y + h - 14:
                use_narrow = line_y < icon_bottom
                chars = narrow_body_chars if use_narrow else full_body_chars
                # Rewrap if this specific line is beside icon and too wide.
                for seg in wrap_text(wrapped, chars):
                    if line_y <= y + h - 14:
                        canvas.draw_text(seg, x + 12, line_y, (40, 40, 40), scale=1, spacing=1)
                        line_y += 12


def draw_stats_strip(canvas: Canvas, x: int, y: int, w: int, h: int):
    canvas.fill_rect(x, y, w, h, (232, 228, 218))
    canvas.rect_outline(x, y, w, h, (70, 70, 70), 2)
    canvas.fill_rect(x, y, w, 30, (24, 32, 48))
    canvas.draw_text("THE DAY IN NUMBERS", x + 12, y + 8, (245, 245, 240), scale=2, spacing=1)

    gap = 12
    box_w = (w - 24 - gap * 3) // 4
    box_h = h - 46
    box_y = y + 38
    for i, stat in enumerate(STATS):
        bx = x + 12 + i * (box_w + gap)
        canvas.fill_rect(bx, box_y, box_w, box_h, (250, 248, 242))
        canvas.rect_outline(bx, box_y, box_w, box_h, (120, 120, 120), 1)
        val = stat["value"]
        cap = stat["caption"]
        v_scale = 3 if len(val) <= 4 else 2
        v_spacing = 0 if v_scale >= 3 else 1
        vw = canvas.text_width(val, scale=v_scale, spacing=v_spacing)
        vx = bx + max(8, (box_w - vw) // 2)
        canvas.draw_text(val, vx, box_y + 10, (150, 30, 30), scale=v_scale, spacing=v_spacing)
        cap_lines = wrap_text(cap, max(8, (box_w - 16) // 6))[:2]
        cy = box_y + 44
        for cl in cap_lines:
            cw = canvas.text_width(cl, scale=1, spacing=1)
            cx = bx + max(8, (box_w - cw) // 2)
            canvas.draw_text(cl, cx, cy, (35, 35, 35), scale=1, spacing=1)
            cy += 12


def render() -> bytes:
    canvas = Canvas(WIDTH, HEIGHT, bg=(242, 239, 231))

    # Masthead
    canvas.fill_rect(0, 0, WIDTH, 120, (24, 32, 48))
    canvas.fill_rect(0, 120, WIDTH, 6, (176, 40, 40))
    canvas.draw_text("WORLD FRONT", 40, 22, (245, 245, 240), scale=5, spacing=2)
    canvas.draw_text("Friday 4 December 2026", 42, 78, (220, 220, 210), scale=2, spacing=1)
    canvas.draw_text("Verified global briefing - deterministic edition", 420, 82, (190, 200, 210), scale=1, spacing=1)

    # thin rules
    canvas.hline(0, WIDTH - 1, 126, (40, 40, 40))
    canvas.hline(0, WIDTH - 1, 127, (40, 40, 40))

    # Layout: 7 stories + stats strip + footer, filling page height.
    margin = 20
    gap = 12
    top = 140
    col_w = (WIDTH - margin * 2 - gap) // 2
    stats_h = 118
    footer_top = HEIGHT - 52
    stats_gap = 24
    stats_y = footer_top - stats_h - stats_gap
    available = stats_y - top - gap * 3
    story_h = available // 4
    positions = [
        (margin, top, col_w, story_h),
        (margin + col_w + gap, top, col_w, story_h),
        (margin, top + (story_h + gap), col_w, story_h),
        (margin + col_w + gap, top + (story_h + gap), col_w, story_h),
        (margin, top + (story_h + gap) * 2, col_w, story_h),
        (margin + col_w + gap, top + (story_h + gap) * 2, col_w, story_h),
        (margin, top + (story_h + gap) * 3, WIDTH - margin * 2, story_h),
    ]

    for story, (x, y, w, h) in zip(STORIES, positions):
        draw_story(canvas, story, x, y, w, h)

    draw_stats_strip(canvas, margin, stats_y, WIDTH - margin * 2, stats_h)

    canvas.hline(0, WIDTH - 1, footer_top, (90, 90, 90))
    canvas.draw_text("Friday 4 December 2026 - World Front", 24, footer_top + 6, (45, 45, 45), scale=1, spacing=1)
    canvas.fill_rect(0, footer_top + 20, WIDTH, 32, (24, 32, 48))
    canvas.draw_text("Sources: live reporting & verified briefs | Fixed data | Stdlib PNG", 24, footer_top + 30, (220, 220, 215), scale=1, spacing=1)

    return encode_png(canvas.width, canvas.height, canvas.pixels)


def encode_png(width: int, height: int, rgb_pixels: bytes) -> bytes:
    # PNG with no ancillary timestamp chunks; deterministic.
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    row_bytes = width * 3
    for y in range(height):
        raw.append(0)  # filter type 0
        start = y * row_bytes
        raw.extend(rgb_pixels[start : start + row_bytes])
    compressed = zlib.compress(bytes(raw), level=9)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(chunk(b"IHDR", ihdr))
    png.extend(chunk(b"IDAT", compressed))
    png.extend(chunk(b"IEND", b""))
    return bytes(png)


def main(output_dir: str | None = None) -> str:
    out_dir = Path(output_dir or os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.png"
    data = render()
    out_path.write_bytes(data)
    return str(out_path)


if __name__ == "__main__":
    path = main()
    print(path)
