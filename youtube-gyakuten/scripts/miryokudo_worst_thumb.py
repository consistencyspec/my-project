"""魅力度ワースト県の回(本編)のサムネイル(1280x720)。答え(真のワースト1位)は出さない。

  .venv/bin/python scripts/miryokudo_worst_thumb.py  -> output/thumbnails/miryokudo_worst.png
地図:@svg-maps/japan(Victor Cazanave, CC BY 4.0)。
"""
import json
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import INK, TRIM, W, WHITE, font, stage, text  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "thumbnails")
MAP = os.path.join(HERE, "..", "assets", "japan_map.json")
YELLOW = (255, 214, 60)
RED = (225, 50, 45)
WORST = ["ibaraki", "saga", "gunma", "saitama", "tokushima", "tochigi", "tottori", "yamaguchi", "fukui", "shiga"]


def outlined(d, xy, s, size, fill, stroke=INK, sw=10, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)


def japan_map(im):
    """背景の日本地図。魅力度ワースト10の県を赤く、ほかは暗く。"""
    data = json.load(open(MAP))
    sc = 4.4
    ox, oy = W / 2 - 230 * sc + 250, 560 - 245 * sc
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    for pid, polys in data["prefs"].items():
        fill = (240, 75, 50, 255) if pid in WORST else (150, 165, 200, 255)
        for poly in polys:
            pts = [(ox + x * sc, oy + y * sc) for x, y in poly]
            if len(pts) > 2:
                g.polygon(pts, fill=fill, outline=(190, 200, 222, 255))
    shade = Image.new("RGBA", im.size, (15, 18, 30, 90))   # 文字を読みやすく、少し暗く
    layer = Image.alpha_composite(layer, Image.composite(shade, Image.new("RGBA", im.size), layer.split()[3]))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rectangle([40, 80, W - 40, 1040], fill=255)
    im.paste(layer, (0, 0), ImageChops.multiply(layer.split()[3], mask))


def thumb():
    im, d = stage()
    japan_map(im)
    d = ImageDraw.Draw(im)
    text(d, (120, 150), "新常識クロニクル", 60, TRIM, anchor="lm")
    outlined(d, (120, 330), "魅力度ワースト県は", 120, WHITE, sw=12, anchor="lm")
    outlined(d, (120, 560), "本当に", 170, YELLOW, sw=14, anchor="lm")
    outlined(d, (120, 780), "ワースト？", 230, (255, 80, 50), stroke=WHITE, sw=14, anchor="lm")
    d.text((120, 780), "ワースト？", font=font(230), fill=(235, 50, 40), anchor="lm", stroke_width=5, stroke_fill=INK)
    d.rounded_rectangle([120, 920, 1020, 1020], radius=50, fill=YELLOW)
    text(d, (570, 970), "魅力度 × 幸福度で考えた", 58, INK, anchor="mm")
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "miryokudo_worst.png")
    thumb().resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
