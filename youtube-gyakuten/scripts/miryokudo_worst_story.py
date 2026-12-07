"""魅力度ワースト県は本当にワーストなのか(新常識クロニクル)の動画。

  .venv/bin/python scripts/miryokudo_worst_story.py           -> output/miryokudo_worst/miryokudo_worst_draft.mp4
  .venv/bin/python scripts/miryokudo_worst_story.py --stills  -> 各場面の最後の絵を output/miryokudo_worst/stills/ に(確認用)

声は scripts/miryokudo_worst_voice.py で作って選んだものを、そのまま使う(ここでは声を作らない)。
台本(場面とナレーション)は content/miryokudo_worst_story.md の表。
データ:research/miryokudo-worst-koufukudo.md(魅力度=ブランド総合研究所、幸福度=日本総合研究所)。
議席は使わない。①魅力度ワースト点の番付 ②幸福度での補正と脱出 ③残った県を5位から発表、の順。
"""
import json
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402

# ほかの回のモジュールは読み込むときに narrate の設定を書きかえるので、元に戻す(声の鍵が変わらないように)
_SAVE = {k: (list(v) if isinstance(v, list) else v) for k, v in vars(narrate).items()
         if k.isupper() and isinstance(v, (int, float, str, list, type(None)))}
from frames import BAD, GOOD, INK, LW, PANEL, SUB, TRIM, W, H, WHITE, font, line, panel, stage, text  # noqa: E402
from motion import blank, out_back, out_cubic, seg, with_alpha  # noqa: E402
import coffee_war as cw  # noqa: E402
from sauna_war import gikkuri, person  # noqa: E402
from thumbnail import EPISODES, series_card  # noqa: E402
for _k, _v in _SAVE.items():
    setattr(narrate, _k, list(_v) if isinstance(_v, list) else _v)
import miryokudo_worst_voice as wv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "miryokudo_worst")
MAP = os.path.join(HERE, "..", "assets", "japan_map.json")
EPISODE = "miryokudo_worst"
TITLE, SUBTITLE = "魅力度ワースト県は本当にワーストなのか", "魅力度18年 × 幸福度12年で決める、真のワースト"
EPISODES.setdefault(EPISODE, (TITLE, SUBTITLE, "魅力度", "幸福度"))
LEAD, TAIL = 0.35, 0.55

RED = (230, 60, 60)
YELLOW = (255, 214, 60)
GRAY = (150, 156, 170)
DARK_BAD = (34, 70, 150)
LIGHT = (236, 233, 226)

# ---------- データ ----------
WORST = [(1, "茨城", 169, "最下位12回"), (2, "佐賀", 147, "最下位3回"), (3, "群馬", 115, ""), (4, "埼玉", 115, ""),
         (5, "徳島", 101, ""), (6, "栃木", 85, "2020年に最下位"), (7, "鳥取", 76, ""), (8, "山口", 44, ""),
         (9, "福井", 40, ""), (10, "滋賀", 20, "")]
HAPPY = {"茨城": [24, 20, 26, 11, 14, 14], "佐賀": [29, 25, 24, 21, 17, 18], "群馬": [18, 15, 15, 22, 24, 28],
         "埼玉": [21, 16, 17, 15, 9, 13], "徳島": [43, 42, 37, 41, 37, 35], "栃木": [17, 19, 21, 20, 25, 20],
         "鳥取": [8, 4, 8, 14, 10, 9], "山口": [6, 23, 18, 19, 19, 23], "福井": [3, 1, 1, 1, 1, 1], "滋賀": [5, 7, 7, 9, 6, 6]}
PTS = {p: v for _, p, v, _ in WORST}
ADJ = {p: sum(r - 24 for r in rs) for p, rs in HAPPY.items()}
FINAL = sorted([p for p in PTS if PTS[p] + ADJ[p] > 0], key=lambda p: -(PTS[p] + ADJ[p]))   # 徳島・佐賀・茨城…
ESCAPED = ["福井", "滋賀", "鳥取"]
ID = {"茨城": "ibaraki", "佐賀": "saga", "群馬": "gunma", "埼玉": "saitama", "徳島": "tokushima", "栃木": "tochigi",
      "鳥取": "tottori", "山口": "yamaguchi", "福井": "fukui", "滋賀": "shiga", "東京": "tokyo"}
assert FINAL == ["徳島", "佐賀", "茨城", "群馬", "栃木", "埼玉", "山口"], FINAL

# ---------- 共通 ----------
_STAGE = None


def base():
    global _STAGE
    if _STAGE is None:
        _STAGE = stage()[0]
    im = _STAGE.copy()
    return im, ImageDraw.Draw(im)


def at(narr, word, alen, n=1):
    """ナレーションの中で word が(n 回目に)読まれるおおよその時刻(秒)。文字の位置から見積もる。"""
    i = -1
    for _ in range(n):
        i = narr.find(word, i + 1)
    i = max(i, 0)
    return LEAD + alen * i / max(1, len(narr))


def pill(d, cx, cy, s, color, size=46, fg=WHITE, pad=34):
    w = d.textlength(s, font=font(size)) + pad * 2
    d.rounded_rectangle([cx - w / 2, cy - size * 0.85, cx + w / 2, cy + size * 0.85], radius=size, fill=color)
    text(d, (cx, cy), s, size, fg, anchor="mm")
    return w


def popk(t, t0, length=0.4):
    """0→1(はねる)。"""
    return out_back(seg(t, t0, t0 + length)) if t >= t0 else 0.0


def paste_scaled(im, lay, k, center=None):
    """lay(全画面RGBA)を k の大きさ・濃さで重ねる。"""
    if k <= 0:
        return
    box = lay.getbbox()
    if not box:
        return
    part = lay.crop(box)
    cx, cy = center or ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    sc = 0.55 + 0.45 * k
    r = part.resize((max(1, int(part.width * sc)), max(1, int(part.height * sc))), Image.BICUBIC)
    im.alpha_composite(with_alpha(r, min(1.0, max(0.0, k) * 1.6)), (int(cx - r.width / 2), int(cy - r.height / 2)))


def telop(d, s, y=985):
    size = int(min(50, 50 * 1640 / max(1, d.textlength(s, font=font(50)))))
    d.rounded_rectangle([110, y - 52, W - 110, y + 52], radius=26, fill=(14, 19, 32))
    text(d, (W / 2, y), s, size, WHITE, anchor="mm")


def stamp(im, cx, cy, s, k, color=RED, size=120, angle=-10):
    if k <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    tw = d.textlength(s, font=font(size)) + 70
    d.rounded_rectangle([W / 2 - tw / 2, H / 2 - size * 0.8, W / 2 + tw / 2, H / 2 + size * 0.8], radius=24,
                        outline=color, width=14, fill=(255, 255, 255, 230))
    text(d, (W / 2, H / 2), s, size, color, anchor="mm")
    lay = lay.rotate(angle, center=(W / 2, H / 2), resample=Image.BICUBIC)
    sc = 1.8 - 0.8 * out_cubic(k)
    part = lay.crop(lay.getbbox())
    r = part.resize((int(part.width * sc), int(part.height * sc)), Image.BICUBIC)
    im.alpha_composite(with_alpha(r, min(1.0, k * 2)), (int(cx - r.width / 2), int(cy - r.height / 2)))


# ---------- 日本地図(@svg-maps/japan, CC BY 4.0) ----------
_MAP = None


def japan_map(im, hot, color=RED, sc=2.0, cx=W / 2, cy=560, alpha=255, focus=(230, 245)):
    global _MAP
    if _MAP is None:
        _MAP = json.load(open(MAP))
    ox, oy = cx - focus[0] * sc, cy - focus[1] * sc
    hot_ids = {ID[p]: c for p, c in hot.items()} if isinstance(hot, dict) else {ID[p]: color for p in hot}
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(lay)
    for pid, polys in _MAP["prefs"].items():
        fill = hot_ids.get(pid, (150, 165, 200))
        for poly in polys:
            pts = [(ox + x * sc, oy + y * sc) for x, y in poly]
            if len(pts) > 2:
                g.polygon(pts, fill=fill + (alpha,), outline=(190, 200, 222, alpha))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rectangle([40, 80, W - 40, 1040], fill=255)
    im.paste(lay, (0, 0), ImageChops.multiply(lay.split()[3], mask))


def pref_center(p, sc=2.0, cx=W / 2, cy=560, focus=(230, 245)):
    global _MAP
    if _MAP is None:
        _MAP = json.load(open(MAP))
    pts = [pt for poly in _MAP["prefs"][ID[p]] for pt in poly]
    big = max(_MAP["prefs"][ID[p]], key=len)
    xs, ys = [x for x, _ in big], [y for _, y in big]
    return cx - focus[0] * sc + sum(xs) / len(xs) * sc, cy - focus[1] * sc + sum(ys) / len(ys) * sc


# ---------- イラスト(すべて図形で描く。キャラクター・ロゴは使わない) ----------
def megaphone(d, cx, cy, s, color=GOOD):
    d.polygon([(cx - s * 0.5, cy - s * 0.18), (cx + s * 0.35, cy - s * 0.5), (cx + s * 0.35, cy + s * 0.5),
               (cx - s * 0.5, cy + s * 0.18)], fill=color, outline=INK)
    d.rectangle([cx - s * 0.62, cy - s * 0.18, cx - s * 0.5, cy + s * 0.18], fill=INK)
    for i in range(3):
        r = s * (0.55 + i * 0.18)
        d.arc([cx + s * 0.35 - r * 0.4, cy - r, cx + s * 0.35 + r * 0.6, cy + r], -40, 40, fill=WHITE, width=10)


def train(d, cx, cy, s):
    d.rounded_rectangle([cx - s, cy - s * 0.35, cx + s * 0.7, cy + s * 0.3], radius=int(s * 0.25), fill=WHITE, outline=INK, width=LW)
    d.pieslice([cx + s * 0.3, cy - s * 0.35, cx + s * 1.1, cy + s * 0.3], 270, 90, fill=WHITE, outline=INK, width=LW)
    d.rectangle([cx - s * 0.85, cy - s * 0.18, cx + s * 0.5, cy - s * 0.02], fill=BAD)
    d.line([(cx - s, cy + s * 0.12), (cx + s * 1.0, cy + s * 0.12)], fill=BAD, width=10)


def flower(d, cx, cy, r, petal=(120, 170, 240)):
    for i in range(5):
        a = i * 2 * math.pi / 5
        x, y = cx + math.cos(a) * r * 0.6, cy + math.sin(a) * r * 0.6
        d.ellipse([x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5], fill=petal, outline=INK, width=5)
    d.ellipse([cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3], fill=WHITE, outline=INK, width=5)


def strawberry(d, cx, cy, s):
    d.polygon([(cx - s * 0.5, cy - s * 0.3), (cx + s * 0.5, cy - s * 0.3), (cx, cy + s * 0.6)], fill=(225, 50, 60))
    d.pieslice([cx - s * 0.5, cy - s * 0.65, cx + s * 0.5, cy + s * 0.05], 180, 360, fill=(225, 50, 60))
    d.chord([cx - s * 0.5, cy - s * 0.65, cx + s * 0.5, cy + s * 0.05], 0, 180, fill=(225, 50, 60))
    for i in range(7):
        x, y = cx + (i % 3 - 1) * s * 0.22, cy - s * 0.2 + (i // 3) * s * 0.2
        d.ellipse([x - 5, y - 7, x + 5, y + 7], fill=(255, 225, 120))
    for a in (-60, -20, 20, 60):
        x = cx + math.sin(math.radians(a)) * s * 0.35
        d.polygon([(cx, cy - s * 0.55), (x - 14, cy - s * 0.42), (x + 14, cy - s * 0.42)], fill=(70, 160, 80))


def bubble(d, cx, cy, s, s_txt="！", color=WHITE):
    d.rounded_rectangle([cx - s, cy - s * 0.6, cx + s, cy + s * 0.6], radius=int(s * 0.4), fill=color, outline=INK, width=LW)
    d.polygon([(cx - s * 0.3, cy + s * 0.55), (cx - s * 0.55, cy + s), (cx, cy + s * 0.55)], fill=color, outline=INK)
    d.line([(cx - s * 0.3, cy + s * 0.55), (cx, cy + s * 0.55)], fill=color, width=LW + 2)
    text(d, (cx, cy), s_txt, int(s * 0.8), RED, anchor="mm")


def clapper(d, cx, cy, s):
    d.rectangle([cx - s, cy - s * 0.25, cx + s, cy + s * 0.7], fill=INK)
    d.polygon([(cx - s, cy - s * 0.3), (cx + s, cy - s * 0.6), (cx + s, cy - s * 0.35), (cx - s, cy - s * 0.05)], fill=WHITE, outline=INK)
    for i in range(4):
        x = cx - s * 0.8 + i * s * 0.5
        d.line([(x, cy - s * 0.12 - i * s * 0.07), (x + s * 0.2, cy - s * 0.45 - i * s * 0.07)], fill=INK, width=12)
    text(d, (cx, cy + s * 0.25), "埼玉", int(s * 0.45), WHITE, anchor="mm")


def arena(d, cx, cy, s):
    d.chord([cx - s, cy - s * 0.7, cx + s, cy + s * 0.7], 180, 360, fill=WHITE, outline=INK, width=LW)
    d.rectangle([cx - s, cy, cx + s, cy + s * 0.35], fill=WHITE, outline=INK, width=LW)
    for i in range(5):
        x = cx - s * 0.7 + i * s * 0.35
        d.rectangle([x - 12, cy + 6, x + 12, cy + s * 0.3], fill=BAD)


def leaf(d, cx, cy, s, color=(70, 160, 80)):
    d.ellipse([cx - s * 0.35, cy - s * 0.7, cx + s * 0.35, cy + s * 0.7], fill=color, outline=INK, width=6)
    d.line([(cx, cy - s * 0.6), (cx, cy + s * 0.9)], fill=INK, width=6)


def office(d, cx, cy, s):
    d.rectangle([cx - s * 0.6, cy - s, cx + s * 0.6, cy + s * 0.8], fill=WHITE, outline=INK, width=LW)
    for r in range(3):
        for c in range(2):
            x, y = cx - s * 0.35 + c * s * 0.45, cy - s * 0.75 + r * s * 0.5
            d.rectangle([x, y, x + s * 0.25, y + s * 0.28], fill=(170, 210, 250))
    d.rectangle([cx - s * 0.15, cy + s * 0.4, cx + s * 0.15, cy + s * 0.8], fill=BAD)


def whirl(d, cx, cy, r):
    for i in range(5):
        rr = r * (1 - i * 0.18)
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], i * 40, i * 40 + 280, fill=(70, 140, 230), width=12)


def crown(d, cx, cy, s, color=YELLOW):
    d.polygon([(cx - s, cy + s * 0.5), (cx - s, cy - s * 0.3), (cx - s * 0.5, cy + s * 0.1), (cx, cy - s * 0.6),
               (cx + s * 0.5, cy + s * 0.1), (cx + s, cy - s * 0.3), (cx + s, cy + s * 0.5)], fill=color, outline=INK)


# ---------- 番付ボード(魅力度ワースト10) ----------
ROW_Y0, ROW_H = 180, 80


def board_row(d, i, rank, pref, value, note="", maxv=200, color=BAD, gray=False, adj=None, final=None):
    y = ROW_Y0 + i * ROW_H
    fg = GRAY if gray else INK
    d.rounded_rectangle([200, y + 6, 1720, y + ROW_H - 6], radius=18, fill=(232, 230, 224) if gray else WHITE)
    d.ellipse([214, y + 12, 214 + ROW_H - 24, y + ROW_H - 12], fill=GRAY if gray else (RED if rank == 1 else INK))
    text(d, (214 + (ROW_H - 24) / 2, y + ROW_H / 2), str(rank), 36, WHITE, anchor="mm")
    text(d, (300, y + ROW_H / 2), pref, 46, fg, anchor="lm")
    x0, x1 = 470, 1440
    bw = (x1 - x0) * max(0, value) / maxv
    d.rounded_rectangle([x0, y + 22, x0 + max(8, bw), y + ROW_H - 22], radius=12, fill=GRAY if gray else color)
    if adj is not None:   # 幸福度の補正(ふえた分=濃い青、へった分=オレンジ)
        xa = x0 + (x1 - x0) * max(0, value + adj) / maxv
        if adj > 0:
            d.rounded_rectangle([x0 + bw, y + 22, xa, y + ROW_H - 22], radius=12, fill=DARK_BAD)
        else:
            d.rounded_rectangle([xa, y + 22, x0 + bw, y + ROW_H - 22], radius=12, fill=GOOD)
    num = f"{value}点" if final is None else f"{final}点"
    text(d, (1700, y + ROW_H / 2), num, 44, fg, anchor="rm")
    if note:
        text(d, (x0 + max(8, bw) + 20, y + ROW_H / 2), note, 30, SUB, heavy=False, anchor="lm")


def board_frame_maker(narr, reveal, heading, final_mode=False):
    """reveal = [(ナレーションの語, 行番号の集まり)] の順に行を出す。"""
    def make(alen, lead):
        times = [(at(narr, w, alen), rows) for w, rows in reveal]
        shown_before = set()
        for w, rows in reveal:
            pass

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (170, 90, 1750, 1010))
            text(d, (W / 2, 140), heading, 48, INK, anchor="mm")
            for t0, rows in times:
                for i in rows:
                    k = popk(t, t0)
                    if k <= 0:
                        continue
                    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ld = ImageDraw.Draw(lay)
                    draw_row(ld, i)
                    paste_scaled(im, lay, k)
            extra(im, t)
            return im.convert("RGB")
        return frame, max(t0 for t0, _ in times) + 0.8
    draw_row = None
    extra = lambda im, t: None  # noqa: E731
    return make


class Scene:
    def __init__(self, make):
        self.make = make   # make(声の長さ, LEAD) -> (frame, anim秒)


def worst_board(narr, reveal, already, ending=None):
    """魅力度ワースト10の番付。already=最初から出ている行、reveal=[(語, [順位…])]。"""
    def make(alen, lead):
        times = [(at(narr, w, alen), ranks) for w, ranks in reveal]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (170, 90, 1750, 1000))
            text(d, (W / 2, 135), "魅力度ワースト総合ランキング(2009〜2026年)", 44, INK, anchor="mm")
            for rank, pref, v, note in WORST:
                if rank in already:
                    board_row(d, rank - 1, rank, pref, v, note)
            for t0, ranks in times:
                k = popk(t, t0)
                for rank in ranks:
                    if k <= 0:
                        continue
                    _, pref, v, note = WORST[rank - 1]
                    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    board_row(ImageDraw.Draw(lay), rank - 1, rank, pref, v, note if k >= 1 else "")
                    paste_scaled(im, lay, k)
            if ending:
                ending(im, t, alen)
            return im.convert("RGB")
        return frame, max([t0 + 0.8 for t0, _ in times] + [LEAD + alen * 0.7 + 0.8 if ending else 0])
    return Scene(make)


# ---------- 場面 ----------
def hook(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "茨城県", alen), at(narr, "12回", alen), at(narr, "でも", alen)

        def frame(t):
            im, d = base()
            pulse = 0.5 + 0.5 * math.sin(t * 5) if t > t1 else 0
            c = tuple(int(RED[j] * (0.75 + 0.25 * pulse)) for j in range(3))
            japan_map(im, {"茨城": c} if t > t1 else {}, sc=1.9, cx=1300, cy=560, focus=(300, 250))
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            text(d, (110, 150), "都道府県 魅力度ランキング", 56, WHITE, anchor="la")
            k = popk(t, t1)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                text(ld, (110, 330), "茨城県", 120, WHITE, anchor="lm")
                paste_scaled(im, lay, k)
            k = popk(t, t2)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                text(ld, (110, 470), "18回中", 60, TRIM, anchor="lm")
                ld.text((110, 610), "最下位 12回", font=font(110), fill=RED, anchor="lm", stroke_width=6, stroke_fill=WHITE)
                paste_scaled(im, lay, k)
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.text((110, 800), "本当にワースト？", font=font(100), fill=YELLOW, anchor="lm", stroke_width=6, stroke_fill=INK)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def title(narr):
    card = series_card(TITLE, SUBTITLE, "魅力度", "幸福度")

    def make(alen, lead):
        def frame(t):
            k = out_cubic(seg(t, 0, 0.5))
            im = card.copy()
            if k < 1:
                im = Image.blend(base()[0], im, k)
            return im
        return frame, 0.6
    return Scene(make)


def rule1(narr):
    def make(alen, lead):
        t_src, t_pts, t_sum = at(narr, "使うのは", alen), at(narr, "47位は", alen), at(narr, "これを", alen)
        ladder = [(47, 10), (46, 9), (45, 8), (44, 7), (43, 6), (42, 5), (41, 4), (40, 3), (39, 2), (38, 1)]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            text(d, (W / 2, 175), "ルール① 魅力度ワースト点", 64, INK, anchor="mm")
            if t > t_src:
                pill(d, W / 2, 285, "ブランド総合研究所「地域ブランド調査」毎年 約3万人に聞く", BAD, 40)
            for i, (r, p) in enumerate(ladder):
                k = popk(t, t_pts + i * 0.18)
                if k <= 0:
                    continue
                lay = blank()
                ld = ImageDraw.Draw(lay)
                x = 230 + (i % 5) * 300
                y = 450 + (i // 5) * 170
                ld.rounded_rectangle([x, y - 60, x + 260, y + 60], radius=24, fill=WHITE, outline=BAD, width=6)
                text(ld, (x + 130, y - 22), f"{r}位", 42, INK, anchor="mm")
                text(ld, (x + 130, y + 28), f"{p}点", 46, BAD, anchor="mm")
                paste_scaled(im, lay, k)
            k = popk(t, t_sum)
            if k > 0:
                lay = blank()
                pill(ImageDraw.Draw(lay), W / 2, 880, "2009〜2026年の18回分を、すべて足す", RED, 54)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t_sum + 0.8
    return Scene(make)


def king_end(im, t, alen):
    k = popk(t, LEAD + alen * 0.55)
    if k > 0:
        lay = blank()
        crown(ImageDraw.Draw(lay), 1780, 200, 60)
        paste_scaled(im, lay, k)
    stamp(im, 1350, 560, "魅力度ワースト王", seg(t, LEAD + alen * 0.7, LEAD + alen * 0.7 + 0.35), RED, 90)


def question(narr):
    def make(alen, lead):
        t1, t2 = at(narr, "魅力度は", alen), at(narr, "その県で", alen)

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (170, 90, 1750, 1000))
            for rank, pref, v, note in WORST:
                board_row(d, rank - 1, rank, pref, v, note, gray=True)
            veil = Image.new("RGBA", (W, H), (20, 27, 44, int(170 * seg(t, 0, 0.5))))
            im.alpha_composite(veil)
            for t0, s, y, c in ((t1, "魅力度 = ほかの県の人から見たイメージ", 380, WHITE), (t2, "住んでいる人の毎日は？", 600, YELLOW)):
                k = popk(t, t0)
                if k > 0:
                    lay = blank()
                    ImageDraw.Draw(lay).text((W / 2, y), s, font=font(80), fill=c, anchor="mm", stroke_width=6, stroke_fill=INK)
                    paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t2 + 0.8
    return Scene(make)


def rule2a(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "健康", alen), at(narr, "2012年", alen), at(narr, "6回分", alen)
        cats = ["健康", "文化", "仕事", "生活", "教育"]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            text(d, (W / 2, 175), "ルール② 幸福度で点を動かす", 64, INK, anchor="mm")
            pill(d, W / 2, 300, "日本総合研究所「全47都道府県幸福度ランキング」", GOOD, 46)
            for i, c in enumerate(cats):
                k = popk(t, t1 + i * 0.25)
                if k > 0:
                    lay = blank()
                    ld = ImageDraw.Draw(lay)
                    x = 380 + i * 290
                    ld.ellipse([x - 110, 400, x + 110, 620], fill=WHITE, outline=GOOD, width=8)
                    text(ld, (x, 510), c, 56, INK, anchor="mm")
                    paste_scaled(im, lay, k)
            if t > t1 + 1.4:
                text(d, (W / 2, 680), "国の統計をもとに、暮らしやすさに点をつける", 44, SUB, heavy=False, anchor="mm")
            k = popk(t, t2)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                for i, y in enumerate(range(2012, 2023, 2)):
                    x = 400 + i * 225
                    ld.rounded_rectangle([x - 95, 760, x + 95, 840], radius=40, fill=INK)
                    text(ld, (x, 800), f"{y}年版", 36, WHITE, anchor="mm")
                paste_scaled(im, lay, k)
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                pill(ImageDraw.Draw(lay), W / 2, 920, "6回分(12年)を使う", RED, 50)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def rule2b(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "一つ上", alen) if "一つ上" in narr else at(narr, "1つ上", alen), at(narr, "1つ低い", alen), at(narr, "0点以下", alen)

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            text(d, (W / 2, 175), "点の動かし方", 64, INK, anchor="mm")
            x0, x1, y = 260, 1660, 450
            d.line([(x0, y), (x1, y)], fill=INK, width=10)
            for r in (1, 10, 24, 38, 47):
                x = x0 + (x1 - x0) * (r - 1) / 46
                d.line([(x, y - 22), (x, y + 22)], fill=INK, width=8)
                text(d, (x, y + 60), f"{r}位", 40 if r != 24 else 48, RED if r == 24 else INK, anchor="mm")
            text(d, (x0 + (x1 - x0) * 23 / 46, y - 70), "真ん中", 40, RED, anchor="mm")
            text(d, (x0, y - 70), "幸福度 上", 36, SUB, anchor="mm")
            text(d, (x1, y - 70), "下", 36, SUB, anchor="mm")
            k = popk(t, t1)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([260, 600, 920, 780], radius=30, fill=GOOD)
                text(ld, (590, 650), "24位より 1つ上", 46, WHITE, anchor="mm")
                text(ld, (590, 730), "ワースト点 −1", 56, WHITE, anchor="mm")
                paste_scaled(im, lay, k)
            k = popk(t, t2)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([1000, 600, 1660, 780], radius=30, fill=BAD)
                text(ld, (1330, 650), "24位より 1つ下", 46, WHITE, anchor="mm")
                text(ld, (1330, 730), "ワースト点 +1", 56, WHITE, anchor="mm")
                paste_scaled(im, lay, k)
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                pill(ImageDraw.Draw(lay), W / 2, 890, "6回分を足して 0点以下 → ワースト脱出", RED, 50)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def escape(narr, pref, word_ranks, word_after, word_out):
    rank = [r for r, p, _, _ in WORST if p == pref][0]

    def make(alen, lead):
        t1, t2, t3 = at(narr, word_ranks, alen), at(narr, word_after, alen), at(narr, word_out, alen)
        v0, v1 = PTS[pref], PTS[pref] + ADJ[pref]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            pill(d, 330, 180, f"魅力度ワースト {rank}位", BAD, 40)
            text(d, (W / 2, 260), pref + "県", 110, INK, anchor="mm")
            text(d, (W / 2, 390), "幸福度ランキングの順位", 40, SUB, anchor="mm")
            for i, (y, r) in enumerate(zip(range(2012, 2023, 2), HAPPY[pref])):
                k = popk(t, t1 + i * 0.2)
                if k <= 0:
                    continue
                lay = blank()
                ld = ImageDraw.Draw(lay)
                x = 400 + i * 225
                ld.rounded_rectangle([x - 100, 440, x + 100, 600], radius=26, fill=GOOD if r <= 23 else BAD)
                text(ld, (x, 480), f"{y}年版", 30, WHITE, anchor="mm")
                text(ld, (x, 550), f"{r}位", 56, WHITE, anchor="mm")
                paste_scaled(im, lay, k)
            p = out_cubic(seg(t, t2, t2 + 1.2))
            if t > t2 - 0.3:
                v = round(v0 + (v1 - v0) * p)
                text(d, (480, 760), f"{v0}点", 80, BAD, anchor="mm")
                text(d, (680, 760), "→", 70, INK, anchor="mm")
                text(d, (940, 760), f"{v}点", 110, GOOD if v <= 0 else BAD, anchor="mm")
                text(d, (710, 880), f"幸福度の補正 {ADJ[pref]:+d}点", 44, SUB, anchor="mm")
            stamp(im, 1440, 780, "ワースト脱出！", seg(t, t3, t3 + 0.35), GOOD, 80, -8)
            return im.convert("RGB")
        return frame, max(t3, t2 + 1.2) + 0.8
    return Scene(make)


def after_escape(narr):
    def make(alen, lead):
        t1, t2 = at(narr, "この3県", alen), at(narr, "残るは", alen)

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (170, 90, 1750, 1000))
            text(d, (W / 2, 135), "魅力度ワースト10 → 幸福度で補正", 44, INK, anchor="mm")
            for rank, pref, v, note in WORST:
                gone = pref in ESCAPED and t > t1
                board_row(d, rank - 1, rank, pref, v, "", gray=gone)
                if gone:
                    y = ROW_Y0 + (rank - 1) * ROW_H + ROW_H / 2
                    pill(d, 1300, y, "脱出", GOOD, 36)
            k = popk(t, t2)
            if k > 0:
                lay = blank()
                ImageDraw.Draw(lay).text((W / 2, 560), "残り 7県", font=font(150), fill=RED, anchor="mm", stroke_width=10, stroke_fill=WHITE)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t2 + 0.8
    return Scene(make)


FROW_Y0, FROW_H = 200, 110


def final_row(d, place, pref, k_adj=1.0):
    i = place - 1
    y = FROW_Y0 + i * FROW_H
    d.rounded_rectangle([170, y + 8, 1750, y + FROW_H - 8], radius=22, fill=WHITE)
    d.ellipse([186, y + 18, 186 + FROW_H - 36, y + FROW_H - 18], fill=RED if place == 1 else INK)
    text(d, (186 + (FROW_H - 36) / 2, y + FROW_H / 2), str(place), 44, WHITE, anchor="mm")
    text(d, (300, y + FROW_H / 2), pref, 54, INK, anchor="lm")
    v, a = PTS[pref], ADJ[pref] * k_adj
    x0, x1, maxv = 480, 1400, 200
    bw = (x1 - x0) * v / maxv
    d.rounded_rectangle([x0, y + 30, x0 + bw, y + FROW_H - 30], radius=12, fill=BAD)
    xa = x0 + (x1 - x0) * (v + a) / maxv
    if a > 0:
        d.rounded_rectangle([x0 + bw, y + 30, xa, y + FROW_H - 30], radius=12, fill=DARK_BAD)
    elif a < 0:
        d.rounded_rectangle([xa, y + 30, x0 + bw, y + FROW_H - 30], radius=12, fill=GOOD)
    text(d, (1730, y + FROW_H / 2 - 14), f"{round(v + a)}点", 50, INK, anchor="rm")
    text(d, (1730, y + FROW_H / 2 + 28), f"魅力度{v} 幸福度{ADJ[pref]:+d}", 24, SUB, heavy=False, anchor="rm")


def final_board(narr, place, word_adj, end_stamp=None):
    """真のワーストランキング。place の行が出て、補正が伸び縮みする。下の順位はすでに出ている。"""
    pref = FINAL[place - 1]

    def make(alen, lead):
        t0 = LEAD + 0.1
        t_adj = at(narr, word_adj, alen) if word_adj else t0 + 0.8

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            text(d, (W / 2, 130), "真のワーストランキング(魅力度 × 幸福度)", 52, WHITE, anchor="mm")
            for pl in range(place + 1, 8):
                final_row(d, pl, FINAL[pl - 1])
            k = popk(t, t0)
            if k > 0:
                lay = blank()
                final_row(ImageDraw.Draw(lay), place, pref, out_cubic(seg(t, t_adj, t_adj + 1.0)))
                paste_scaled(im, lay, k)
            if end_stamp:
                stamp(im, 1250, FROW_Y0 + FROW_H / 2 + 10, end_stamp[0], seg(t, at(narr, end_stamp[1], alen), at(narr, end_stamp[1], alen) + 0.35), RED, 70, -6)
            return im.convert("RGB")
        return frame, max(t_adj + 1.4, (at(narr, end_stamp[1], alen) + 0.8) if end_stamp else 0)
    return Scene(make)


def compare(narr):
    def make(alen, lead):
        t1, t2, t3 = LEAD + 0.2, at(narr, "真のワースト1位", alen), at(narr, "ただし", alen)

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            for t0, x, head, pref, c in ((t1, 520, "魅力度ワースト1位", "茨城", BAD), (t2, 1400, "真のワースト1位", "徳島", RED)):
                k = popk(t, t0)
                if k <= 0:
                    continue
                lay = blank()
                ld = ImageDraw.Draw(lay)
                panel(ld, (x - 380, 160, x + 380, 700))
                text(ld, (x, 250), head, 54, c, anchor="mm")
                text(ld, (x, 470), pref + "県", 150, INK, anchor="mm")
                text(ld, (x, 640), "真のワースト 3位" if pref == "茨城" else "魅力度ワースト 5位", 40, SUB, anchor="mm")
                paste_scaled(im, lay, k)
            if t > t2:
                text(d, (W / 2 - 30, 430), "≠", 120, WHITE, anchor="mm")
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([200, 790, W - 200, 960], radius=30, fill=(255, 245, 214))
                text(ld, (W / 2, 840), "2つの調査を、この番組のルールで足した目安", 46, INK, anchor="mm")
                text(ld, (W / 2, 910), "点のつけ方を変えれば、結果も変わる", 40, SUB, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def factor(narr, no, title_s, icon, lines):
    """要因の場面。icon(d)=左の絵、lines=[(語, 文字)]。"""
    def make(alen, lead):
        times = [(at(narr, w, alen), s) for w, s in lines]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            pill(d, 300, 190, f"要因 {no}", RED, 44)
            text(d, (W / 2 + 120, 190), title_s, 76, INK, anchor="mm")
            lay = blank()
            icon(ImageDraw.Draw(lay))
            paste_scaled(im, lay, popk(t, LEAD), center=(480, 600))
            for i, (t0, s) in enumerate(times):
                k = popk(t, t0)
                if k > 0:
                    l2 = blank()
                    ld = ImageDraw.Draw(l2)
                    size = int(min(52, 52 * 900 / ld.textlength(s, font=font(52))))
                    ld.rounded_rectangle([860, 360 + i * 170, 1740, 480 + i * 170], radius=26, fill=WHITE, outline=BAD, width=6)
                    text(ld, (1300, 420 + i * 170), s, size, INK, anchor="mm")
                    paste_scaled(im, l2, k)
            return im.convert("RGB")
        return frame, max(t0 for t0, _ in times) + 0.8
    return Scene(make)


def daytrip(narr):
    def make(alen, lead):
        t1, t2 = at(narr, "茨城、", alen), at(narr, "泊まらず", alen)

        def frame(t):
            im, d = base()
            hot = {"東京": (240, 200, 60)}
            if t > t1:
                hot.update({p: RED for p in ("茨城", "栃木", "群馬", "埼玉")})
            japan_map(im, hot, sc=11.0, cx=700, cy=560, focus=(318, 226))
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            pill(d, 330, 170, "要因 2", RED, 44)
            text(d, (1500, 260), "観光の形", 80, WHITE, anchor="mm")
            if t > t1:
                cx, cy = pref_center("東京", 11.0, 700, 560, (318, 226))
                for p in ("茨城", "栃木", "群馬", "埼玉"):
                    x, y = pref_center(p, 11.0, 700, 560, (318, 226))
                    d.line([(cx, cy), (x, y)], fill=WHITE, width=6)
                    d.text((x, y), p, font=font(52), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=INK)
                d.text((cx, cy), "東京", font=font(44), fill=INK, anchor="mm", stroke_width=4, stroke_fill=WHITE)
            k = popk(t, t1 + 1.0)
            if k > 0:
                lay = blank()
                pill(ImageDraw.Draw(lay), 1500, 480, "東京から日帰りできる", BAD, 52)
                paste_scaled(im, lay, k)
            k = popk(t, t2)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                pill(ld, 1500, 660, "泊まらずに帰る", INK, 52)
                pill(ld, 1500, 820, "旅の思い出に残りにくい", RED, 52)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t2 + 0.8
    return Scene(make)


def faces(narr):
    def make(alen, lead):
        ts = [at(narr, w, alen) for w in ("北海道", "京都", "沖縄", "ワーストの県")]
        items = [("北海道", "大自然"), ("京都", "歴史"), ("沖縄", "海")]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            pill(d, 300, 190, "要因 3", RED, 44)
            text(d, (W / 2 + 120, 190), "県の「顔」", 76, INK, anchor="mm")
            for i, (p, f) in enumerate(items):
                k = popk(t, ts[i])
                if k > 0:
                    lay = blank()
                    ld = ImageDraw.Draw(lay)
                    x = 420 + i * 540
                    ld.rounded_rectangle([x - 220, 320, x + 220, 600], radius=30, fill=WHITE, outline=GOOD, width=8)
                    text(ld, (x, 400), p, 60, INK, anchor="mm")
                    text(ld, (x, 520), "= " + f, 60, GOOD, anchor="mm")
                    paste_scaled(im, lay, k)
            k = popk(t, ts[3])
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([420, 690, 1500, 900], radius=30, fill=WHITE, outline=BAD, width=8)
                text(ld, (960, 760), "ワーストの県 = ？", 70, BAD, anchor="mm")
                text(ld, (960, 850), "名物はあるのに、県の名前とすぐ結びつかない", 40, SUB, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, ts[3] + 0.8
    return Scene(make)


def two_sides(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "外から", alen), at(narr, "中の暮らし", alen), at(narr, "茨城や", alen)

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            for t0, x, h, s, c in ((t1, 520, "魅力度", "外からのイメージ", BAD), (t2, 1400, "幸福度", "中の暮らし", GOOD)):
                k = popk(t, t0)
                if k > 0:
                    lay = blank()
                    ld = ImageDraw.Draw(lay)
                    panel(ld, (x - 380, 200, x + 380, 640))
                    text(ld, (x, 320), h, 90, c, anchor="mm")
                    text(ld, (x, 500), s, 66, INK, anchor="mm")
                    paste_scaled(im, lay, k)
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                ImageDraw.Draw(lay).text((W / 2, 800), "イメージは低くても、暮らしは悪くない県がある", font=font(60), fill=YELLOW, anchor="mm",
                                         stroke_width=5, stroke_fill=INK)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def effort(narr, pref, icons, lines):
    """県の取り組み。左=地図(その県を赤く)、右=見出しと文字。icons=[(語, 描く関数)]、lines=[(語, 文字)]。"""
    def make(alen, lead):
        tl = [(at(narr, w, alen), s) for w, s in lines]
        ti = [(at(narr, w, alen), f) for w, f in icons]

        def frame(t):
            im, d = base()
            japan_map(im, [pref], sc=1.55, cx=470, cy=600, focus=(250, 250))
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            text(d, (110, 150), "ワースト脱出への取り組み", 44, TRIM, anchor="la")
            panel(d, (900, 120, 1800, 1000))
            text(d, (1350, 220), pref + "県", 90, INK, anchor="mm")
            for i, (t0, s) in enumerate(tl):
                k = popk(t, t0)
                if k > 0:
                    lay = blank()
                    ld = ImageDraw.Draw(lay)
                    size = int(min(44, 44 * 780 / ld.textlength(s, font=font(44))))
                    ld.rounded_rectangle([950, 320 + i * 110, 1750, 410 + i * 110], radius=24, fill=(236, 242, 252))
                    text(ld, (1350, 365 + i * 110), s, size, INK, anchor="mm")
                    paste_scaled(im, lay, k)
            for t0, f in ti:
                k = popk(t, t0)
                if k > 0:
                    lay = blank()
                    f(ImageDraw.Draw(lay))
                    paste_scaled(im, lay, k)
            return im.convert("RGB")
        last = max([t0 for t0, _ in tl] + [t0 for t0, _ in ti])
        return frame, last + 0.8
    return Scene(make)


def summary(narr):
    def make(alen, lead):
        items = [("魅力度ワースト", "魅力度ワースト1位=茨城 → 真のワースト1位=徳島"), ("福井", "福井・滋賀・鳥取は、暮らしやすさでワースト脱出"),
                 ("外からのイメージ", "魅力度は外からのイメージ。発信で変えられる")]
        ts = [(at(narr, w, alen), s) for w, s in items]

        def frame(t):
            im, d = base()
            im = im.convert("RGBA")
            d = ImageDraw.Draw(im)
            panel(d, (120, 100, 1800, 1000))
            text(d, (W / 2, 190), "今日のまとめ", 72, INK, anchor="mm")
            for i, (t0, s) in enumerate(ts):
                k = popk(t, t0)
                if k > 0:
                    lay = blank()
                    ld = ImageDraw.Draw(lay)
                    y = 380 + i * 190
                    ld.ellipse([200, y - 50, 300, y + 50], fill=RED)
                    text(ld, (250, y), str(i + 1), 56, WHITE, anchor="mm")
                    size = int(min(52, 52 * 1380 / ld.textlength(s, font=font(52))))
                    text(ld, (340, y), s, size, INK, anchor="lm")
                    paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, ts[-1][0] + 0.8
    return Scene(make)


def next_ep(narr):
    def make(alen, lead):
        def frame(t):
            im, d = base()
            text(d, (W / 2, 220), "次回の論争", 70, TRIM, anchor="mm")
            k = out_back(seg(t, 0.3, 0.8))
            if k > 0:
                im = im.convert("RGBA")
                lay = blank()
                gikkuri(ImageDraw.Draw(lay), W / 2, 300, 420 * (0.6 + 0.4 * k))
                im.alpha_composite(lay)
                im = im.convert("RGB")
                d = ImageDraw.Draw(im)
            text(d, (W / 2, 800), "そろそろ決着？", 72, YELLOW, anchor="mm")
            text(d, (W / 2, 920), "ぎっくり腰の正しい処置", 100, WHITE, anchor="mm")
            return im
        return frame, 0.9
    return Scene(make)


TOPICS = ["ぎっくり腰の正しい処置", "サウナは長生きのもと？", "朝ごはんは食べるべき？", "塩は減らすほどいい？", "牛乳は体にいい？",
          "1日2リットルの水は必要？"]


def outro(narr):
    def make(alen, lead):
        def frame(t):
            im, d = base()
            k = out_back(seg(t, 0.2, 0.7))
            if k > 0:
                text(d, (W / 2, 230), "新常識クロニクル", int(120 * (0.5 + 0.5 * k)), WHITE, anchor="mm")
            a = seg(t, 0.6, 1.0)
            if a > 0:
                text(d, (W / 2, 350), "あなたの県の、知られていないいいところは？", 56,
                     tuple(int(TRIM[j] * a + 30 * (1 - a)) for j in range(3)), anchor="mm")
            for i, tp in enumerate(TOPICS):
                kk = seg(t, 1.2 + i * 0.35, 1.55 + i * 0.35)
                if kk <= 0:
                    continue
                x, y = (560 if i % 2 == 0 else 1360), 480 + (i // 2) * 110
                sc = 0.6 + 0.4 * out_back(kk)
                tw = d.textlength(tp, font=font(int(46 * sc))) + 60 * sc
                d.rounded_rectangle([x - tw / 2, y - 42 * sc, x + tw / 2, y + 42 * sc], radius=42 * sc, fill=(46, 58, 92))
                text(d, (x, y), tp, int(46 * sc), WHITE, anchor="mm")
            b = seg(t, 3.6, 4.1)
            if b > 0:
                sc = 0.6 + 0.4 * out_back(b)
                cx, cy = W / 2, 850
                bw, bh = 330 * sc, 62 * sc
                d.rounded_rectangle([cx - bw, cy - bh, cx + bw, cy + bh], radius=bh, fill=(220, 40, 40))
                text(d, (cx, cy), "チャンネル登録", int(64 * sc), WHITE, anchor="mm")
                text(d, (cx, cy + bh + 40 * sc), "高評価・コメントもよろしくお願いします", int(36 * sc), WHITE, heavy=False, anchor="mm")
            return im
        return frame, 4.2
    return Scene(make)


# ---------- 組み立て ----------
def build(sc):
    """台本の場面(順番どおり)に、絵の作り方を割り当てる。"""
    n = [narr for _, _, narr in sc]
    S = []
    S.append(hook(n[0]))
    S.append(title(n[1]))
    S.append(rule1(n[2]))
    S.append(worst_board(n[3], [("10位", [10])], set()))
    S.append(worst_board(n[4], [("9位", [9]), ("8位", [8])], {10}))
    S.append(worst_board(n[5], [("7位", [7]), ("6位", [6])], {8, 9, 10}))
    S.append(worst_board(n[6], [("5位", [5])], {6, 7, 8, 9, 10}))
    S.append(worst_board(n[7], [("4位", [4]), ("3位", [3])], {5, 6, 7, 8, 9, 10}))
    S.append(worst_board(n[8], [("2位", [2])], {3, 4, 5, 6, 7, 8, 9, 10}))
    S.append(worst_board(n[9], [("1位", [1])], set(range(2, 11)), ending=king_end))
    S.append(question(n[10]))
    S.append(rule2a(n[11]))
    S.append(rule2b(n[12]))
    S.append(escape(n[13], "福井", "幸福度ランキング", "40点から", "ワースト脱出"))
    S.append(escape(n[14], "滋賀", "幸福度は", "マイナス", "脱出"))
    S.append(escape(n[15], "鳥取", "幸福度では", "76点から", "ワースト脱出"))
    S.append(after_escape(n[16]))
    S.append(final_board(n[17], 7, "幸福度"))
    S.append(final_board(n[18], 6, "幸福度"))
    S.append(final_board(n[19], 5, "5位は"))
    S.append(final_board(n[20], 4, None))
    S.append(final_board(n[21], 3, "幸福度では"))
    S.append(final_board(n[22], 2, None))
    S.append(final_board(n[23], 1, "幸福度も", ("逆転のワースト1位", "逆転")))
    S.append(compare(n[24]))
    S.append(factor(n[25], 1, "発信力", lambda d: megaphone(d, 480, 600, 300),
                    [("魅力度は", "魅力度は「情報に触れた量」と結びつく"), ("ニュースや", "見かけない県は、思い浮かばない")]))
    S.append(daytrip(n[26]))
    S.append(faces(n[27]))
    S.append(two_sides(n[28]))
    S.append(effort(n[29], "茨城", [("ネモフィラ", lambda d: [flower(d, 1150 + i * 100, 820 + (i % 2) * 40, 45) for i in range(5)])],
                    [("2020年", "2020年 最下位を脱出(42位)"), ("動画", "動画・SNSでの発信に力"), ("ネモフィラ", "国営ひたち海浜公園のネモフィラ")]))
    S.append(effort(n[30], "栃木", [("いちご", lambda d: [strawberry(d, 1200 + i * 150, 830, 90) for i in range(3)])],
                    [("その2020年", "2020年 最下位 → 翌年41位"), ("日光", "日光・那須・いちご"), ("生産量", "いちごの生産量で長く日本一")]))
    S.append(effort(n[31], "群馬", [("知事", lambda d: bubble(d, 1350, 800, 110, "反論"))],
                    [("2021年", "2021年 知事が調べ方に反論"), ("大きな問題", "県にとって大きな問題"), ("ゆるキャラ", "マスコットが ゆるキャラGP 2014 1位")]))
    S.append(effort(n[32], "埼玉", [("映画", lambda d: clapper(d, 1350, 760, 140))],
                    [("映画", "2019年 映画が大ヒット"), ("ネタ", "県をネタにして笑いに変える")]))
    S.append(effort(n[33], "佐賀", [("アリーナ", lambda d: arena(d, 1350, 820, 170))],
                    [("ゲーム", "ゲーム・アニメとの共同企画"), ("2023年", "2023年 大きなアリーナ"), ("2024年", "2024年 国民スポーツ大会")]))
    S.append(effort(n[34], "徳島", [("神山町", lambda d: office(d, 1200, 820, 110)), ("上勝町", lambda d: leaf(d, 1500, 820, 110))],
                    [("神山町", "神山町:サテライトオフィス"), ("2023年", "2023年 新しい高専"), ("上勝町", "上勝町:葉っぱビジネス・ゼロ・ウェイスト")]))
    S.append(effort(n[35], "徳島", [("渦潮", lambda d: whirl(d, 1350, 760, 130))],
                    [("阿波おどり", "阿波おどり・鳴門の渦潮"), ("知られていない", "魅力がないのではなく、まだ知られていないだけ？")]))
    S.append(summary(n[36]))
    S.append(next_ep(n[37]))
    S.append(outro(n[38]))
    assert len(S) == len(sc), (len(S), len(sc))
    return S


def voices(sc):
    """保存してある声(選んでもらった声)を読む。ないときは止まる(ここでは声を作らない)。"""
    import hashlib
    import soundfile as sf
    out = []
    for name, _, narr in sc:
        key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(narr)}".encode()).hexdigest()[:12]
        path = os.path.join(OUT, "voice", f"{key}.wav")
        if not os.path.exists(path):
            sys.exit(f"声がありません({name})。先に scripts/miryokudo_worst_voice.py を動かす")
        a, _ = sf.read(path, dtype="float32")
        out.append(a)
    return out


def main():
    import numpy as np
    import soundfile as sf
    RATE = narrate.RATE
    sc = wv.scenes()
    vs = voices(sc)
    scenes = build(sc)
    plan = []
    for (name, _, narr), v, S in zip(sc, vs, scenes):
        alen = len(v) / RATE
        fn, anim = S.make(alen, LEAD)
        sec = max(anim + 0.3, LEAD + alen + TAIL)
        plan.append((name, fn, anim, sec, v))
    if "--stills" in sys.argv:
        d = os.path.join(OUT, "stills")
        os.makedirs(d, exist_ok=True)
        for i, (name, fn, anim, sec, v) in enumerate(plan):
            fn(min(anim, sec)).save(os.path.join(d, f"{i:02d}_{name.replace(' ', '_')}.png"))
        print("stills:", d)
        return
    seg_dir = os.path.join(OUT, "_seg")
    os.makedirs(seg_dir, exist_ok=True)
    parts, audio = [], []
    for i, (name, fn, anim, sec, v) in enumerate(plan):
        mp4 = os.path.join(seg_dir, f"{i:03d}.mp4")
        cw.clip(fn, min(anim, sec), sec, mp4, os.path.join(seg_dir, "_frames"))
        parts.append(mp4)
        real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                    capture_output=True, text=True).stdout)
        a = np.zeros(int(round(real * RATE)), dtype="float32")
        vv = v[: max(0, len(a) - int(LEAD * RATE))]
        a[int(LEAD * RATE): int(LEAD * RATE) + len(vv)] = vv
        audio.append(a)
        print(f"{i + 1:2d}/{len(plan)} {sec:5.1f}秒 {name}", flush=True)
    lst = os.path.join(seg_dir, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    silent = os.path.join(seg_dir, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    wav = os.path.join(seg_dir, "audio.wav")
    sf.write(wav, np.concatenate(audio), RATE)
    out = os.path.join(OUT, "miryokudo_worst_draft.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(seg_dir)
    total = sum(p[3] for p in plan)
    print(f"done: {out}(約{int(total // 60)}分{int(total % 60):02d}秒)")


if __name__ == "__main__":
    sys.exit(main())
