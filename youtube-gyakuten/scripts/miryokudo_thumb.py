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


def sword(d, x0, y0, x1, y1):
    """刀(つば・柄つき)。(x0,y0)=切っ先、(x1,y1)=柄の端。"""
    import math
    ang = math.atan2(y1 - y0, x1 - x0)
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    L = math.hypot(x1 - x0, y1 - y0)
    hx, hy = x0 + ux * L * 0.72, y0 + uy * L * 0.72   # つばの位置
    w = 22
    d.polygon([(x0, y0), (hx + px * w, hy + py * w), (hx - px * w, hy - py * w)], fill=(220, 226, 236), outline=INK)
    d.line([(hx + px * 60, hy + py * 60), (hx - px * 60, hy - py * 60)], fill=(240, 190, 60), width=26)
    d.line([(hx + ux * 14, hy + uy * 14), (x1, y1)], fill=(110, 40, 40), width=34)


def thumb():
    """「4位〜10位の魅力度戦争」だけを大きく。"""
    im, d = stage()
    # 戦いの背景:まん中を赤く光らせる
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for r in range(620, 0, -20):
        a = int(110 * (1 - r / 620))
        g.ellipse([W / 2 - r * 1.6, 650 - r, W / 2 + r * 1.6, 650 + r], fill=(230, 60, 30, a))
    im.paste(glow, (0, 0), glow)
    d = ImageDraw.Draw(im)
    sword(d, 520, 330, 1420, 980)
    sword(d, 1400, 330, 500, 980)
    text(d, (W / 2, 140), "都道府県魅力度ランキング 18年", 64, WHITE, anchor="mm")
    outlined(d, (W / 2, 320), "4位〜10位の", 170, YELLOW, sw=14, anchor="mm")
    outlined(d, (W / 2, 640), "魅力度戦争", 300, (255, 80, 50), stroke=WHITE, sw=14, anchor="mm")
    d.text((W / 2, 640), "魅力度戦争", font=font(300), fill=(235, 50, 40), anchor="mm", stroke_width=5, stroke_fill=INK)
    d.rounded_rectangle([W / 2 - 220, 860, W / 2 + 220, 960], radius=50, fill=YELLOW)
    text(d, (W / 2, 910), "マニアック回", 60, INK, anchor="mm")
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "miryokudo.png")
    thumb().resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
