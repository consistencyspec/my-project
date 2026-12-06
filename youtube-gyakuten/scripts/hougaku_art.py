"""私大法学部 偏差値20年の回のイラスト(丸みのある線画。線の太さをそろえ、色は少しだけ塗る)。

どれも (d, cx, cy, s) で、(cx, cy) が絵のまん中、s がだいたいの幅。
  .venv/bin/python scripts/hougaku_art.py  -> output/hougaku_story/art_preview.png(一覧)
"""
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import INK, LW, PANEL, SUB, WHITE, line, text  # noqa: E402

GOLD = (232, 190, 92)
BROWN = (150, 100, 60)
BROWN_D = (110, 72, 44)
GRAY = (170, 174, 184)
GRAY_D = (120, 124, 136)
BLUE = (62, 120, 220)
RED = (214, 60, 52)
GREEN = (80, 170, 100)
SKY = (150, 200, 240)
PAPER = (255, 253, 246)


def scales(d, cx, cy, s, tilt=0.0):
    """法の天秤(金色)。tilt>0 で右が下がる。"""
    top = cy - s * 0.42
    base = cy + s * 0.45
    line(d, [(cx, top), (cx, base - s * 0.06)], INK, LW + 2)
    d.polygon([(cx - s * 0.2, base), (cx + s * 0.2, base), (cx + s * 0.1, base - s * 0.08), (cx - s * 0.1, base - s * 0.08)],
              fill=GOLD, outline=INK, width=LW - 2)
    d.ellipse([cx - s * 0.05, top - s * 0.05, cx + s * 0.05, top + s * 0.05], fill=GOLD, outline=INK, width=6)
    a = tilt * 0.35
    dx, dy = math.cos(a) * s * 0.42, math.sin(a) * s * 0.42
    bar = [(cx - dx, top + s * 0.06 - dy), (cx + dx, top + s * 0.06 + dy)]
    line(d, bar, INK, LW)
    for (x, y) in bar:
        py = y + s * 0.3
        line(d, [(x, y), (x - s * 0.13, py)], INK, 5)
        line(d, [(x, y), (x + s * 0.13, py)], INK, 5)
        d.chord([x - s * 0.17, py - s * 0.1, x + s * 0.17, py + s * 0.1], 0, 180, fill=GOLD, outline=INK, width=6)


def gavel(d, cx, cy, s):
    """裁判のハンマー(木づち)と台。"""
    d.rounded_rectangle([cx - s * 0.42, cy + s * 0.22, cx + s * 0.18, cy + s * 0.36], radius=12, fill=BROWN, outline=INK, width=LW)
    a = math.radians(-35)
    hx, hy = cx + s * 0.05, cy - s * 0.12
    # 柄
    ex, ey = hx + math.cos(a) * s * 0.55, hy - math.sin(a) * s * 0.55
    line(d, [(hx, hy), (ex, ey)], INK, LW + 10)
    line(d, [(hx, hy), (ex, ey)], BROWN, LW + 2)
    # 頭
    px, py = math.cos(a + math.pi / 2), -math.sin(a + math.pi / 2)
    w, l = s * 0.12, s * 0.22
    pts = [(hx + px * l + math.cos(a) * w, hy + py * l - math.sin(a) * w), (hx + px * l - math.cos(a) * w, hy + py * l + math.sin(a) * w),
           (hx - px * l - math.cos(a) * w, hy - py * l + math.sin(a) * w), (hx - px * l + math.cos(a) * w, hy - py * l - math.sin(a) * w)]
    d.polygon(pts, fill=BROWN_D, outline=INK, width=LW)


def building(d, cx, cy, s, label="", color=(200, 205, 220), tower=True):
    """大学の校舎(時計台つき)。"""
    w = s
    base = cy + s * 0.35
    d.rectangle([cx - w / 2, base - w * 0.42, cx + w / 2, base], fill=color, outline=INK, width=LW)
    for i in range(5):
        x = cx - w * 0.4 + i * w * 0.2
        for j in range(2):
            y = base - w * 0.34 + j * w * 0.16
            d.rectangle([x - w * 0.05, y, x + w * 0.05, y + w * 0.09], fill=SKY, outline=INK, width=4)
    if tower:
        tw = w * 0.22
        d.rectangle([cx - tw / 2, base - w * 0.78, cx + tw / 2, base - w * 0.42], fill=color, outline=INK, width=LW)
        d.polygon([(cx - tw / 2 - 10, base - w * 0.78), (cx, base - w * 0.95), (cx + tw / 2 + 10, base - w * 0.78)],
                  fill=GRAY_D, outline=INK, width=LW - 2)
        r = tw * 0.32
        ccx, ccy = cx, base - w * 0.62
        d.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], fill=WHITE, outline=INK, width=5)
        line(d, [(ccx, ccy), (ccx, ccy - r * 0.7)], INK, 4)
        line(d, [(ccx, ccy), (ccx + r * 0.5, ccy)], INK, 4)
    if label:
        text(d, (cx, base + s * 0.12), label, int(s * 0.12), INK, anchor="mm")


def exam(d, cx, cy, s, label="入試"):
    """答案用紙と鉛筆。"""
    w, h = s * 0.62, s * 0.82
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=14, fill=PAPER, outline=INK, width=LW)
    text(d, (cx, cy - h * 0.36), label, int(s * 0.1), RED, anchor="mm")
    for i in range(5):
        y = cy - h * 0.2 + i * h * 0.13
        d.rectangle([cx - w * 0.38, y, cx - w * 0.28, y + h * 0.07], outline=INK, width=4)
        line(d, [(cx - w * 0.2, y + h * 0.035), (cx + w * 0.38, y + h * 0.035)], GRAY, 5)
    # 鉛筆
    a = math.radians(50)
    x0, y0 = cx + w * 0.25, cy + h * 0.35
    x1, y1 = x0 + math.cos(a) * s * 0.42, y0 - math.sin(a) * s * 0.42
    line(d, [(x0, y0), (x1, y1)], INK, 30)
    line(d, [(x0, y0), (x1, y1)], GOLD, 20)
    d.ellipse([x0 - 8, y0 - 8, x0 + 8, y0 + 8], fill=INK)


def chart(d, cx, cy, s, values, color=BLUE, label=""):
    """小さな折れ線グラフ(values は 0〜1)。"""
    w, h = s, s * 0.7
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=WHITE, outline=INK, width=LW)
    gx0, gx1, gy0, gy1 = x0 + w * 0.1, x1 - w * 0.08, y0 + h * 0.15, y1 - h * 0.15
    line(d, [(gx0, gy0), (gx0, gy1), (gx1, gy1)], GRAY_D, 5)
    n = len(values)
    pts = [(gx0 + (gx1 - gx0) * i / (n - 1), gy1 - (gy1 - gy0) * v) for i, v in enumerate(values)]
    d.line(pts, fill=color, width=12, joint="curve")
    for x, y in pts:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=color)
    if label:
        text(d, (cx, y0 - s * 0.08), label, int(s * 0.1), INK, anchor="mm")


def crowd(d, cx, cy, s, n=7, color=(240, 128, 40)):
    """人の列(志願者が多い)。"""
    for i in range(n):
        row = i % 2
        x = cx - s * 0.45 + i * s * 0.9 / (n - 1)
        y = cy + (s * 0.08 if row else -s * 0.04)
        r = s * 0.06
        col = color if i == n // 2 else (200, 205, 220)
        d.ellipse([x - r, y - s * 0.2 - r, x + r, y - s * 0.2 + r], fill=WHITE, outline=INK, width=6)
        d.rounded_rectangle([x - r * 1.3, y - s * 0.12, x + r * 1.3, y + s * 0.12], radius=r, fill=col, outline=INK, width=6)


def gate(d, cx, cy, s, label="定員"):
    """せまくなる門(定員が厳しくなる)。"""
    h = s * 0.8
    for sx in (-1, 1):
        x = cx + sx * s * 0.2
        d.rectangle([x - s * 0.08, cy - h / 2, x + s * 0.08, cy + h / 2], fill=GRAY, outline=INK, width=LW)
    d.rectangle([cx - s * 0.36, cy - h / 2 - s * 0.1, cx + s * 0.36, cy - h / 2 + s * 0.02], fill=GRAY_D, outline=INK, width=LW)
    text(d, (cx, cy - h / 2 - s * 0.04), label, int(s * 0.09), WHITE, anchor="mm")
    for sx in (-1, 1):
        x = cx + sx * s * 0.42
        line(d, [(x, cy), (cx + sx * s * 0.08, cy)], RED, 10)
        line(d, [(cx + sx * s * 0.08, cy), (cx + sx * s * 0.14, cy - s * 0.05)], RED, 10)
        line(d, [(cx + sx * s * 0.08, cy), (cx + sx * s * 0.14, cy + s * 0.05)], RED, 10)


def train(d, cx, cy, s):
    """都心へ向かう電車(駅近)。"""
    w, h = s, s * 0.36
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h * 0.3, fill=(235, 238, 245), outline=INK, width=LW)
    d.rectangle([cx - w / 2 + 6, cy + h * 0.1, cx + w / 2 - 6, cy + h * 0.22], fill=RED)
    for i in range(4):
        x = cx - w * 0.38 + i * w * 0.22
        d.rounded_rectangle([x, cy - h * 0.32, x + w * 0.14, cy - h * 0.02], radius=6, fill=SKY, outline=INK, width=4)
    for x in (cx - w * 0.3, cx + w * 0.3):
        d.ellipse([x - h * 0.13, cy + h * 0.42, x + h * 0.13, cy + h * 0.68], fill=INK)
    line(d, [(cx - w * 0.6, cy + h * 0.7), (cx + w * 0.6, cy + h * 0.7)], GRAY_D, 6)


def badge_card(d, cx, cy, s, top, bottom, color=BLUE):
    """数字を大きく見せるカード(例:合格率 48%→25%)。"""
    w, h = s, s * 0.62
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=24, fill=WHITE, outline=INK, width=LW)
    text(d, (cx, cy - h * 0.22), top, int(s * 0.11), SUB, anchor="mm")
    text(d, (cx, cy + h * 0.12), bottom, int(s * 0.19), color, anchor="mm")


ALL = [scales, gavel, building, exam, crowd, gate, train]


def main():
    from frames import W, H, stage
    im, d = stage()
    for i, f in enumerate(ALL):
        f(d, 240 + (i % 4) * 460, 300 + (i // 4) * 450, 300)
    chart(d, 1620, 750, 300, [0.9, 0.6, 0.4, 0.3, 0.35], label="合格率")
    out = os.path.join(os.path.dirname(__file__), "..", "output", "hougaku_story")
    os.makedirs(out, exist_ok=True)
    im.save(os.path.join(out, "art_preview.png"))
    print(os.path.join(out, "art_preview.png"))


if __name__ == "__main__":
    main()
