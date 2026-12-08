"""バスケのスター選手のキャラ(レブロン・ジェームズ選手をモデルにした似顔絵風のイラスト)。

ヘッドバンド・あごひげ・背番号23のユニフォーム。チームのロゴや本物の写真は使わない。
  star(d, cx, cy, s, glass="hold" / "none", mood="smile" / "think" / "firm")
cx, cy は顔の中心、s は顔の大きさ(直径)。
"""
from frames import INK, WHITE, font

SKIN = (122, 78, 52)
SKIN_DARK = (96, 58, 38)
HAIR = (34, 26, 22)
JERSEY = (0, 107, 182)       # ロイヤルブルー(シクサーズの色。チーム名・ロゴは入れない)
JERSEY_EDGE = (237, 23, 76)  # 赤のふち
NUMBER = (255, 255, 255)     # 白い背番号
BAND = (255, 255, 255)
WINE = (190, 40, 70)


def _glass(d, x, y, s, cross=False):
    """手に持つワイングラス。x,y はボウルの上の中心。"""
    w = s * 0.32
    d.chord([x - w, y - s * 0.05, x + w, y + s * 0.55], 0, 180, fill=WINE)
    d.arc([x - w, y - s * 0.05, x + w, y + s * 0.55], 0, 180, fill=WHITE, width=6)
    d.line([(x - w, y + s * 0.25), (x - w, y)], fill=WHITE, width=6)
    d.line([(x + w, y + s * 0.25), (x + w, y)], fill=WHITE, width=6)
    d.line([(x, y + s * 0.55), (x, y + s * 0.85)], fill=WHITE, width=6)
    d.line([(x - w * 0.7, y + s * 0.87), (x + w * 0.7, y + s * 0.87)], fill=WHITE, width=6)
    if cross:
        r = s * 0.55
        cy = y + s * 0.4
        d.line([(x - r, cy - r), (x + r, cy + r)], fill=(230, 40, 40), width=22)
        d.line([(x - r, cy + r), (x + r, cy - r)], fill=(230, 40, 40), width=22)


def star(d, cx, cy, s, glass="hold", mood="smile", cross=False):
    r = s / 2
    # 体(ユニフォーム)
    top = cy + r * 0.95
    d.rounded_rectangle([cx - r * 1.45, top, cx + r * 1.45, top + r * 2.0], radius=int(r * 0.6), fill=JERSEY, outline=JERSEY_EDGE, width=10)
    # そで口なしのユニフォーム:肩と腕
    for sx in (-1, 1):
        d.ellipse([cx + sx * r * 1.45 - r * 0.38, top + r * 0.05, cx + sx * r * 1.45 + r * 0.38, top + r * 0.8], fill=SKIN)
    # 首まわり(V字)
    d.polygon([(cx - r * 0.45, top - 2), (cx + r * 0.45, top - 2), (cx, top + r * 0.55)], fill=SKIN)
    d.line([(cx - r * 0.5, top), (cx, top + r * 0.6), (cx + r * 0.5, top)], fill=JERSEY_EDGE, width=10)
    d.text((cx, top + r * 1.25), "23", font=font(int(r * 0.95)), fill=NUMBER, stroke_width=6, stroke_fill=JERSEY_EDGE, anchor="mm")
    # 首
    d.rectangle([cx - r * 0.3, cy + r * 0.6, cx + r * 0.3, top + 4], fill=SKIN_DARK)
    # 耳
    for sx in (-1, 1):
        d.ellipse([cx + sx * r * 0.95 - r * 0.16, cy - r * 0.1, cx + sx * r * 0.95 + r * 0.16, cy + r * 0.3], fill=SKIN)
    # 顔
    d.ellipse([cx - r * 0.95, cy - r, cx + r * 0.95, cy + r], fill=SKIN)
    # 短い髪(上)
    d.chord([cx - r * 0.95, cy - r * 1.02, cx + r * 0.95, cy + r * 0.2], 180, 360, fill=HAIR)
    # ヘッドバンド
    d.rounded_rectangle([cx - r * 0.97, cy - r * 0.62, cx + r * 0.97, cy - r * 0.38], radius=int(r * 0.08), fill=BAND)
    # あごひげ(口のまわりからあごまで)
    d.chord([cx - r * 0.9, cy - r * 0.4, cx + r * 0.9, cy + r * 1.05], 10, 170, fill=HAIR)
    d.ellipse([cx - r * 0.45, cy + r * 0.12, cx + r * 0.45, cy + r * 0.42], fill=HAIR)   # 口ひげ
    # 目・まゆ
    for sx in (-1, 1):
        ex, ey = cx + sx * r * 0.36, cy - r * 0.1
        if mood == "think":
            d.line([(ex - r * 0.18, ey - r * 0.2 - sx * r * 0.04), (ex + r * 0.18, ey - r * 0.2 + sx * r * 0.04)], fill=HAIR, width=8)
        else:
            d.line([(ex - r * 0.18, ey - r * 0.22), (ex + r * 0.18, ey - r * 0.22)], fill=HAIR, width=8)
        if mood == "smile":
            d.arc([ex - r * 0.13, ey - r * 0.08, ex + r * 0.13, ey + r * 0.14], 200, 340, fill=INK, width=7)
        else:
            d.ellipse([ex - r * 0.08, ey - r * 0.06, ex + r * 0.08, ey + r * 0.1], fill=INK)
    # 鼻
    d.arc([cx - r * 0.16, cy - r * 0.02, cx + r * 0.16, cy + r * 0.16], 20, 160, fill=SKIN_DARK, width=6)
    # 口
    if mood == "smile":
        d.chord([cx - r * 0.3, cy + r * 0.3, cx + r * 0.3, cy + r * 0.62], 0, 180, fill=WHITE)
    elif mood == "think":
        d.line([(cx - r * 0.18, cy + r * 0.46), (cx + r * 0.2, cy + r * 0.4)], fill=WHITE, width=7)
    else:
        d.line([(cx - r * 0.22, cy + r * 0.44), (cx + r * 0.22, cy + r * 0.44)], fill=WHITE, width=8)
    # 手とグラス(右手で持ち上げる)
    if glass != "none":
        hx, hy = cx + r * 1.85, top - r * 0.25
        d.line([(cx + r * 1.45, top + r * 0.45), (hx, hy)], fill=SKIN, width=int(r * 0.42))
        d.ellipse([hx - r * 0.2, hy - r * 0.2, hx + r * 0.2, hy + r * 0.2], fill=SKIN)
        _glass(d, hx, hy - r * 1.35, r * 1.5, cross=(glass == "cross"))


if __name__ == "__main__":
    import os
    import sys
    from PIL import Image, ImageDraw
    from frames import STAGE
    im = Image.new("RGB", (1500, 700), STAGE)
    d = ImageDraw.Draw(im)
    for i, (g, m) in enumerate((("hold", "smile"), ("cross", "firm"), ("none", "think"))):
        star(d, 250 + i * 500, 250, 240, glass=g, mood=m)
    p = sys.argv[1] if len(sys.argv) > 1 else "/tmp/star.png"
    im.save(p)
    print(p)
