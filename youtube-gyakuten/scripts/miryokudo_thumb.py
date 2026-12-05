"""魅力度ランキングの回のサムネイル(1280x720)。「4位〜10位だけ」というマニアックさを前に出す。

  .venv/bin/python scripts/miryokudo_thumb.py  -> output/thumbnails/miryokudo.png
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import INK, TRIM, W, WHITE, font, stage, text  # noqa: E402
import miryokudo_story as m  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "thumbnails")
YELLOW = (255, 214, 60)
RED = (220, 50, 50)


def outlined(d, xy, s, size, fill, stroke=INK, sw=10, anchor="la"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)


def podium_gray(d, cx, base):
    for dx, h, no, name in ((-150, 150, "2", "京都"), (0, 220, "1", "北海道"), (150, 110, "3", "沖縄")):
        d.rounded_rectangle([cx + dx - 66, base - h, cx + dx + 66, base], radius=12, fill=(120, 126, 140))
        text(d, (cx + dx, base - h + 42), no, 56, (80, 86, 100), anchor="mm")
        text(d, (cx + dx, base - h - 34), name, 40, (150, 156, 170), anchor="mm")


def thumb():
    """情報をしぼる:題名・大きな「4位〜10位だけ」・マニアック回・1〜3位は除外 の4つだけ。"""
    im, d = stage()
    outlined(d, (110, 190), "都道府県の魅力度ランキング推移", 96, WHITE, sw=8, anchor="lm")
    outlined(d, (110, 310), "作ってみた", 96, WHITE, sw=8, anchor="lm")
    d.rounded_rectangle([1400, 260, 1810, 360], radius=50, fill=YELLOW)
    text(d, (1605, 310), "マニアック回", 60, INK, anchor="mm")
    # まん中:とにかく大きく
    outlined(d, (830, 610), "4位〜10位", 280, YELLOW, sw=18, anchor="mm")
    cx, cy = 1690, 600
    d.rounded_rectangle([cx - 135, cy - 95, cx + 135, cy + 95], radius=30, fill=RED, outline=WHITE, width=10)
    text(d, (cx, cy), "だけ", 124, WHITE, anchor="mm")
    # 下:1〜3位は除外
    d.rounded_rectangle([W / 2 - 300, 840, W / 2 + 300, 960], radius=24, fill=(70, 76, 92))
    text(d, (W / 2, 900), "1〜3位は除外", 76, WHITE, anchor="mm")
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "miryokudo.png")
    thumb().resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
