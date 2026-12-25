"""Construct bounded libass timelines for FFmpeg, with no shell or frame files."""

import math
import re
import textwrap

from backend.contracts import Problem
from pipeline import media

SIZES = {"16:9": (854, 480), "1:1": (480, 480), "9:16": (480, 854)}
INK, MUTED, PANEL = "F3F6FF", "95B1CA", "243650"
ACCENTS = ("58E1C3", "F9AF73", "B6ABFF", "81D2FF")


def literal(text):
    clean = " ".join(re.sub(r"[\\{}\x00-\x1f]", " ", text).split())
    if not clean:
        raise Problem("Enter a visible title or label")
    return clean


def stamp(ms):
    cs = (ms + 9) // 10
    return f"0:{cs // 6000:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def color(rgb):
    return "&H" + rgb[4:] + rgb[2:4] + rgb[:2] + "&"


def fit(text, width, height, size):
    clean = literal(text)
    for font in range(size, 13, -1):
        lines = textwrap.wrap(clean, max(1, int(width / (font * 0.80))))
        if len(lines) * font * 1.18 <= height:
            return font, lines
    raise Problem("Split this heading into shorter scenes for readability")


def timeline(layer, sid, ratio):
    width, height = SIZES[ratio]
    ms, style = layer["end_ms"], layer["kind"]
    accent = ACCENTS[(sid - 1) % len(ACCENTS)]
    pad = round(width * 0.08)
    span = width - 2 * pad
    lines = [
        f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Body,DejaVu Sans,28,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    ]

    def add(tags, value, tint, start=0, level=1):
        lines.append(
            f"Dialogue: {level},{stamp(start)},{stamp(ms)},Body,,0,0,0,,"
            + r"{\1c"
            + color(tint)
            + tags
            + "}"
            + value
        )

    def bar(x, y, w, h, tint, start=0, grow=0):
        if w <= 0:
            return
        tags = rf"\an7\pos({x},{y})\p1"
        if grow:
            tags += rf"\fscx0\t(0,{grow},0.75,\fscx100)"
        add(tags, f"m 0 0 l {w} 0 {w} {h} 0 {h}", tint, start, 0)

    def label(x, y, text, size, tint, start=0, anchor=4):
        fade = min(ms // 6, 220)
        add(
            rf"\an{anchor}\pos({x},{y})\fs{size}\fad({fade},0)",
            literal(text),
            tint,
            start,
        )

    top = int(height * 0.115)
    bar(pad, top - 7, 14, 14, accent)
    label(pad + 26, top, f"{sid:02}", 19, MUTED)
    bar(pad + 66, top - 1, span - 66, 2, PANEL)
    bar(pad + 66, top - 1, span - 66, 2, accent, grow=ms)
    compact = style in ("steps", "chart")
    center = int(height * (0.25 if compact else 0.46))
    font, heading = fit(
        layer["text"], span, height * (0.16 if compact else 0.46), 34 if compact else 58
    )
    for i, line in enumerate(heading):
        x = width // 2
        y = round(center + (i - (len(heading) - 1) / 2) * font * 1.13)
        delay = round(i * min(115, ms / (len(heading) * 4)))
        entry = min(520, ms // 3)
        anim = layer["animation"]
        dx = -18 if anim == "pan" else 0
        dy = 22 if style == "kinetic" else 0
        tags = rf"\an5\b1\fs{font}\fad({entry // 2},0)\move({x + dx},{y + dy},{x},{y},0,{entry})"
        if anim == "zoom":
            tags += rf"\fscx90\fscy90\t(0,{ms - delay},\fscx100\fscy100)"
        add(tags, line, INK, delay)
    if compact:
        rows = layer["bars"] if style == "chart" else layer["steps"]
        maximum = max((item["value"] for item in layer["bars"]), default=1) or 1
        gap = min(72, int(height * 0.46 / len(rows)))
        for i, item in enumerate(rows):
            start = int(ms * (0.10 + i * 0.32 / len(rows)))
            y = int(height * 0.35) + i * gap + gap // 3
            if style == "chart":
                label(pad, y, item["label"], 18, INK, start)
                label(
                    width - pad,
                    y,
                    f"{item['value']:.2f}".rstrip("0").rstrip("."),
                    18,
                    accent,
                    start,
                    6,
                )
                bar(pad, y + 14, span, 7, PANEL, start)
                bar(
                    pad,
                    y + 14,
                    round(span * item["value"] / maximum),
                    7,
                    accent,
                    start,
                    min(ms // 3, 700),
                )
            else:
                label(pad, y, f"{i + 1:02}", 20, accent, start)
                label(
                    pad + 46, y, item, min(24, int((span - 46) / len(item))), INK, start
                )
    else:
        y = int(height * 0.766)
        bar(pad, y, span, 2, PANEL)
        for i in range(5):
            x = round(pad + i * (span - 10) / 4)
            bar(x, y - 4, 10, 10, accent, i * ms // 6)
    return "\n".join(lines) + "\n"


def render(payload, sid, ratio, dest):
    if not media.supports("ass"):
        raise Problem("Track A needs an FFmpeg build with the ass filter", 503)
    layer = payload["layers"][0]
    width, height = SIZES[ratio]
    frames = math.ceil(layer["end_ms"] * 24 / 1000)
    (dest.parent / "motion.ass").write_text(
        timeline(layer, sid, ratio), encoding="utf-8"
    )
    media.ff(
        "-f",
        "lavfi",
        "-i",
        f"color=c=0x0D192C:s={width}x{height}:r=24",
        "-vf",
        "ass=motion.ass",
        "-frames:v",
        str(frames),
        "-an",
        "-c:v",
        "mpeg4",
        "-q:v",
        "2",
        "-threads",
        "1",
        dest.name,
        cwd=dest.parent,
    )
    return {
        "layout": layer["kind"],
        "frames": frames,
        "size": [width, height],
        "fps": 24,
    }
