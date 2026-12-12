"""ぎっくり腰の回(本編)のサムネイル(1280x720)。答え(温めて、動く)は出さない。

  .venv/bin/python scripts/gikkuri_thumb.py  -> output/thumbnails/gikkuri.png
左に「冷やす？」(青・保冷剤)、右に「温める？」(オレンジ・温熱シート)、まん中に VS と「研究の歴史で決着！」。
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import INK, TRIM, W, WHITE, font, stage, text  # noqa: E402
from gikkuri_story import COLD, HOT, heat_pack, ice_pack  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "thumbnails")
YELLOW = (255, 214, 60)
RED = (230, 50, 45)


def outlined(d, xy, s, size, fill, stroke=INK, sw=10, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)


def thumb():
    im, d = stage()
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    # 左右のパネル
    d.rounded_rectangle([70, 330, 690, 1010], radius=44, fill=(30, 60, 110), outline=COLD, width=14)
    d.rounded_rectangle([W - 690, 330, W - 70, 1010], radius=44, fill=(110, 50, 24), outline=HOT, width=14)
    ice_pack(d, 380, 560, 160)
    heat_pack(d, W - 380, 600, 160)
    outlined(d, (380, 870), "冷やす？", 140, COLD, stroke=WHITE, sw=8)
    outlined(d, (W - 380, 870), "温める？", 140, HOT, stroke=WHITE, sw=8)
    # 上:題名
    text(d, (W / 2, 120), "新常識クロニクル", 54, TRIM, anchor="mm")
    outlined(d, (W / 2, 245), "ぎっくり腰の後、どっち？", 128, WHITE, sw=12)
    # まん中:VS と「研究の歴史で決着」
    outlined(d, (W / 2, 560), "VS", 190, YELLOW, sw=12)
    d.rounded_rectangle([W / 2 - 230, 760, W / 2 + 230, 1000], radius=40, fill=YELLOW, outline=INK, width=8)
    text(d, (W / 2, 830), "研究の歴史で", 62, INK, anchor="mm")
    text(d, (W / 2, 930), "決着！", 84, RED, anchor="mm")
    return im.convert("RGB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "gikkuri.png")
    thumb().resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
