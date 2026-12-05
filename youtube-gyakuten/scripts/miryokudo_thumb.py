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
    im, d = stage()
    # 上:シリーズ名と題名
    text(d, (110, 110), "新常識クロニクル", 52, TRIM, anchor="lm")
    outlined(d, (110, 215), "都道府県の魅力度ランキング推移", 92, WHITE, sw=8, anchor="lm")
    outlined(d, (110, 330), "作ってみた", 92, WHITE, sw=8, anchor="lm")
    # まん中左:大きく「4位〜10位」
    outlined(d, (90, 560), "4位〜10位", 250, YELLOW, sw=16, anchor="lm")
    # 「だけ」のハンコ
    cx, cy = 1190, 385
    d.rounded_rectangle([cx - 120, cy - 78, cx + 120, cy + 78], radius=24, fill=RED, outline=WHITE, width=8)
    text(d, (cx, cy), "だけ", 104, WHITE, anchor="mm")
    # 下:7つの席(地方の色)
    y = 790
    for i, p in enumerate(m.BOARD[2026]):
        x = 120 + i * 156
        d.rounded_rectangle([x, y - 62, x + 138, y + 62], radius=20, fill=m.rc(p))
        text(d, (x + 69, y - 22), f"{4 + i}位", 36, WHITE, anchor="mm")
        text(d, (x + 69, y + 26), p, 40 if len(p) < 3 else 34, WHITE, anchor="mm")
    outlined(d, (120, 935), "18年分の入れ替わりを全部追いかけた", 54, WHITE, sw=6, anchor="lm")
    # 右:1〜3位は灰色で「見ません」
    podium_gray(d, 1590, 760)
    cx, cy = 1590, 830
    d.rounded_rectangle([cx - 210, cy - 58, cx + 210, cy + 58], radius=20, fill=RED, outline=WHITE, width=7)
    text(d, (cx, cy), "1〜3位は除外", 58, WHITE, anchor="mm")
    text(d, (1590, 925), "※ほぼ動かないので", 36, (200, 204, 214), heavy=False, anchor="mm")
    # 右上:マニアック
    d.rounded_rectangle([1430, 330, 1830, 420], radius=45, fill=YELLOW)
    text(d, (1630, 375), "マニアック回", 54, INK, anchor="mm")
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "miryokudo.png")
    thumb().resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
