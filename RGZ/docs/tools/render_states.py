#!/usr/bin/env python3
"""Рендер UML-диаграммы состояний «Заявление абитуриента».

Источник модели — ../state_diagram.dot (graphviz). Компоновку и все
элементы рисует dot; четыре подписи переходов, которые dot автоматически
ставит поверх рёбер/петель, в базовом рендере «закрашиваются» белым
(компоновка при этом не меняется) и дорисовываются PIL в выверенных
позициях с белой обводкой вокруг глифов.

Запуск:  ../.venv/bin/python render_states.py
Выход:   ../state_diagram.png (~1600x1100)
"""
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DOT = HERE.parent / "state_diagram.dot"
PNG = HERE.parent / "state_diagram.png"
DPI = 85

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
BLACK = (20, 20, 20)
GRAY = (90, 90, 90)

# Подписи, которые дорисовываем поверх: маркер строки ребра в .dot,
# якорный узел и смещение центра подписи от узла (в пунктах, y вверх).
# Каждая строка — список сегментов (текст, mono?, размер_pt, цвет).
RELOCATED = [
    {
        "marker": "set_committee_decision",
        "anchor": "under_review",
        "offset": (-144, 91),
        "lines": [
            [("set_committee_decision", True, 10, BLACK)],
            [("решение записано", False, 10, BLACK)],
            [("(committee)", False, 8, GRAY)],
        ],
    },
    {
        "marker": "score_achievements",
        "anchor": "under_review",
        "offset": (-144, 161),
        "lines": [
            [("score_achievements", True, 10, BLACK)],
            [("(system)", False, 8, GRAY)],
        ],
    },
    {
        "marker": "reject</FONT> [решение задано",
        "anchor": "rejected",
        "offset": (-134, -56),
        "lines": [
            [("reject", True, 10, BLACK), (" [решение задано,", False, 10, BLACK)],
            [("achievements_score задан,", False, 10, BLACK)],
            [("(решение=rejected", False, 10, BLACK)],
            [("ИЛИ сумма<75)]", False, 10, BLACK)],
            [("(system)", False, 8, GRAY)],
        ],
    },
    {
        "marker": "close_by_deadline</FONT> [30 дней прошло]",
        "anchor": "rework",
        "offset": (-124, -101),
        "lines": [
            [("close_by_deadline", True, 10, BLACK), (" [30 дней прошло]", False, 10, BLACK)],
            [("(system)", False, 8, GRAY)],
        ],
    },
]


def run(args, stdin=None):
    p = subprocess.run(args, input=stdin, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"dot failed: {p.stderr}")
    return p.stdout


def blank_label(src: str, marker: str) -> str:
    """Покрасить метку ребра с маркером в белый цвет (метрики те же)."""
    lines = src.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if marker in line and "label=<" in line:
            s = line.index("label=<") + len("label=<")
            j = line.rindex(">]")
            inner = line[s:j].replace('COLOR="gray30"', 'COLOR="#ffffff"')
            lines[i] = (
                line[:s]
                + '<FONT COLOR="#ffffff">'
                + inner
                + "</FONT>"
                + line[j:]
            )
            return "".join(lines)
    sys.exit(f"marker not found in dot source: {marker}")


def parse_layout(dot_src: str):
    out = run(["dot", "-Tdot"], stdin=dot_src)
    bb = re.search(r'bb="0,0,([0-9.]+),([0-9.]+)"', out)
    nodes = {}
    blocks, cur = [], None
    for line in out.splitlines():
        if re.match(r'^\s+[a-zA-Z_]+(\s*->\s*[a-zA-Z_]+)?\s*\[', line):
            if cur:
                blocks.append(cur)
            if line.rstrip().endswith("];"):
                blocks.append(line)
                cur = None
            else:
                cur = line
        elif cur is not None:
            cur += "\n" + line
            if line.rstrip().endswith("];"):
                blocks.append(cur)
                cur = None
    for b in blocks:
        m = re.match(r'^\s+([a-z_]+)\s*\[', b)
        if m and "pos=" in b:
            p = re.search(r'pos="([0-9.]+),([0-9.]+)"', b)
            if p:
                nodes[m.group(1)] = (float(p.group(1)), float(p.group(2)))
    return float(bb.group(1)), float(bb.group(2)), nodes


def draw_label(draw, cx, cy, lines, scale):
    fonts = {}
    def font(mono, pt):
        key = (mono, pt)
        if key not in fonts:
            fonts[key] = ImageFont.truetype(FONT_MONO if mono else FONT_SANS,
                                            max(9, round(pt * scale)))
        return fonts[key]

    leadings, widths = [], []
    for line in lines:
        lead = max(round(seg[2] * scale * 1.35) for seg in line)
        w = sum(draw.textlength(seg[0], font=font(seg[1], seg[2])) for seg in line)
        leadings.append(lead)
        widths.append(w)

    total_h = sum(leadings)
    y = cy - total_h / 2
    for line, lead, w in zip(lines, leadings, widths):
        x = cx - w / 2
        for text, mono, pt, color in line:
            f = font(mono, pt)
            draw.text((x, y), text, font=f, fill=color,
                      stroke_width=2, stroke_fill="white")
            x += draw.textlength(text, font=f)
        y += lead


def main():
    src = DOT.read_text(encoding="utf-8")

    blanked = src
    for item in RELOCATED:
        blanked = blank_label(blanked, item["marker"])

    w_pt, h_pt, nodes = parse_layout(src)
    run(["dot", f"-Gdpi={DPI}", "-Tpng", "-o", str(PNG)], stdin=blanked)

    im = Image.open(PNG).convert("RGB")
    draw = ImageDraw.Draw(im)
    scale = DPI / 72.0
    for item in RELOCATED:
        ax, ay = nodes[item["anchor"]]
        ox, oy = item["offset"]
        cx = (ax + ox) * scale
        cy = (h_pt - (ay + oy)) * scale  # y вверх -> y вниз
        draw_label(draw, cx, cy, item["lines"], scale)

    im.save(PNG)
    print(f"{PNG} {im.width}x{im.height}")


if __name__ == "__main__":
    main()
