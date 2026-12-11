"""ぎっくり腰のあとは冷やす?温める?(新常識クロニクル ぎっくり腰の後どうする編)の動画。

  .venv/bin/python scripts/gikkuri_story.py           -> output/gikkuri/gikkuri_draft.mp4
  .venv/bin/python scripts/gikkuri_story.py --stills  -> 各場面の最後の絵を output/gikkuri/stills/ に(確認用)

声は scripts/gikkuri_voice.py で作ったものを、そのまま使う(ここでは声を作らない)。
台本(場面とナレーション)は content/gikkuri_story.md の表。出典は research/gikkuri-hiyasu-atatameru.md。
前のセッションの字幕だけの動画(ぎっくり腰の後どうする編)の構成を受け継ぐ:
メカニズム → 2つの考え方 → 研究の年表(出来事ごとに天秤が傾く)→ 根拠の強さ → 判定「温めて、動く」→ 実践・受診のサイン → まとめ。
色:冷やす=青、温める=オレンジ、動く=緑、安静=灰色。
"""
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402

_SAVE = {k: (list(v) if isinstance(v, list) else v) for k, v in vars(narrate).items()
         if k.isupper() and isinstance(v, (int, float, str, list, type(None)))}
from frames import BAD, GOOD, INK, LW, SUB, TRIM, W, H, WHITE, font, line, panel, stage, text  # noqa: E402
from motion import blank, out_back, out_cubic, seg, with_alpha  # noqa: E402
import coffee_war as cw  # noqa: E402
from steps_war import person  # noqa: E402
from thumbnail import EPISODES, series_card  # noqa: E402
for _k, _v in _SAVE.items():
    setattr(narrate, _k, list(_v) if isinstance(_v, list) else _v)
import gikkuri_voice as wv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "gikkuri")
EPISODE = "gikkuri"
TITLE, SUBTITLE = "ぎっくり腰のあとは冷やす？温める？", "ぎっくり腰の後どうする編 〜研究の歴史で決着〜"
EPISODES.setdefault(EPISODE, (TITLE, SUBTITLE, "冷やす派", "温める派"))
LEAD, TAIL = 0.35, 0.55

COLD = (74, 168, 255)     # 冷やす(前の動画と同じ #4aa8ff)
HOT = (255, 122, 61)      # 温める(#ff7a3d)
MOVE = (54, 201, 138)     # 動く(#36c98a)
REST = (154, 165, 181)    # 安静(#9aa5b5)
RED = (230, 60, 60)
YELLOW = (255, 214, 60)
MUSCLE = (214, 84, 84)
BONE = (240, 232, 214)
DISC = (150, 200, 240)
HEADER = "新常識クロニクル / ぎっくり腰の後どうする編"

# ---------- 共通 ----------
_STAGE = None


def base(section=None):
    global _STAGE
    if _STAGE is None:
        _STAGE = stage()[0]
    im = _STAGE.copy().convert("RGBA")
    d = ImageDraw.Draw(im)
    if section:
        tw = d.textlength(section, font=font(34)) + 50
        d.rounded_rectangle([60, 36, 60 + tw, 96], radius=30, fill=(14, 19, 32))
        text(d, (60 + tw / 2, 66), section, 34, TRIM, anchor="mm")
        text(d, (W - 60, 66), HEADER, 26, (190, 196, 210), heavy=False, anchor="rm")
    return im, d


def at(narr, word, alen, n=1):
    """ナレーションの中で word が(n 回目に)読まれるおおよその時刻(秒)。文字の位置から見積もる。"""
    i = -1
    for _ in range(n):
        i = narr.find(word, i + 1)
    i = max(i, 0)
    return LEAD + alen * i / max(1, len(narr))


def popk(t, t0, length=0.4):
    return out_back(seg(t, t0, t0 + length)) if t >= t0 else 0.0


def paste_scaled(im, lay, k, center=None):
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


def pop(im, t, t0, draw, center=None):
    """t0 からはねて出る部品。draw(ld) で描く。"""
    k = popk(t, t0)
    if k > 0:
        lay = blank()
        draw(ImageDraw.Draw(lay))
        paste_scaled(im, lay, k, center)


def pill(d, cx, cy, s, color, size=46, fg=WHITE, pad=34):
    w = d.textlength(s, font=font(size)) + pad * 2
    d.rounded_rectangle([cx - w / 2, cy - size * 0.85, cx + w / 2, cy + size * 0.85], radius=size, fill=color)
    text(d, (cx, cy), s, size, fg, anchor="mm")
    return w


def fit(d, s, size, width):
    return int(min(size, size * width / max(1, d.textlength(s, font=font(size)))))


def stamp(im, cx, cy, s, k, color=RED, size=120, angle=-10):
    if k <= 0:
        return
    lay = blank()
    d = ImageDraw.Draw(lay)
    tw = d.textlength(s, font=font(size)) + 70
    d.rounded_rectangle([W / 2 - tw / 2, H / 2 - size * 0.8, W / 2 + tw / 2, H / 2 + size * 0.8], radius=24,
                        outline=color, width=14, fill=(255, 255, 255, 235))
    text(d, (W / 2, H / 2), s, size, color, anchor="mm")
    lay = lay.rotate(angle, center=(W / 2, H / 2), resample=Image.BICUBIC)
    sc = 1.8 - 0.8 * out_cubic(k)
    part = lay.crop(lay.getbbox())
    r = part.resize((int(part.width * sc), int(part.height * sc)), Image.BICUBIC)
    im.alpha_composite(with_alpha(r, min(1.0, k * 2)), (int(cx - r.width / 2), int(cy - r.height / 2)))


class Scene:
    def __init__(self, make):
        self.make = make   # make(声の長さ, LEAD) -> (frame, anim秒)


# ---------- 絵の部品 ----------
def ice_pack(d, cx, cy, s):
    """保冷剤(青い袋+雪の結晶)。"""
    d.rounded_rectangle([cx - s, cy - s * 0.65, cx + s, cy + s * 0.65], radius=s * 0.3, fill=COLD, outline=INK, width=LW)
    for a in range(3):
        ang = math.pi * a / 3
        dx, dy = math.cos(ang) * s * 0.42, math.sin(ang) * s * 0.42
        line(d, [(cx - dx, cy - dy), (cx + dx, cy + dy)], WHITE, LW)
    d.ellipse([cx - s * 0.1, cy - s * 0.1, cx + s * 0.1, cy + s * 0.1], fill=WHITE)


def heat_pack(d, cx, cy, s):
    """温熱シート(オレンジの袋+湯気)。"""
    d.rounded_rectangle([cx - s, cy - s * 0.55, cx + s, cy + s * 0.75], radius=s * 0.3, fill=HOT, outline=INK, width=LW)
    for i in (-1, 0, 1):
        x = cx + i * s * 0.45
        pts = [(x + s * 0.08 * math.sin(j * 1.3), cy - s * 0.75 - j * s * 0.12) for j in range(6)]
        line(d, pts, WHITE, LW)
    text(d, (cx, cy + s * 0.12), "40℃", int(s * 0.42), WHITE, anchor="mm")


def bed(d, cx, cy, s):
    d.rounded_rectangle([cx - s, cy, cx + s, cy + s * 0.35], radius=10, fill=(200, 205, 220), outline=INK, width=LW)
    line(d, [(cx - s, cy - s * 0.4), (cx - s, cy + s * 0.6)], INK, LW + 2)
    line(d, [(cx + s, cy + s * 0.05), (cx + s, cy + s * 0.6)], INK, LW + 2)
    d.ellipse([cx - s * 0.85, cy - s * 0.3, cx - s * 0.5, cy + s * 0.02], fill=(214, 228, 250), outline=INK, width=LW)
    d.rounded_rectangle([cx - s * 0.5, cy - s * 0.2, cx + s * 0.9, cy + s * 0.05], radius=20, fill=REST, outline=INK, width=LW)
    text(d, (cx + s * 0.6, cy - s * 0.55), "Zzz", int(s * 0.3), SUB, anchor="mm")


def doc(d, cx, cy, s, color=GOOD, mark="✓"):
    """ガイドライン(書類)。"""
    d.rounded_rectangle([cx - s * 0.7, cy - s, cx + s * 0.7, cy + s], radius=16, fill=WHITE, outline=INK, width=LW)
    for i in range(4):
        y = cy - s * 0.55 + i * s * 0.3
        line(d, [(cx - s * 0.45, y), (cx + s * 0.45, y)], (190, 196, 210), 8)
    d.ellipse([cx + s * 0.2, cy + s * 0.35, cx + s * 0.9, cy + s * 1.05], fill=color, outline=INK, width=LW)
    line(d, [(cx + s * 0.38, cy + s * 0.7), (cx + s * 0.52, cy + s * 0.85), (cx + s * 0.76, cy + s * 0.52)], WHITE, LW)


def bars(d, x0, y0, items, maxw=420, h=56):
    """横棒。items=[(ラベル, 値0〜1, 色)]。"""
    for i, (lab, v, c) in enumerate(items):
        y = y0 + i * (h + 34)
        text(d, (x0, y + h / 2), lab, 38, INK, anchor="lm")
        bx = x0 + 230
        d.rounded_rectangle([bx, y, bx + maxw, y + h], radius=h / 2, fill=(228, 230, 236))
        d.rounded_rectangle([bx, y, bx + max(h, maxw * v), y + h], radius=h / 2, fill=c)


def balance(d, cx, cy, tilt, s=1.0, labels=("冷やす", "温める")):
    """天秤。tilt>0 で温める(右)が下がる。"""
    ang = math.radians(max(-18, min(18, tilt)))
    arm = 330 * s
    d.polygon([(cx, cy - 20 * s), (cx - 90 * s, cy + 300 * s), (cx + 90 * s, cy + 300 * s)], fill=(120, 100, 70))
    d.rounded_rectangle([cx - 150 * s, cy + 290 * s, cx + 150 * s, cy + 320 * s], radius=10, fill=(120, 100, 70))
    lx, ly = cx - arm * math.cos(ang), cy - arm * math.sin(ang)
    rx, ry = cx + arm * math.cos(ang), cy + arm * math.sin(ang)
    line(d, [(lx, ly), (rx, ry)], (90, 72, 48), int(18 * s))
    d.ellipse([cx - 22 * s, cy - 22 * s, cx + 22 * s, cy + 22 * s], fill=TRIM)
    for x, y, lab, c in ((lx, ly, labels[0], COLD), (rx, ry, labels[1], HOT)):
        line(d, [(x, y), (x - 80 * s, y + 120 * s)], (90, 72, 48), 5)
        line(d, [(x, y), (x + 80 * s, y + 120 * s)], (90, 72, 48), 5)
        d.chord([x - 120 * s, y + 60 * s, x + 120 * s, y + 180 * s], 0, 180, fill=c, outline=INK, width=6)
        text(d, (x, y + 150 * s), lab, int(40 * s), WHITE, anchor="mm")


def spine(d, cx, top, hl=None, glow=1.0, dim=False):
    """腰を横から見た図。左が背中側。hl='disc'/'facet'/'muscle'。"""
    a = 0.35 if dim else 1.0

    def c(col):
        return tuple(int(col[i] * a + 27 * (1 - a)) for i in range(3))
    # 筋肉(背中側)
    mus = [(cx - 330, top - 20), (cx - 250, top - 20), (cx - 225, top + 640), (cx - 300, top + 640)]
    d.polygon(mus, fill=c(MUSCLE))
    for i in range(6):
        y = top + 20 + i * 105
        line(d, [(cx - 315, y), (cx - 240, y + 40)], c((255, 170, 170)), 4)
    for i in range(5):
        y = top + i * 130
        d.rounded_rectangle([cx - 120, y, cx + 120, y + 100], radius=24, fill=c(BONE), outline=c(INK), width=6)   # 椎体
        d.rounded_rectangle([cx - 210, y + 18, cx - 120, y + 72], radius=14, fill=c(BONE), outline=c(INK), width=6)  # 後ろの突起
        d.ellipse([cx - 175, y + 82, cx - 135, y + 122], fill=c((230, 200, 120)), outline=c(INK), width=5)        # 椎間関節
        if i < 4:
            d.rounded_rectangle([cx - 110, y + 103, cx + 110, y + 127], radius=12, fill=c(DISC), outline=c(INK), width=4)  # 椎間板
    text(d, (cx - 270, top + 700), "背中側", 32, c(WHITE), anchor="mm")
    text(d, (cx + 60, top + 700), "おなか側", 32, c(WHITE), anchor="mm")
    if hl and glow > 0:
        g = (255, 230, 80)
        wdt = int(6 + 6 * glow)
        if hl == "muscle":
            line(d, mus + [mus[0]], g, wdt)
        for i in range(5):
            y = top + i * 130
            if hl == "disc" and i < 4:
                d.rounded_rectangle([cx - 116, y + 98, cx + 116, y + 132], radius=14, outline=g, width=wdt)
            if hl == "facet":
                d.ellipse([cx - 182, y + 75, cx - 128, y + 129], outline=g, width=wdt)


# ---------- 場面 ----------
def hook(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "冷やせ", alen), at(narr, "温めろ", alen), at(narr, "いったい", alen)

        def frame(t):
            im, d = base()

            def left(ld):
                ld.rounded_rectangle([120, 170, 820, 760], radius=40, fill=(30, 60, 110), outline=COLD, width=10)
                ice_pack(ld, 470, 380, 150)
                text(ld, (470, 640), "冷やす？", 110, COLD, anchor="mm")

            def right(ld):
                ld.rounded_rectangle([1100, 170, 1800, 760], radius=40, fill=(110, 50, 24), outline=HOT, width=10)
                heat_pack(ld, 1450, 400, 150)
                text(ld, (1450, 640), "温める？", 110, HOT, anchor="mm")
            pop(im, t, t1, left)
            pop(im, t, t2, right)
            if t > t2:
                k = popk(t, t2 + 0.3)
                d2 = ImageDraw.Draw(im)
                if k > 0:
                    text(d2, (W / 2, 465), "VS", int(130 * k), YELLOW, anchor="mm")
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.text((W / 2, 900), "ぎっくり腰の後、どっちが正しい？", font=font(84), fill=WHITE, anchor="mm",
                        stroke_width=6, stroke_fill=INK)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def title(narr):
    card = series_card(TITLE, SUBTITLE, "冷やす派", "温める派")
    # series_card は左=GOOD(オレンジ)・右=BAD(青)なので、左右のラベル色をこの回の色に塗り直す
    d = ImageDraw.Draw(card)
    for cx, label, color in ((W / 2 - 230, "冷やす派", COLD), (W / 2 + 230, "温める派", HOT)):
        lw = max(300, d.textlength(label, font=font(60)) + 80)
        d.rounded_rectangle([cx - lw / 2, 730, cx + lw / 2, 830], radius=50, fill=color)
        text(d, (cx, 780), label, 60, WHITE, anchor="mm")

    def make(alen, lead):
        def frame(t):
            k = out_cubic(seg(t, 0, 0.5))
            im = card.copy()
            if k < 1:
                im = Image.blend(base()[0].convert("RGB"), im, k)
            return im
        return frame, 0.6
    return Scene(make)


def rules(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "1970年代", alen), at(narr, "天秤", alen), at(narr, "それでは", alen)

        def frame(t):
            im, d = base("進め方")
            k = popk(t, t1)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                line(ld, [(200, 230), (1720, 230)], TRIM, 10)
                for i, y in enumerate(["1970s", "1978", "1986", "1995", "2006", "2014", "2020"]):
                    x = 200 + i * 253
                    ld.ellipse([x - 16, 214, x + 16, 246], fill=TRIM)
                    text(ld, (x, 290), y, 34, WHITE, anchor="mm")
                text(ld, (W / 2, 160), "研究の年表(クロニクル)", 52, WHITE, anchor="mm")
                paste_scaled(im, lay, k)
            if t > t2:
                tilt = 12 * math.sin((t - t2) * 2.2) * math.exp(-max(0, t - t2 - 2.5) * 0.6)
                lay = blank()
                balance(ImageDraw.Draw(lay), W / 2, 470, tilt, 0.95)
                paste_scaled(im, lay, popk(t, t2))
                if t < t3:
                    text(d, (W / 2, 900), "研究が出るたびに、天秤が傾く", 56, YELLOW, anchor="mm")
            k = popk(t, t3)
            if k > 0:
                stamp(im, W / 2, 900, "それでは、行ってみよう！", k, color=RED, size=90, angle=-6)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def gikku(narr):
    def make(alen, lead):
        t0, t1, t2 = LEAD + 0.2, at(narr, "医学的", alen), at(narr, "ドイツ語", alen)

        def frame(t):
            im, d = base("① ぎっくり腰のメカニズム")
            lift = seg(t, t0, t0 + 0.8)
            # 箱を持ち上げる人(体を前に曲げる → 起こす途中でギクッ)
            lay = blank()
            ld = ImageDraw.Draw(lay)
            hip = (520, 640)
            bend = 50 * (1 - lift) + 20
            sh = (hip[0] + 170 * math.sin(math.radians(bend)), hip[1] - 170 * math.cos(math.radians(bend)))
            line(ld, [hip, (hip[0] - 20, 780), (hip[0] - 40, 900)], INK, 22)
            line(ld, [hip, (hip[0] + 30, 780), (hip[0] + 40, 900)], INK, 22)
            line(ld, [hip, sh], INK, 26)
            hx, hy = sh[0] + 40 * math.sin(math.radians(bend)), sh[1] - 60 * math.cos(math.radians(bend))
            ld.ellipse([hx - 52, hy - 52, hx + 52, hy + 52], fill=(214, 228, 250), outline=INK, width=LW)
            bx, by = sh[0] + 60, sh[1] + 130 - 60 * lift
            line(ld, [sh, (bx, by - 40)], INK, 18)
            ld.rounded_rectangle([bx - 80, by - 60, bx + 80, by + 60], radius=8, fill=(200, 150, 90), outline=INK, width=LW)
            im.alpha_composite(lay)
            if t > t0 + 0.8:
                k = popk(t, t0 + 0.8)
                d2 = ImageDraw.Draw(im)
                for r in range(3):
                    rr = 40 + r * 30
                    d2.arc([hip[0] - rr, hip[1] - rr, hip[0] + rr, hip[1] + rr], 200, 340, fill=RED, width=8)
                stamp(im, 560, 300, "ギクッ!!", k, color=RED, size=110, angle=-12)

            def p1(ld):
                ld.rounded_rectangle([960, 260, 1800, 520], radius=30, fill=(250, 248, 244))
                text(ld, (1380, 340), "ぎっくり腰", 64, INK, anchor="mm")
                text(ld, (1380, 445), "= 急性腰痛症", 72, RED, anchor="mm")
            pop(im, t, t1, p1)

            def p2(ld):
                ld.rounded_rectangle([960, 600, 1800, 860], radius=30, fill=(250, 248, 244))
                text(ld, (1380, 670), "ドイツ語では Hexenschuss", 44, SUB, anchor="mm")
                text(ld, (1380, 775), "「魔女の一撃」", 80, (140, 60, 170), anchor="mm")
            pop(im, t, t2, p2)
            return im.convert("RGB")
        return frame, t2 + 0.8
    return Scene(make)


def origin(narr):
    def make(alen, lead):
        parts = [("椎間板", "disc", "椎間板", "骨と骨の間のクッション"), ("椎間関節", "facet", "椎間関節", "背骨どうしをつなぐ小さな関節"),
                 ("筋肉", "muscle", "筋肉・筋膜", "背骨を支える")]
        ts = [(at(narr, w, alen), key, lab, sub) for w, key, lab, sub in parts]
        t_end = at(narr, "ぎっくり腰では", alen)

        def frame(t):
            im, d = base("① ぎっくり腰のメカニズム")
            cur = None
            for t0, key, _, _ in ts:
                if t >= t0:
                    cur = key
            if t >= t_end:
                cur = None
            spine(d, 640, 180, cur, 0.6 + 0.4 * math.sin(t * 8))
            for i, (t0, key, lab, sub) in enumerate(ts):
                def draw(ld, i=i, key=key, lab=lab, sub=sub):
                    y = 260 + i * 190
                    on = key == cur or cur is None
                    ld.rounded_rectangle([1050, y - 70, 1800, y + 70], radius=26, fill=(250, 248, 244) if on else (120, 126, 140))
                    text(ld, (1090, y - 22), lab, 52, INK, anchor="lm")
                    text(ld, (1090, y + 36), sub, 32, SUB if on else (60, 66, 80), heavy=False, anchor="lm")
                pop(im, t, t0, draw)
            k = popk(t, t_end)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([1050, 820, 1800, 960], radius=26, fill=RED)
                text(ld, (1425, 890), "どこかに急な負担 → 小さな傷", 44, WHITE, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t_end + 0.8
    return Scene(make)


def nonspecific(narr):
    def make(alen, lead):
        t1 = at(narr, "非特異的", alen)

        def frame(t):
            im, d = base("① ぎっくり腰のメカニズム")
            spine(d, 640, 180, dim=True)
            k = popk(t, LEAD + 0.3)
            if k > 0:
                text(ImageDraw.Draw(im), (600, 500), "？", int(320 * k), YELLOW, anchor="mm")

            def p(ld):
                ld.rounded_rectangle([1000, 300, 1820, 780], radius=30, fill=(250, 248, 244))
                text(ld, (1410, 400), "多くは原因を", 52, INK, anchor="mm")
                text(ld, (1410, 480), "1か所に特定できない", 52, INK, anchor="mm")
                text(ld, (1410, 640), "非特異的腰痛", 84, RED, anchor="mm")
            pop(im, t, t1, p)
            return im.convert("RGB")
        return frame, t1 + 0.8
    return Scene(make)


def inflammation(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "炎症", alen), at(narr, "熱を持って", alen), at(narr, "これが", alen)

        def frame(t):
            im, d = base("① ぎっくり腰のメカニズム")
            # 筋肉を拡大(円の中に筋線維)
            cx, cy, r = 560, 520, 330
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            ld.rectangle([cx - r, cy - r, cx + r, cy + r], fill=MUSCLE)
            for i in range(-6, 7):
                y = cy + i * 52
                ld.line([(cx - r, y), (cx + r, y + 20)], fill=(255, 170, 170), width=6)
            # 小さな傷
            line(ld, [(cx - 90, cy - 40), (cx - 30, cy + 10), (cx + 10, cy - 30), (cx + 70, cy + 30)], WHITE, 12)
            glow = seg(t, t1, t1 + 0.8)
            if glow > 0:
                pul = 0.6 + 0.4 * math.sin(t * 6)
                for rr in range(160, 40, -30):
                    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(g).ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(255, 220, 60, int(70 * glow * pul)))
                    lay.alpha_composite(g)
                ld = ImageDraw.Draw(lay)
                for i in range(7):
                    ang = i * 0.9 + t * 1.5
                    px, py = cx + 200 * math.cos(ang), cy + 200 * math.sin(ang)
                    ld.ellipse([px - 14, py - 14, px + 14, py + 14], fill=(255, 240, 120))
            lay.putalpha(mask)
            im.alpha_composite(lay)
            d2 = ImageDraw.Draw(im)
            d2.ellipse([cx - r, cy - r, cx + r, cy + r], outline=WHITE, width=10)
            text(d2, (cx, cy + r + 50), "筋肉・筋膜を拡大", 36, WHITE, anchor="mm")

            def p1(ld):
                ld.rounded_rectangle([1020, 220, 1800, 360], radius=26, fill=(250, 248, 244))
                text(ld, (1410, 290), "小さな傷 → 炎症", 56, INK, anchor="mm")
            pop(im, t, t1, p1)

            def p2(ld):
                for i, s in enumerate(["熱", "腫れ", "痛み"]):
                    x = 1150 + i * 260
                    ld.ellipse([x - 100, 420, x + 100, 620], fill=RED)
                    text(ld, (x, 520), s, 60, WHITE, anchor="mm")
            pop(im, t, t2, p2)

            def p3(ld):
                pill(ld, 1410, 780, "冷やして抑えよう ＝ 冷やす派の根拠", COLD, size=46)
            pop(im, t, t3, p3)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def cycle(narr):
    def make(alen, lead):
        nodes = [("痛み", "痛み", RED), ("こわばり", "筋肉がこわばる", (180, 90, 160)),
                 ("血の巡り", "血の巡りが悪くなる", (90, 110, 200)), ("流れにくく", "痛みのもとがたまる", (200, 120, 40))]
        ts = [(at(narr, w, alen), s, c) for w, s, c in nodes]
        t_loop, t_end = at(narr, "また痛む", alen), at(narr, "この悪循環", alen)
        cx, cy, RX, RY = 700, 560, 430, 300
        pos = [(cx, cy - RY), (cx + RX, cy), (cx, cy + RY), (cx - RX, cy)]

        def frame(t):
            im, d = base("① ぎっくり腰のメカニズム")
            if t > t_loop:
                spin = (t - t_loop) * 1.6
                for i in range(4):
                    a0 = -90 + i * 90 + 22
                    d.arc([cx - RX, cy - RY, cx + RX, cy + RY], a0, a0 + 46, fill=TRIM, width=14)
                    a1 = math.radians(a0 + 46)
                    ex, ey = cx + RX * math.cos(a1), cy + RY * math.sin(a1)
                    tx, ty = -RX * math.sin(a1), RY * math.cos(a1)
                    n = math.hypot(tx, ty)
                    tx, ty = tx / n, ty / n
                    d.polygon([(ex + tx * 34, ey + ty * 34), (ex - ty * 24 - tx * 4, ey + tx * 24 - ty * 4),
                               (ex + ty * 24 - tx * 4, ey - tx * 24 - ty * 4)], fill=TRIM)
                hi = int(spin) % 4
            else:
                hi = -1
                for i in range(1, len(ts)):
                    if t > ts[i][0]:
                        x0, y0 = pos[i - 1]
                        x1, y1 = pos[i]
                        line(d, [(x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.35), (x0 + (x1 - x0) * 0.65, y0 + (y1 - y0) * 0.65)], TRIM, 12)
            for i, (t0, s, c) in enumerate(ts):
                def draw(ld, i=i, s=s, c=c):
                    x, y = pos[i]
                    w = ld.textlength(s, font=font(44)) + 70
                    ld.rounded_rectangle([x - w / 2, y - 60, x + w / 2, y + 60], radius=30, fill=c,
                                         outline=YELLOW if i == hi else WHITE, width=10 if i == hi else 5)
                    text(ld, (x, y), s, 44, WHITE, anchor="mm")
                pop(im, t, t0, draw)
            if t > t_loop:
                text(d, (cx, cy), "悪循環", 90, YELLOW, anchor="mm")

            def p(ld):
                ld.rounded_rectangle([1360, 160, 1860, 400], radius=30, fill=(250, 248, 244))
                text(ld, (1610, 230), "温めてほぐそう", 50, INK, anchor="mm")
                pill(ld, 1610, 330, "温める派の根拠", HOT, size=44)
            pop(im, t, t_end, p)
            return im.convert("RGB")
        return frame, t_end + 0.8
    return Scene(make)


def two_sides(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "冷やす派", alen), at(narr, "温める派", alen), at(narr, "どちらも", alen)

        def frame(t):
            im, d = base("② 2つの考え方")

            def side(ld, x, color, head, icon, lines):
                ld.rounded_rectangle([x, 140, x + 800, 830], radius=36, fill=(250, 248, 244), outline=color, width=12)
                ld.rounded_rectangle([x, 140, x + 800, 250], radius=36, fill=color)
                ld.rectangle([x, 210, x + 800, 250], fill=color)
                text(ld, (x + 400, 195), head, 64, WHITE, anchor="mm")
                icon(ld, x + 400, 400, 120)
                for i, s in enumerate(lines):
                    text(ld, (x + 400, 600 + i * 85), s, fit(ld, s, 48, 720), INK if i == 0 else SUB, anchor="mm")
            pop(im, t, t1, lambda ld: side(ld, 120, COLD, "冷やす派", ice_pack, ["炎症を抑える", "捻挫のRICE処置と同じ発想"]))
            pop(im, t, t2, lambda ld: side(ld, 1000, HOT, "温める派", heat_pack, ["ほぐして血の巡りを良くする", "悪循環を断ち切る"]))
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([200, 880, 1720, 1010], radius=30, fill=(14, 19, 32))
                text(ld, (W / 2, 945), "理屈はどちらも通る → 決め手は「研究データ」", 52, YELLOW, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


# ---------- 年表 ----------
YEARS = ["〜1970s", "1978", "1986", "1995", "2002", "2006", "2007", "2012", "2014", "2017", "2020"]
# (年の目盛り, 見出し, 本文の行, 出典, 種類(色), 天秤の傾き(前, 後), 「動く」の札を足すか, 絵)
EVENTS = [
    ("〜1970s", "腰痛はとにかく安静に", ["ベッドで安静が当たり前", "何週間も寝て過ごすことも"], "当時の一般的な治療方針", "安静", (0, 0), False, "bed"),
    ("1978", "RICE処置の誕生", ["Rest・Ice・Compression・Elevation", "「痛めたらまず冷やす」が常識に"],
     "Mirkin G ら. The Sportsmedicine Book 1978", "冷やす", (0, -10), False, "rice"),
    ("1986", "安静は2日で十分", ["安静2日 vs 7日で回復は同じ", "2日のほうが仕事を休んだ日が少ない"],
     "Deyo RA ら. N Engl J Med 1986(アメリカ)", "動く", (-10, -10), True, "days"),
    ("1995", "安静より「普段どおり」", ["安静・腰の体操・普段どおりを比較", "普段どおりがいちばん早く回復"],
     "Malmivaara A ら. N Engl J Med 1995(フィンランド)", "動く", (-10, -10), True, "three"),
    ("2002", "温熱シートの臨床試験", ["約40℃のシートを長時間", "飲み薬より痛み・こわばりが改善", "※製品メーカーが支援した研究"],
     "Nadler SF ら. Spine 2002 / Arch Phys Med Rehabil 2003", "温める", (-10, -3), False, "heat"),
    ("2006", "コクラン・レビューの結論", ["温める:中等度の根拠", "冷やす:根拠不十分"],
     "French SD ら. Cochrane Database Syst Rev 2006", "温める", (-3, 5), False, "review"),
    ("2007", "米国のガイドラインに「温熱」", ["急性腰痛に温めることを推奨"],
     "Chou R ら. Ann Intern Med 2007(米国内科学会・米国疼痛学会)", "温める", (5, 9), False, "doc"),
    ("2012", "日本のガイドライン", ["安静は必ずしも有効な", "治療法とはいえない"],
     "日本整形外科学会・日本腰痛学会『腰痛診療ガイドライン2012』", "動く", (9, 9), True, "docjp"),
    ("2014", "RICEの提唱者が見解を修正", ["「冷やすと回復が遅れるかも」", "※本人のウェブサイトでの発言"],
     "Mirkin G. 本人のウェブサイト(2014)", "冷やす↓", (9, 13), False, "speech"),
    ("2017", "まず試すのは「表在温熱」", ["急性腰痛にまず試す治療のひとつ", "肌の上から温める"],
     "Qaseem A ら. Ann Intern Med 2017(米国内科学会)", "温める", (13, 16), False, "doc"),
    ("2020", "PEACE & LOVE", ["ケガの新しい合言葉から Ice が消える", "痛みの範囲で動くことを重視"],
     "Dubois B, Esculier JF. Br J Sports Med 2020", "動く", (16, 18), True, "peace"),
]
KIND_COLOR = {"安静": REST, "冷やす": COLD, "温める": HOT, "動く": MOVE, "冷やす↓": COLD}


def event_icon(ld, kind, cx, cy):
    if kind == "bed":
        bed(ld, cx, cy, 170)
    elif kind == "rice":
        for i, (ch, word) in enumerate([("R", "Rest"), ("I", "Ice"), ("C", "Compression"), ("E", "Elevation")]):
            x = cx - 225 + i * 150
            ld.rounded_rectangle([x - 62, cy - 90, x + 62, cy + 34], radius=18, fill=COLD if ch == "I" else (200, 205, 220))
            text(ld, (x, cy - 28), ch, 80, WHITE if ch == "I" else INK, anchor="mm")
            text(ld, (x, cy + 70), word, 22, INK, heavy=False, anchor="mm")
    elif kind == "days":
        for i, (lab, v, c) in enumerate([("2日", 0.3, MOVE), ("7日", 1.0, REST)]):
            x = cx - 100 + i * 200
            h = 170 * v
            ld.rounded_rectangle([x - 60, cy + 60 - h, x + 60, cy + 60], radius=12, fill=c)
            text(ld, (x, cy + 100), lab, 38, INK, anchor="mm")
        text(ld, (cx + 330, cy + 20), "安静の日数", 30, SUB, anchor="mm")
    elif kind == "three":
        for i, (lab, v, c) in enumerate([("安静", 0.45, REST), ("体操", 0.6, (150, 170, 200)), ("普段どおり", 1.0, MOVE)]):
            x = cx - 190 + i * 190
            h = 170 * v
            ld.rounded_rectangle([x - 60, cy + 60 - h, x + 60, cy + 60], radius=12, fill=c)
            text(ld, (x, cy + 100), lab, 30, INK, anchor="mm")
        text(ld, (cx + 380, cy + 20), "回復の早さ\n(イメージ)", 28, SUB, anchor="mm")
    elif kind == "heat":
        heat_pack(ld, cx, cy + 20, 110)
    elif kind == "review":
        bars(ld, cx - 330, cy - 70, [("温める", 0.6, HOT), ("冷やす", 0.18, COLD)], maxw=380)
    elif kind == "doc":
        doc(ld, cx, cy, 130, HOT)
    elif kind == "docjp":
        doc(ld, cx, cy, 130, MOVE)
        ld.ellipse([cx - 50, cy - 115, cx + 10, cy - 55], fill=RED)
    elif kind == "speech":
        ld.rounded_rectangle([cx - 230, cy - 140, cx + 230, cy + 60], radius=40, fill=(250, 248, 244), outline=INK, width=LW)
        ld.polygon([(cx - 60, cy + 55), (cx - 120, cy + 140), (cx + 10, cy + 55)], fill=(250, 248, 244), outline=INK)
        ice_pack(ld, cx - 80, cy - 40, 70)
        line(ld, [(cx - 170, cy - 110), (cx + 10, cy + 30)], RED, 14)
        text(ld, (cx + 130, cy - 40), "？", 100, RED, anchor="mm")
    elif kind == "peace":
        text(ld, (cx, cy - 60), "PEACE & LOVE", 70, MOVE, anchor="mm")
        ld.rounded_rectangle([cx - 110, cy + 30, cx + 110, cy + 120], radius=20, fill=COLD)
        text(ld, (cx, cy + 75), "Ice", 60, WHITE, anchor="mm")
        line(ld, [(cx - 130, cy + 130), (cx + 130, cy + 20)], RED, 16)


def timeline_bar(d, cur, k=1.0):
    x0, x1, y = 120, 1800, 160
    line(d, [(x0, y), (x1, y)], (90, 100, 130), 8)
    n = len(YEARS)
    for i, yv in enumerate(YEARS):
        x = x0 + (x1 - x0) * i / (n - 1)
        on = i == cur
        done = i < cur
        r = 18 if on else 11
        d.ellipse([x - r, y - r, x + r, y + r], fill=YELLOW if on else (TRIM if done else (90, 100, 130)))
        text(d, (x, y + 46), yv, 30 if on else 24, YELLOW if on else ((220, 220, 230) if done else (120, 130, 150)), anchor="mm")


def event_scene(narr, idx, t_words=None):
    yr, head, body, src, kind, (tb, ta), move, icon = EVENTS[idx]

    def make(alen, lead):
        t_card = LEAD + 0.2
        t_tilt = at(narr, "天秤", alen) if "天秤" in narr else LEAD + alen * 0.6
        t_lines = [LEAD + alen * (0.25 + 0.5 * i / max(1, len(body))) for i in range(len(body))]

        def frame(t):
            im, d = base("③ 研究のクロニクル(年表)")
            timeline_bar(d, YEARS.index(yr))
            k = popk(t, t_card, 0.5)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                c = KIND_COLOR[kind]
                ld.rounded_rectangle([100, 250, 1180, 1000], radius=36, fill=(250, 248, 244))
                ld.rounded_rectangle([100, 250, 1180, 270], radius=10, fill=c)
                text(ld, (150, 330), yr.replace("s", "年代").replace("2002", "2002・2003"), 64, c, anchor="lm")
                pill(ld, 1060, 330, kind.replace("↓", "が後退"), c, size=34, pad=24)
                text(ld, (150, 440), head, fit(ld, head, 64, 980), INK, anchor="lm")
                event_icon(ld, icon, 640, 640)
                text(ld, (140, 970), "出典:" + src, fit(ld, "出典:" + src, 26, 1000), SUB, heavy=False, anchor="lm")
                paste_scaled(im, lay, k)
            for i, (t0, s) in enumerate(zip(t_lines, body)):
                def draw(ld, i=i, s=s):
                    y = 820 + i * 52 if len(body) > 2 else 830 + i * 62
                    size = 34 if len(body) > 2 else 42
                    col = RED if s.startswith("※") else INK
                    text(ld, (640, y), s, fit(ld, s, size, 960), col, anchor="mm")
                if t > t_card + 0.3:
                    pop(im, t, max(t0, t_card + 0.3), draw)
            # 天秤(右側)
            kk = out_cubic(seg(t, t_tilt, t_tilt + 1.0))
            tilt = tb + (ta - tb) * kk
            lay = blank()
            balance(ImageDraw.Draw(lay), 1530, 450, tilt, 0.72)
            im.alpha_composite(lay)
            # 「動く」の札(これまでの数)
            nmove = sum(1 for e in EVENTS[:idx] if e[6])
            d2 = ImageDraw.Draw(im)
            text(d2, (1530, 750), "「動く」の研究", 32, MOVE, anchor="mm")
            for j in range(4):
                x = 1530 - 165 + j * 110
                filled = j < nmove or (move and j == nmove and t > t_tilt)
                d2.rounded_rectangle([x - 46, 790, x + 46, 850], radius=16, fill=MOVE if filled else (60, 70, 96))
                if filled:
                    text(d2, (x, 820), "動く", 30, WHITE, anchor="mm")
            return im.convert("RGB")
        return frame, max(t_tilt + 1.1, t_lines[-1] + 0.6)
    return Scene(make)


# ---------- 研究が示すこと・判定 ----------
def evidence(narr):
    def make(alen, lead):
        rows = [("温めること", "温める", "表在温熱", 0.62, HOT, "中等度"), ("冷やすこと", "冷やす", "アイシング", 0.2, COLD, "不十分"),
                ("安静に", "動く", "安静にしすぎない", 0.7, MOVE, "あり")]
        ts = [at(narr, w, alen) for w, *_ in rows]

        def frame(t):
            im, d = base("④ 研究が示すこと")
            panel(d, (120, 130, 1800, 960))
            text(d, (W / 2, 210), "急性腰痛への根拠の強さ(イメージ)", 52, INK, anchor="mm")
            for i, ((_, lab, sub, v, c, word), t0) in enumerate(zip(rows, ts)):
                y = 360 + i * 200
                text(d, (200, y - 10), lab, 56, c, anchor="lm")
                text(d, (200, y + 50), sub, 30, SUB, heavy=False, anchor="lm")
                bx, bw = 560, 900
                d.rounded_rectangle([bx, y - 35, bx + bw, y + 35], radius=35, fill=(228, 230, 236))
                k = out_cubic(seg(t, t0, t0 + 0.8))
                if k > 0:
                    d.rounded_rectangle([bx, y - 35, bx + max(70, bw * v * k), y + 35], radius=35, fill=c)
                    text(d, (bx + bw + 40, y), word, 50, c, anchor="lm")
            k = popk(t, at(narr, "効かないと", alen))
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([560, 610, 1700, 680], radius=20, fill=(14, 19, 32))
                text(ld, (1130, 645), "×効かないと証明 → ○効くという根拠が乏しい", 34, YELLOW, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, ts[-1] + 0.9
    return Scene(make)


def why_heat(narr):
    def make(alen, lead):
        items = [("血の巡り", "血の巡りが良くなる", "痛みのもとが流れる"), ("筋肉", "筋肉がゆるむ", "こわばりが和らぐ"),
                 ("温かさ", "痛みの信号を和らげる", "温かさの感覚が働く")]
        ts = [at(narr, w, alen) for w, *_ in items]
        t_end = at(narr, "さっきの", alen)

        def frame(t):
            im, d = base("④ なぜ温めると効く？")
            for i, ((_, h, s), t0) in enumerate(zip(items, ts)):
                def draw(ld, i=i, h=h, s=s):
                    x = 340 + i * 620
                    ld.rounded_rectangle([x - 280, 200, x + 280, 700], radius=36, fill=(250, 248, 244), outline=HOT, width=10)
                    ld.ellipse([x - 110, 250, x + 110, 470], fill=HOT)
                    if i == 0:
                        ld.polygon([(x, 285), (x - 55, 380), (x, 435), (x + 55, 380)], fill=(220, 50, 50))
                    elif i == 1:
                        line(ld, [(x - 70 + j * 14, 360 + 25 * math.sin(j * 0.9)) for j in range(11)], WHITE, 14)
                    else:
                        line(ld, [(x + 20, 290), (x - 30, 370), (x + 20, 370), (x - 25, 445)], YELLOW, 14)
                        line(ld, [(x - 70, 300), (x + 70, 440)], WHITE, 12)
                    text(ld, (x, 560), h, fit(ld, h, 44, 520), INK, anchor="mm")
                    text(ld, (x, 630), s, 34, SUB, heavy=False, anchor="mm")
                pop(im, t, t0, draw)
            k = popk(t, t_end)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([260, 790, 1660, 920], radius=30, fill=(14, 19, 32))
                text(ld, (W / 2, 855), "→ さっきの「悪循環」を断ち切る", 56, YELLOW, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t_end + 0.8
    return Scene(make)


def verdict(narr):
    def make(alen, lead):
        t1, t2, t3 = at(narr, "軍配", alen), at(narr, "できる範囲", alen), at(narr, "新常識は", alen)

        def frame(t):
            im, d = base("⑤ 結論")
            text(d, (W / 2, 170), "判定", 80, TRIM, anchor="mm")
            lay = blank()
            balance(ImageDraw.Draw(lay), W / 2, 400, 18, 0.95)
            im.alpha_composite(lay)
            stamp(im, W / 2, 520, "軍配は「温める」！", popk(t, t1), color=HOT, size=110, angle=-6)

            def p2(ld):
                pill(ld, W / 2, 800, "＋ できる範囲で普段どおり動く", MOVE, size=50)
            pop(im, t, t2, p2)
            k = popk(t, t3)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([260, 880, 1660, 1030], radius=34, fill=WHITE)
                text(ld, (W / 2, 955), "新常識:温めて、動く", 84, RED, anchor="mm")
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t3 + 0.8
    return Scene(make)


def first_aid(narr):
    """なったばかりのときの対処(2026-12-11 追加)。4つの手順が順に出る。"""
    def make(alen, lead):
        steps = [("横向き", "いちばん楽な姿勢で休む", "横向きで膝を曲げる など", "pose"),
                 ("最初の", "最初の1〜2日は無理しない", "動けなくても大丈夫", "rest"),
                 ("痛み止め", "痛み止めも選択肢", "薬局で相談して市販薬を", "pill"),
                 ("少し動ける", "動けるようになったら少しずつ", "トイレ・家の中を歩く", "walk")]
        ts = [at(narr, w, alen) for w, *_ in steps]
        t_end = at(narr, "寝たきり", alen)

        def frame(t):
            im, d = base("⑤ なったばかりのときは？")
            for i, ((_, h, sub, ic), t0) in enumerate(zip(steps, ts)):
                def draw(ld, i=i, h=h, sub=sub, ic=ic):
                    y = 140 + i * 185
                    ld.rounded_rectangle([140, y, 1780, y + 160], radius=30, fill=(250, 248, 244))
                    ld.ellipse([170, y + 30, 270, y + 130], fill=MOVE if i == 3 else HOT)
                    text(ld, (220, y + 80), str(i + 1), 56, WHITE, anchor="mm")
                    cx, cy = 400, y + 80
                    if ic == "pose":   # 横向きで膝を曲げて寝る人
                        ld.ellipse([cx - 95, cy - 30, cx - 45, cy + 20], fill=(214, 228, 250), outline=INK, width=6)
                        line(ld, [(cx - 45, cy), (cx + 20, cy + 10), (cx + 50, cy - 25), (cx + 85, cy + 15)], INK, 12)
                        line(ld, [(cx - 110, cy + 40), (cx + 100, cy + 40)], REST, 10)
                    elif ic == "rest":
                        bed(ld, cx, cy - 10, 70)
                    elif ic == "pill":
                        ld.rounded_rectangle([cx - 70, cy - 28, cx + 70, cy + 28], radius=28, fill=WHITE, outline=INK, width=6)
                        ld.rounded_rectangle([cx - 70, cy - 28, cx, cy + 28], radius=28, fill=(120, 170, 230), outline=INK, width=6)
                    else:   # 足あと
                        for j, (fx, fy) in enumerate([(-70, 25), (-20, -20), (30, 25), (80, -20)]):
                            ld.ellipse([cx + fx - 18, cy + fy - 28, cx + fx + 18, cy + fy + 28], fill=MOVE)
                    text(ld, (520, y + 60), h, fit(ld, h, 56, 1220), INK, anchor="lm")
                    text(ld, (520, y + 122), sub, 34, SUB, heavy=False, anchor="lm")
                pop(im, t, t0, draw)
            k = popk(t, t_end)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                pill(ld, W / 2, 1000, "寝たきりを続けないことが、早く治るこつ", MOVE, size=46)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, t_end + 0.8
    return Scene(make)


def practice(narr):
    def make(alen, lead):
        tiles = [("温めるなら", "腰を温める", "カイロ・温熱シート・お風呂", HOT, "heat"),
                 ("低温やけど", "低温やけどに注意", "肌に直接貼らない/寝るときは外す", RED, "warn"),
                 ("冷やしたほう", "冷やして楽ならOK", "発症直後に短い時間・タオル越しで", COLD, "ice"),
                 ("楽に動ける", "動ける範囲で動く", "歩く・家事など普段の動作を続ける", MOVE, "walk")]
        ts = [at(narr, w, alen) for w, *_ in tiles]

        def frame(t):
            im, d = base("⑤ 実践のポイント")
            for i, ((_, h, s, c, ic), t0) in enumerate(zip(tiles, ts)):
                def draw(ld, i=i, h=h, s=s, c=c, ic=ic):
                    x = 130 + (i % 2) * 850
                    y = 150 + (i // 2) * 420
                    ld.rounded_rectangle([x, y, x + 810, y + 380], radius=34, fill=(250, 248, 244), outline=c, width=10)
                    icx, icy = x + 150, y + 190
                    if ic == "heat":
                        heat_pack(ld, icx, icy + 20, 85)
                    elif ic == "ice":
                        ice_pack(ld, icx, icy, 85)
                    elif ic == "warn":
                        ld.polygon([(icx, icy - 100), (icx - 100, icy + 80), (icx + 100, icy + 80)], fill=YELLOW, outline=INK)
                        text(ld, (icx, icy + 15), "！", 100, INK, anchor="mm")
                    else:
                        person(ld, icx, icy - 140, 280, fill=(214, 240, 226), step=True)
                    text(ld, (x + 300, y + 150), h, fit(ld, h, 54, 480), c if c != RED else RED, anchor="lm")
                    text(ld, (x + 300, y + 240), s, fit(ld, s, 32, 480), SUB, heavy=False, anchor="lm")
                pop(im, t, t0, draw)
            return im.convert("RGB")
        return frame, ts[-1] + 0.8
    return Scene(make)


def redflags(narr):
    flags = ["足のしびれ・力が入らない", "尿や便が出にくい・漏れる", "熱がある", "転倒・事故のあとから痛む", "夜通し痛む",
             "数週間たっても良くならない"]

    def make(alen, lead):
        t_end = at(narr, "自分で判断", alen)

        def frame(t):
            im, d = base("⑤ こんな時は早めに受診")
            panel(d, (120, 130, 1800, 960))
            text(d, (W / 2, 210), "ぎっくり腰以外の病気の可能性も", 54, INK, anchor="mm")
            for i, s in enumerate(flags):
                def draw(ld, i=i, s=s):
                    x = 200 + (i % 2) * 800
                    y = 340 + (i // 2) * 140
                    ld.ellipse([x, y - 40, x + 80, y + 40], fill=RED)
                    text(ld, (x + 40, y), "！", 50, WHITE, anchor="mm")
                    text(ld, (x + 110, y), s, fit(ld, s, 42, 640), INK, anchor="lm")
                pop(im, t, LEAD + alen * 0.08 * i, draw)
            k = popk(t, t_end)
            if k > 0:
                lay = blank()
                ld = ImageDraw.Draw(lay)
                pill(ld, W / 2, 850, "自分で判断せず、早めに医療機関へ", RED, size=56)
                paste_scaled(im, lay, k)
            return im.convert("RGB")
        return frame, max(t_end, LEAD + alen * 0.4) + 0.8
    return Scene(make)


def summary(narr):
    def make(alen, lead):
        t1, t2 = at(narr, "昔の", alen), at(narr, "今の", alen)

        def frame(t):
            im, d = base("まとめ")

            def old(ld):
                ld.rounded_rectangle([120, 220, 820, 820], radius=40, fill=(70, 78, 98), outline=REST, width=10)
                text(ld, (470, 320), "昔の常識", 60, (220, 224, 232), anchor="mm")
                text(ld, (470, 500), "安静にして", 84, WHITE, anchor="mm")
                text(ld, (470, 640), "冷やす", 110, COLD, anchor="mm")
            pop(im, t, t1, old)
            if t > t2:
                k = out_cubic(seg(t, t2, t2 + 0.4))
                d2 = ImageDraw.Draw(im)
                line(d2, [(860, 520), (860 + 160 * k, 520)], TRIM, 20)
                if k >= 1:
                    d2.polygon([(1040, 520), (1000, 480), (1000, 560)], fill=TRIM)

            def new(ld):
                ld.rounded_rectangle([1080, 180, 1820, 860], radius=40, fill=(250, 248, 244), outline=HOT, width=14)
                text(ld, (1450, 290), "今の新常識", 64, RED, anchor="mm")
                text(ld, (1450, 490), "温めて", 120, HOT, anchor="mm")
                text(ld, (1450, 680), "動く", 140, MOVE, anchor="mm")
            pop(im, t, t2 + 0.3, new)
            return im.convert("RGB")
        return frame, t2 + 1.1
    return Scene(make)


def breakfast(d, cx, cy, s):
    """朝ごはん(お茶わん+目玉焼き)。"""
    d.chord([cx - s * 1.6, cy - s * 0.8, cx - s * 0.2, cy + s * 0.8], 0, 180, fill=(250, 248, 244), outline=INK, width=LW)
    d.ellipse([cx - s * 1.45, cy - s * 0.35, cx - s * 0.35, cy + s * 0.15], fill=WHITE, outline=INK, width=6)
    d.ellipse([cx + s * 0.1, cy - s * 0.6, cx + s * 1.6, cy + s * 0.6], fill=WHITE, outline=INK, width=LW)
    d.ellipse([cx + s * 0.55, cy - s * 0.25, cx + s * 1.05, cy + s * 0.25], fill=YELLOW, outline=INK, width=6)


def next_ep(narr):
    def make(alen, lead):
        def frame(t):
            im, d = base()
            text(d, (W / 2, 200), "次回の論争", 70, TRIM, anchor="mm")
            k = out_back(seg(t, 0.3, 0.8))
            if k > 0:
                lay = blank()
                breakfast(ImageDraw.Draw(lay), W / 2, 470, 160)
                paste_scaled(im, lay, k)
            text(d, (W / 2, 760), "食べないと太る？ 抜いても平気？", 64, YELLOW, anchor="mm")
            text(d, (W / 2, 890), "朝ごはんは食べるべき？", 110, WHITE, anchor="mm")
            return im.convert("RGB")
        return frame, 0.9
    return Scene(make)


TOPICS = ["朝ごはんは食べるべき？", "塩は減らすほどいい？", "牛乳は体にいい？", "1日2リットルの水は必要？"]


def outro(narr):
    def make(alen, lead):
        def frame(t):
            im, d = base()
            k = out_back(seg(t, 0.2, 0.7))
            if k > 0:
                text(d, (W / 2, 220), "新常識クロニクル", int(120 * (0.5 + 0.5 * k)), WHITE, anchor="mm")
            a = seg(t, 0.6, 1.0)
            if a > 0:
                text(d, (W / 2, 340), "※一般的な健康情報です。症状が強い・長引くときは医療機関へ", 40,
                     tuple(int(TRIM[j] * a + 30 * (1 - a)) for j in range(3)), heavy=False, anchor="mm")
            for i, tp in enumerate(TOPICS):
                kk = seg(t, 1.2 + i * 0.35, 1.55 + i * 0.35)
                if kk <= 0:
                    continue
                x, y = (560 if i % 2 == 0 else 1360), 480 + (i // 2) * 110
                sc = 0.6 + 0.4 * out_back(kk)
                tw = d.textlength(tp, font=font(int(46 * sc))) + 60 * sc
                d.rounded_rectangle([x - tw / 2, y - 42 * sc, x + tw / 2, y + 42 * sc], radius=42 * sc, fill=(46, 58, 92))
                text(d, (x, y), tp, int(46 * sc), WHITE, anchor="mm")
            b = seg(t, 3.0, 3.5)
            if b > 0:
                sc = 0.6 + 0.4 * out_back(b)
                cx, cy = W / 2, 820
                bw, bh = 330 * sc, 62 * sc
                d.rounded_rectangle([cx - bw, cy - bh, cx + bw, cy + bh], radius=bh, fill=(220, 40, 40))
                text(d, (cx, cy), "チャンネル登録", int(64 * sc), WHITE, anchor="mm")
                text(d, (cx, cy + bh + 40 * sc), "高評価・コメントもよろしくお願いします", int(36 * sc), WHITE, heavy=False, anchor="mm")
            return im.convert("RGB")
        return frame, 3.6
    return Scene(make)


# ---------- 組み立て ----------
def build(sc):
    n = [narr for _, _, narr in sc]
    S = [hook(n[0]), title(n[1]), rules(n[2]), gikku(n[3]), origin(n[4]), nonspecific(n[5]), inflammation(n[6]),
         cycle(n[7]), two_sides(n[8])]
    S += [event_scene(n[9 + i], i) for i in range(len(EVENTS))]
    S += [evidence(n[20]), why_heat(n[21]), verdict(n[22]), first_aid(n[23]), practice(n[24]), redflags(n[25]),
          summary(n[26]), next_ep(n[27]), outro(n[28])]
    assert len(S) == len(sc), (len(S), len(sc))
    return S


def voices(sc):
    import hashlib
    import soundfile as sf
    out = []
    for name, _, narr in sc:
        key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(narr)}".encode()).hexdigest()[:12]
        path = os.path.join(OUT, "voice", f"{key}.wav")
        if not os.path.exists(path):
            sys.exit(f"声がありません({name})。先に scripts/gikkuri_voice.py を動かす")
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
            fn(min(anim, sec)).save(os.path.join(d, f"{i:02d}_{name.replace(' ', '_').replace(':', '_').replace('/', '_')}.png"))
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
    out = os.path.join(OUT, "gikkuri_draft.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(seg_dir)
    total = sum(p[3] for p in plan)
    print(f"done: {out}(約{int(total // 60)}分{int(total % 60):02d}秒)")


if __name__ == "__main__":
    sys.exit(main())
