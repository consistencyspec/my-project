"""新常識クロニクル ホットハンド編 本編のサムネイル(1280x720)。

  .venv/bin/python scripts/hothand_thumb.py
出力: output/thumbnails/hothand_war_thumb.png
"""
import os

import hothand_war as hw
from frames import BAD, GOOD, H, LBL, TRIM, W, WHITE, font, hemicycle, stage, text

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "thumbnails", "hothand_war_thumb.png")
RED = (220, 50, 50)


def outlined(d, xy, s, size, fill, stroke=10, anchor="la"):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(15, 20, 35))


def main():
    im, d = stage()
    # 右:行列のできる売り場と議席
    hw.shop(d, 1450, 290, 380, "1等出ました")
    hw.queue(d, 1215, 450, 6, 115)
    hw.ticket(d, 1770, 520, 190)
    hemicycle(d, 1450, 930, 290, 50)
    d.ellipse([1450 - 80, 930 - 210, 1450 + 80, 930 - 50], fill=(15, 20, 35), outline=TRIM, width=8)
    text(d, (1450, 930 - 130), "？", 120, WHITE, anchor="mm")
    # 左:大きな文字
    text(d, (110, 140), "新常識クロニクル", 56, TRIM, anchor="lm")
    outlined(d, (100, 300), "よく当たる", 175, WHITE, anchor="lm")
    outlined(d, (100, 490), "売り場は", 175, WHITE, anchor="lm")
    outlined(d, (100, 695), "本当？", 230, GOOD, stroke=12, anchor="lm")
    # 下:赤帯
    d.rounded_rectangle([90, 875, 1060, 1000], radius=30, fill=RED)
    text(d, (575, 937), "学者の常識が大逆転！？", 74, WHITE, anchor="mm")
    # 両派
    for cx, lab, c in ((1290, LBL[0], GOOD), (1610, LBL[1], BAD)):
        d.rounded_rectangle([cx - 125, 975, cx + 125, 1050], radius=38, fill=c)
        text(d, (cx, 1012), lab, 48, WHITE, anchor="mm")
    text(d, (1450, 1012), "vs", 46, TRIM, anchor="mm")
    im.resize((1280, 720)).save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
