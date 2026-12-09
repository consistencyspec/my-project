"""私大法学部 ランキング推移20年史 のサムネイル(1280x720)。

中央の「3位→5位→3位」の折れ線を背景に、「中央法の復活劇」を大きく。順位は本編と同じチャンネルの推定値なので、小さく明記する。
  .venv/bin/python scripts/hougaku_thumb.py  -> output/thumbnails/hougaku.png
"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import INK, TRIM, W, WHITE, font, stage, text  # noqa: E402
import hougaku_story as hs  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "thumbnails")
YELLOW = (255, 214, 60)
RED = (235, 50, 40)


def outlined(d, xy, s, size, fill, stroke=INK, sw=10, anchor="mm"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)


def rank_line(d, univ, box, color, width=22, alpha_bg=False):
    """順位の折れ線(上が3位)。"""
    x0, y0, x1, y1 = box
    ys = hs.YEARS
    r = {y: hs.ranks_all(y)[univ] for y in ys}
    lo, hi = 3, 7

    def pos(i, y):
        return x0 + i * (x1 - x0) / (len(ys) - 1), y0 + (min(r[y], hi) - lo) / (hi - lo) * (y1 - y0)
    pts = [pos(i, y) for i, y in enumerate(ys)]
    d.line(pts, fill=color, width=width, joint="curve")
    for x, y in pts:
        d.ellipse([x - width * 0.7, y - width * 0.7, x + width * 0.7, y + width * 0.7], fill=color)
    return pts


def thumb():
    im, d = stage()
    # 背景:中央の順位の折れ線(3位→5位→3位)
    box = (170, 470, 1750, 900)
    for k, lab in ((3, "3位"), (5, "5位")):
        y = box[1] + (k - 3) / 4 * (box[3] - box[1])
        d.line([(box[0], y), (box[2], y)], fill=(70, 84, 120), width=4)
        text(d, (box[0] - 20, y), lab, 44, (150, 160, 190), anchor="rm")
    pts = rank_line(d, "中央", box, RED, width=26)
    text(d, (pts[0][0], box[3] + 70), str(hs.YEARS[0]), 44, (190, 196, 214), anchor="mm")
    text(d, (pts[-1][0], box[3] + 70), str(hs.YEARS[-1]), 44, (190, 196, 214), anchor="mm")
    low = max(range(len(pts)), key=lambda i: pts[i][1])
    text(d, (pts[low][0] - 60, pts[low][1] + 10), "どん底", 52, (150, 190, 255), anchor="rm")
    # 文字
    text(d, (W / 2, 140), "私大法学部 ランキング推移20年史", 66, WHITE, anchor="mm")
    outlined(d, (W / 2, 300), "中央法の", 170, YELLOW, sw=14)
    outlined(d, (W / 2, 560), "復活劇", 300, (255, 90, 60), stroke=WHITE, sw=14)
    d.text((W / 2, 560), "復活劇", font=font(300), fill=RED, anchor="mm", stroke_width=5, stroke_fill=INK)
    d.rounded_rectangle([W / 2 - 400, 880, W / 2 + 400, 990], radius=55, fill=YELLOW)
    text(d, (W / 2, 935), "推薦・内部進学も加味", 62, INK, anchor="mm")
    text(d, (W - 70, 1020), "※順位はチャンネルの推定値", 30, (190, 196, 214), heavy=False, anchor="rm")
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "hougaku.png")
    thumb().resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
