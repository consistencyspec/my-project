"""私大法学部 偏差値ランキング20年(新常識クロニクル・学部別シリーズ 法学部編)。

  .venv/bin/python scripts/hougaku_story.py           -> output/hougaku_story/hougaku_story_draft.mp4(ナレーションつき・MiniMax 有料)
  .venv/bin/python scripts/hougaku_story.py --silent  -> output/hougaku_story/hougaku_story_silent.mp4(声なしの試作。場面の長さは文字数から推定)
  .venv/bin/python scripts/hougaku_story.py --script  -> content/hougaku_story.md(台本)だけ作り直す
  .venv/bin/python scripts/hougaku_story.py --voice   -> 声と台本だけ(映像は作らない)
  .venv/bin/python scripts/hougaku_story.py --stills  -> 各場面の最後の絵を output/hougaku_story/stills/ に書き出す(確認用)

魅力度ランキングの回(miryokudo_story.py)と同じ作り。早稲田・慶應は20年間ずっと1位・2位なので最初に除外し、
3位〜10位の8つの席を「番付ボード」で見せる。右の円グラフは、8つの席を関東・関西の大学がいくつ取ったか。
順位が入れ替わった大学は「その年、何があった？」の場面でイラストつきで紹介する。
最後に「推薦・内部進学の割合」を加味したランキングを出す。

!!! データ(SCORE・IPPAN)は仮の値。公開前に必ず実データに差し替える(research/shidai-hougaku-hensachi-2007-2026.md) !!!
"""
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import INK, PANEL, SUB, TRIM, W, H, WHITE, font, panel, stage, text  # noqa: E402
from motion import blank, out_back, out_cubic, seg, with_alpha  # noqa: E402
import coffee_war as cw  # noqa: E402
import coffee_story as cs  # noqa: E402
from coffee_story import WithAudio, chip, element_layers, pop_in, telop, words  # noqa: E402
import hougaku_art as art  # noqa: E402
import miryokudo_art as mart  # noqa: E402
from thumbnail import EPISODES, series_card  # noqa: E402
import narrate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "hougaku_story")
SCRIPT_MD = os.path.join(HERE, "..", "content", "hougaku_story.md")
EPISODE = "hougaku"
EPISODES.setdefault(EPISODE, ("私大法学部 ランキング推移20年史", "3位〜10位、その年 何があった？", "上がった大学", "下がった大学"))

narrate.MM_DICT += ["偏差値/へんさち", "圏外/けんがい", "上智/じょうち", "同志社/どうししゃ", "立命館/りつめいかん",
                    "関西学院/かんせいがくいん", "関西大/かんさいだい", "学習院/がくしゅういん", "青山学院/あおやまがくいん", "法政/ほうせい",
                    "明治/めいじ", "立教/りっきょう", "茗荷谷/みょうがだに", "多摩/たま", "相模原/さがみはら",
                    "法科大学院/ほうかだいがくいん", "司法試験/しほうしけん", "予備試験/よびしけん", "志願者/しがんしゃ",
                    "付属校/ふぞくこう", "内部進学/ないぶしんがく", "総合型選抜/そうごうがたせんばつ", "返り咲き/かえりざき",
                    "文京区/ぶんきょうく", "推定値/すいていち", "八王子/はちおうじ", "別格/べっかく", "下り坂/くだりざか", "8つ/やっつ"]
narrate.TEXT_READ += [("MARCH", "マーチ"), ("トップ10", "トップテン"), ("20年間", "二十年間"), ("20年", "二十年"),
                      ("下が", "さが"), ("下げ", "さげ"), ("2校", "にこう"), ("1つ", "ひとつ"), ("2つ", "ふたつ"),
                      ("1、2年生", "いち、にねんせい"), ("約48%", "やく、よんじゅうはちパーセント"),
                      ("約25%", "やく、にじゅうごパーセント"), ("10%", "じゅっパーセント"), ("何位", "なんい")]
narrate.TEXT_READ += [(f"{n}位", narrate.kana(n) + "い") for n in range(13, 0, -1)]
# 偏差値の小数(66.5 など)は かなで
for v in (67, 66.5, 66, 65.5, 65, 64.5, 64, 63.5, 63, 62.5, 62, 61.5, 61, 60.5, 60):
    s = f"{v:g}"
    narrate.TEXT_READ.append((s, narrate.decimal_kana(s) if "." in s else narrate.kana(int(v))))
narrate.TEXT_READ.sort(key=lambda p: -len(p[0]))

# ---------- データ(仮の値。要差し替え) ----------
# 河合塾のボーダー偏差値(法学部 法律学科・一般方式)を想定した「目安」。2.5刻みの実データでは同じ値が多くなるので、
# 実データに差し替えたら、同じ値は同じ順位として扱う(ranks() がそうなっている)。
REGIONS = [("関東", (62, 120, 220)), ("関西", (240, 128, 40))]
REGION_OF = {"上智": "関東", "中央": "関東", "明治": "関東", "立教": "関東", "青山学院": "関東", "法政": "関東", "学習院": "関東",
             "同志社": "関西", "立命館": "関西", "関西学院": "関西", "関西大": "関西", "早稲田": "関東", "慶應": "関東"}
COLOR = dict(REGIONS)


def pw(spec):
    out = {}
    for a, b, v in spec:
        for y in range(a, b + 1):
            out[y] = v
    return out


SCORE = {
    "上智": pw([(2007, 2012, 66), (2013, 2016, 66.5), (2017, 2020, 67), (2021, 2022, 64.5), (2023, 2026, 65)]),
    "中央": pw([(2007, 2008, 66), (2009, 2010, 65), (2011, 2014, 64), (2015, 2015, 63.5), (2016, 2017, 64.5), (2018, 2020, 65),
              (2021, 2022, 64.5), (2023, 2023, 66), (2024, 2026, 66.5)]),
    "明治": pw([(2007, 2009, 63), (2010, 2010, 64), (2011, 2013, 64.5), (2014, 2016, 65), (2017, 2022, 66), (2023, 2026, 65.5)]),
    "立教": pw([(2007, 2010, 62.5), (2011, 2015, 63.5), (2016, 2020, 65), (2021, 2026, 64.5)]),
    "同志社": pw([(2007, 2012, 64), (2013, 2015, 63.5), (2016, 2020, 64.5), (2021, 2026, 64)]),
    "青山学院": pw([(2007, 2012, 61), (2013, 2015, 62.5), (2016, 2020, 64), (2021, 2021, 62), (2022, 2026, 63)]),
    "法政": pw([(2007, 2012, 59), (2013, 2015, 60), (2016, 2020, 62.5), (2021, 2026, 61.5)]),
    "学習院": pw([(2007, 2010, 61), (2011, 2015, 60), (2016, 2020, 61), (2021, 2026, 59.5)]),
    "関西学院": pw([(2007, 2010, 60), (2011, 2015, 59), (2016, 2020, 59.5), (2021, 2026, 57.5)]),
    "関西大": pw([(2007, 2015, 59.5), (2016, 2020, 60.5), (2021, 2026, 60)]),
    "立命館": pw([(2007, 2010, 60.5), (2011, 2015, 60), (2016, 2020, 60.5), (2021, 2026, 59)]),
}
UNIVS = list(SCORE)
YEARS = list(range(2007, 2027))
SEATS = 8          # 3位〜10位
FIRST = 3

# 法学部の入学者のうち、一般入試(共通テスト利用を含む)で入った人の割合(%)。仮の値。要差し替え
IPPAN = {"中央": 55, "明治": 70, "上智": 50, "立教": 55, "同志社": 55, "青山学院": 50, "法政": 55, "関西大": 50,
         "学習院": 55, "立命館": 45, "関西学院": 40}


def rc(u):
    return COLOR[REGION_OF[u]]


def ranks_all(year):
    """{大学: 順位}(3位から。同じ値は同じ順位)。"""
    return {u: FIRST + sum(1 for v in UNIVS if SCORE[v][year] > SCORE[u][year]) for u in UNIVS}


def board(year):
    """その年の3位〜10位(同じ値は前の年の並びを優先)。"""
    prev = BOARD_CACHE.get(year - 1, UNIVS)
    order = sorted(UNIVS, key=lambda u: (-SCORE[u][year], prev.index(u) if u in prev else 99))
    r = ranks_all(year)
    return [u for u in order if r[u] < FIRST + SEATS]


BOARD_CACHE = {}
for _y in YEARS:
    BOARD_CACHE[_y] = sorted(UNIVS, key=lambda u: (-SCORE[u][_y], BOARD_CACHE.get(_y - 1, UNIVS).index(u)))
BOARD = {y: board(y) for y in YEARS}


def ranks(year):
    r = ranks_all(year)
    return {u: r[u] for u in BOARD[year]}


def badge(year, u):
    if year == YEARS[0]:
        return "", INK
    prev = ranks(year - 1)
    if u in prev:
        d = prev[u] - ranks(year)[u]
        if d > 0:
            return f"↑{d}", (60, 165, 105)
        if d < 0:
            return f"↓{-d}", (62, 120, 220)
        return "", INK
    seen = any(u in BOARD[y] for y in YEARS if y < year)
    return ("復帰", TRIM) if seen else ("初登場", (220, 50, 50))


def dropped(year):
    if year == YEARS[0]:
        return []
    return [u for u in BOARD[year - 1] if u not in BOARD[year]]


def counts(year):
    return [sum(1 for u in BOARD[year] if REGION_OF[u] == r) for r, _ in REGIONS]


def shares(year):
    n = len(BOARD[year])
    return [c / n for c in counts(year)]


# ---------- 番付ボード+円グラフ ----------
PX0, PY0, PX1, PY1 = 80, 120, 1000, 1010
PIE_C, PIE_R = (1450, 500), 250


def row_y(i, n):
    h = 86 if n <= 8 else 78
    return 255 + i * h + h / 2, h


def draw_row(d, y, h, rank, u, bdg, year, scale=1.0):
    c = rc(u)
    tint = tuple(int(255 - (255 - v) * 0.16) for v in c)
    x0, x1 = PX0 + 40, PX1 - 40
    hh = (h - 12) / 2 * scale
    d.rounded_rectangle([x0, y - hh, x1, y + hh], radius=hh, fill=tint)
    d.rounded_rectangle([x0, y - hh, x0 + 22, y + hh], radius=8, fill=c)
    r = 30 * scale
    rx = x0 + 78
    d.ellipse([rx - r, y - r, rx + r, y + r], fill=INK)
    text(d, (rx, y), str(rank), int(32 * scale), WHITE, anchor="mm")
    text(d, (rx + 56, y), u, int(50 * scale), INK, anchor="lm")
    text(d, (x0 + 560, y), f"{SCORE[u][year]:g}", int(46 * scale), INK, anchor="rm")
    if bdg[0]:
        s, col = bdg
        bx = x1 - 26
        if s in ("初登場", "復帰"):
            tw = d.textlength(s, font=font(32)) + 36
            d.rounded_rectangle([bx - tw, y - 26, bx, y + 26], radius=26, fill=col)
            text(d, (bx - tw / 2, y), s, 32, WHITE, anchor="mm")
        else:
            text(d, (bx, y), s, 44, col, anchor="rm")


def draw_pie(d, fr, cnt=None):
    cx, cy = PIE_C
    r = PIE_R
    d.ellipse([cx - r - 10, cy - r - 10, cx + r + 10, cy + r + 10], fill=(14, 19, 32))
    a = -90.0
    for (name, col), f in zip(REGIONS, fr):
        if f <= 0.001:
            continue
        b = a + f * 360
        d.pieslice([cx - r, cy - r, cx + r, cy + r], a, b, fill=col, outline=PANEL, width=6)
        if cnt is not None and f > 0.06:
            m = math.radians((a + b) / 2)
            text(d, (cx + math.cos(m) * r * 0.62, cy + math.sin(m) * r * 0.62), f"{round(f * 100)}%", 40, WHITE, anchor="mm")
        a = b
    d.ellipse([cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3], fill=(27, 36, 58))
    text(d, (cx, cy), "8席", 38, WHITE, anchor="mm")


def legend(d, cnt):
    for i, ((name, col), n) in enumerate(zip(REGIONS, cnt)):
        x = 1250 + i * 400
        y = 840
        d.rounded_rectangle([x - 175, y - 32, x + 175, y + 32], radius=32, fill=col)
        text(d, (x - 150, y), name, 40, WHITE, anchor="lm")
        if n is not None:
            text(d, (x + 150, y), f"{n}校", 42, WHITE, anchor="rm")


def board_static(year):
    im, d = stage()
    panel(d, (PX0, PY0, PX1, PY1))
    chip(d, PX0 + 150, 190, f"{year}年", INK, 50)
    text(d, (PX0 + 285, 190), "3位〜10位", 44, SUB, anchor="lm")
    text(d, (PX0 + 600, 190), "偏差値", 30, SUB, heavy=False, anchor="rm")
    text(d, (1450, 150), "1位・2位(除外):早稲田・慶應", 36, TRIM, anchor="mm")
    text(d, (PX1 - 30, PY1 - 26), "※偏差値はチャンネルの推定値(実際の値ではありません)", 24, SUB, heavy=False, anchor="rm")
    return im


def year_maker(year):
    base = board_static(year)
    prev = BOARD.get(year - 1)
    cur = BOARD[year]
    n = len(cur)
    drops = dropped(year)
    rk = ranks(year)
    prk = ranks(year - 1) if prev else {}

    def frame(t):
        im = base.copy()
        d = ImageDraw.Draw(im)
        k = out_cubic(seg(t, 0.3, 1.3))
        if prev:
            for i, u in enumerate(prev):
                if u in cur:
                    continue
                a = 1 - seg(t, 0.2, 0.9)
                if a <= 0:
                    continue
                y0, h = row_y(i, len(prev))
                draw_row(d, y0 + seg(t, 0.2, 0.9) * 120, h, prk[u], u, ("", INK), year - 1, scale=max(0.5, a))
        for i, u in enumerate(cur):
            y1, h = row_y(i, n)
            yr = year if t > 0.8 or not prev else year - 1
            if prev and u in prev:
                y0, _ = row_y(prev.index(u), len(prev))
                draw_row(d, y0 + (y1 - y0) * k, h, rk[u] if t > 0.8 else prk[u], u, badge(year, u) if t > 1.3 else ("", INK), yr)
            else:
                kk = seg(t, 0.6 + 0.1 * i, 1.1 + 0.1 * i) if prev else seg(t, 0.2 + 0.16 * i, 0.6 + 0.16 * i)
                if kk <= 0:
                    continue
                draw_row(d, y1, h, rk[u], u, badge(year, u) if t > 1.3 else ("", INK), year, scale=0.6 + 0.4 * out_back(kk))
        f0 = shares(year - 1) if prev else [0.5, 0.5]
        f1 = shares(year)
        q = out_cubic(seg(t, 0.3, 1.3)) if prev else out_cubic(seg(t, 0.2, 1.4))
        fr = [a + (b - a) * q for a, b in zip(f0, f1)]
        draw_pie(d, fr, cnt=counts(year) if q >= 1 else None)
        legend(d, counts(year) if q >= 1 else [None] * 2)
        if drops and t > 1.3:
            a = seg(t, 1.3, 1.7)
            text(d, (1450, 975), "圏外へ ↓ " + "・".join(drops), 40, tuple(int(200 * a + 27 * (1 - a)) for _ in range(3)), anchor="mm")
        return im.convert("RGB")
    return frame, 2.2


# ---------- 「その年、何があった？」 ----------
def spot_frames(year, univ, heading, tl, elements):
    base = stage()[0].convert("RGBA")
    lay = blank()
    d = ImageDraw.Draw(lay)
    panel(d, (90, 130, 1830, 1000))
    chip(d, 240, 205, f"{year}年", INK, 42)
    c = rc(univ) if univ in REGION_OF else (220, 50, 50)
    tw = d.textlength(univ, font=font(42)) + 50
    d.rounded_rectangle([360, 205 - 36, 360 + tw, 205 + 36], radius=36, fill=c)
    text(d, (360 + tw / 2, 205), univ, 42, WHITE, anchor="mm")
    text(d, (420 + tw, 205), heading, 46, INK, anchor="lm")
    text(d, (1780, 205), "その年、何があった？", 34, SUB, heavy=False, anchor="rm")
    layers = element_layers(elements)
    tlay = blank()
    telop(ImageDraw.Draw(tlay), tl)

    def frame(t):
        im = base.copy()
        k = out_cubic(seg(t, 0.0, 0.4))
        im.alpha_composite(lay, (0, int((1 - k) * 60)))
        if k >= 1:
            pop_in(im, layers, t, start=0.3, step=0.35)
            a = seg(t, 0.4, 0.8)
            if a > 0:
                im.alpha_composite(with_alpha(tlay, a), (0, int((1 - a) * 20)))
        return im.convert("RGB")
    return frame, 0.3 + len(layers) * 0.35 + 0.6


def A(f, *args, **kw):
    return lambda d: f(d, *args, **kw)


def W_(cx, cy, s, size=56, color=INK):
    return lambda d: words(d, cx, cy, s, size, color)


RED = (220, 50, 50)
UP = (60, 165, 105)
DOWN = (62, 120, 220)

# ---------- 場面 ----------
# ("year", 年, ナレーション) / ("spot", 年, 大学, 見出し, テロップ, [要素], ナレーション)
# !!! 年ごとのナレーションは仮データ(SCORE)に合わせて書いてある。データを差し替えたら、ここも書き直す !!!
SCENES = [
    ("hook", "私立大学の法学部。トップは早稲田と慶應。この2校は、20年間ずっと別格です。でも、それに続く3位から10位は、ランキングの順位が何度も入れ替わってきました。"),
    ("title", "法学部のランキングが動いた年、その大学では何が起きていたのか。新常識クロニクル、今日のテーマは「私大法学部、ランキング推移20年史」です。"),
    ("basis", "最初に、大事なお断りです。この動画の偏差値は、実際に発表された値ではなく、チャンネルの推定値です。予備校の偏差値は毎年発表されますが、20年前までさかのぼった値は、ネット上にほとんど残っておらず、残っていても、予備校のデータによって数値がばらばらです。そこで、司法試験の合格率、志願者の数、キャンパスの移転、定員や入試のルールの変更といった、実際に起きた出来事と、よく知られている大きな流れをもとに、20年分の動きを再現しました。細かい数字よりも、大学どうしが入れ替わる流れに注目してください。"),
    ("top2", "使うのは、各大学の法学部、法律学科の、一般入試の偏差値です。早稲田と慶應は、ずっと1位と2位なので、今回は除外。3位から10位の、8つの席に注目します。同じ偏差値のときは、ランキングでも同じ位置に並べています。"),
    ("legend", "見方はかんたん。左が3位から10位の番付と偏差値。右の円グラフは、8つの席を、関東と関西の大学が、いくつずつ取ったかです。関東は青、関西はオレンジです。"),
    ("year", 2007, "それでは、行ってみましょう！ 2007年、最初の顔ぶれです。3位は上智と中央が並び、5位に同志社。そして明治、立教、青山学院、学習院、立命館。司法試験の名門、中央が、まだトップを争っていた時代です。"),
    ("year", 2008, "2008年は、大きな動きはありません。"),
    ("year", 2009, "2009年。中央が上智に離され、4位へ。ここから中央の、苦しい時代が始まります。"),
    ("spot", 2009, "中央", "司法試験の合格率が下がる", "2006年 新しい司法試験が始まる。合格率は約48%から、2010年には約25%に",
     [A(art.scales, 480, 520, 360, tilt=0.6), A(art.chart, 960, 540, 380, [0.95, 0.75, 0.55, 0.4, 0.35]),
      W_(1460, 470, "約48%→約25%", 72, DOWN), W_(1460, 600, "2006年→2010年", 52)],
     "2004年に法科大学院ができ、2006年から、新しい司法試験が始まりました。最初の合格率は約48%。それが2010年には、約25%まで下がります。法律家への道は、思ったより険しい。法学部を選ぶ受験生の目が、厳しくなっていきました。"),
    ("year", 2010, "2010年。明治が一つ上がって、同志社と並ぶ5位に。"),
    ("spot", 2010, "明治", "志願者数 日本一", "2010年度の入試で、明治大学が志願者数で初めて全国1位に",
     [A(art.crowd, 560, 560, 520), A(mart.medal, 1040, 520, 220, "1位"), W_(1460, 470, "志願者数 日本一", 70, RED),
      W_(1460, 600, "早稲田を抜いた", 56)],
     "この年の入試で、明治大学は、志願者の数で、初めて日本一になりました。早稲田を抜いたんです。ここから明治は、受験生の人気を集め続けます。"),
    ("year", 2011, "2011年。明治が中央を抜いて、4位に上がります。中央は同志社と並んで5位。法律の名門が、明治に逆転されました。"),
    ("spot", 2011, "中央", "予備試験が始まる", "2011年 司法試験の予備試験が始まる。法科大学院に行かなくても受験できる道",
     [A(art.exam, 520, 540, 380, "予備試験"), A(art.building, 980, 560, 360, "法科大学院"), W_(1460, 470, "4位→5位", 80, DOWN),
      W_(1460, 600, "明治に逆転される", 56)],
     "この年、司法試験の予備試験が始まりました。法科大学院に行かなくても、司法試験を受けられる道です。法科大学院の人気は、さらに落ちていきます。"),
    ("year", 2012, "2012年は、動きなし。"),
    ("year", 2013, "2013年。立教が同志社と並んで6位へ。そして法政が初めてトップ10に入り、立命館が圏外へ。"),
    ("spot", 2013, "青山学院", "青山キャンパスに集約", "2013年4月 文系の学部を東京・渋谷の青山キャンパスに集めた",
     [A(art.building, 560, 540, 440, "青山キャンパス"), A(art.train, 1060, 600, 360), W_(1480, 470, "61→62.5", 80, UP),
      W_(1480, 600, "4年間 渋谷で", 56)],
     "同じ年の春、青山学院大学は、文系の学部を、渋谷の青山キャンパスに集めました。それまで1、2年生は、神奈川県の相模原で学んでいたんです。4年間、渋谷で学べる。青山学院の偏差値は、この年に上がりました。"),
    ("year", 2014, "2014年。明治が65まで上がり、上智を追いかけます。"),
    ("year", 2015, "2015年。中央は63.5まで下がり、立教、同志社と並ぶ5位に。"),
    ("spot", 2015, "中央", "法科大学院の募集停止", "学生が集まらない法科大学院が、次々と募集をやめていった",
     [A(art.building, 540, 540, 400, "法科大学院"), W_(540, 790, "募集停止", 60, RED), A(art.chart, 1020, 540, 340, [0.9, 0.7, 0.5, 0.35, 0.25]),
      W_(1480, 520, "63.5", 96, DOWN)],
     "この頃、学生が集まらない法科大学院が、次々と募集をやめていきました。法律家を目指す道そのものが、揺らいでいた時期です。"),
    ("year", 2016, "2016年。ここで一気に動きます。立教が65に上がって明治と並び、中央を抜きました。青山学院と法政も大きく上がり、MARCHが、そろって難しくなります。"),
    ("spot", 2016, "立教", "私大の定員が厳しく", "2016年度から 大都市の私大が定員を超えて入学させると、補助金が出なくなる基準を段階的に厳しく",
     [A(art.gate, 520, 560, 400, "定員"), A(art.crowd, 1000, 580, 420), W_(1480, 470, "合格者が減る", 66, RED),
      W_(1480, 600, "偏差値が上がる", 66, UP)],
     "理由の一つは、国のルールの変更です。大都市の私立大学が、定員より多く入学させると、補助金がもらえなくなる。その基準が、2016年から、段階的に厳しくなりました。合格者が減って、偏差値が上がったんです。"),
    ("year", 2017, "2017年。上智が67、明治が66。上の大学も、そろって上がりました。"),
    ("year", 2018, "2018年。中央が65に戻し、立教と並んで5位。中央の落ち込みが、ようやく止まります。"),
    ("year", 2019, "2019年は、動きなし。"),
    ("year", 2020, "2020年も、同じ並び。新型コロナの流行が始まった年です。"),
    ("year", 2021, "2021年。大きく動きます。上智が67から64.5に下がり、明治が、初めて3位に。青山学院も下がり、学習院が圏外へ。代わりに関西大学が、初めてトップ10に入りました。"),
    ("spot", 2021, "上智", "入試の形が変わった", "2021年 共通テストが始まる。上智は英語の外部試験や共通テストを使う入試に。早稲田法学部も共通テスト必須に",
     [A(art.exam, 520, 540, 380, "共通テスト"), A(art.scales, 960, 520, 340, tilt=-0.5), W_(1460, 470, "67→64.5", 80, DOWN),
      W_(1460, 600, "明治が3位に", 56, UP)],
     "この年から、大学入学共通テストが始まりました。上智大学は、一般入試を大きく変え、英語の外部試験や、共通テストを使う形にしました。早稲田の法学部も、共通テストを必須にしています。入試の形が変わると、偏差値も動きます。"),
    ("year", 2022, "2022年。青山学院が63に戻します。"),
    ("year", 2023, "そして2023年。中央が66に上がり、15年ぶりに3位へ返り咲きます！"),
    ("spot", 2023, "中央", "法学部が都心へ", "2023年4月 法学部が八王子市の多摩キャンパスから、文京区の茗荷谷キャンパスへ",
     [A(art.building, 520, 540, 420, "茗荷谷キャンパス"), A(art.train, 1000, 600, 360), W_(1480, 470, "4位→3位", 84, UP),
      W_(1480, 600, "約45年ぶりの都心", 56)],
     "この年の春、中央大学の法学部は、八王子市の多摩キャンパスから、東京の文京区、茗荷谷キャンパスに移りました。駅から近い、都心のキャンパスです。法学部が多摩に移ってから、およそ45年ぶりの都心回帰でした。"),
    ("year", 2024, "2024年。中央は66.5まで上がり、3位を固めます。"),
    ("year", 2025, "2025年は、動きなし。"),
    ("year", 2026, "そして最新の2026年。3位は中央、4位明治、5位上智。20年前とは、ずいぶん違う顔ぶれになりました。"),

    ("lines", "長い目でみると、中央は3位から5位へ落ちて、また3位へ。明治はじわじわと上がり、上智は2021年を境に下がりました。"),
    ("law", "偏差値が動いた年をみると、司法試験の制度、キャンパスの場所、そして入試のルールが、よく重なっていました。"),
    ("ippan", "ただし、偏差値には、大きな落とし穴があります。偏差値が表すのは、一般入試で入る人だけ。今の私立大学では、推薦や総合型選抜、付属校からの内部進学で入る人が、半分を超えています。法学部でも、一般入試で入る人の割合は、大学によって大きく違うんです。"),
    ("kami", "そこで最後に、推薦と内部進学の割合を加味してみます。推薦と内部進学の割合が10%増えるごとに、偏差値から1を引く、チャンネル独自の計算です。すると、一般入試の割合が高い明治が、中央を逆転。トップに立ちました。"),
    ("summary", "今日のまとめです。早稲田と慶應は20年間別格。中央は、司法試験の不人気で一度下がり、都心への移転で3位に戻りました。そして推薦と内部進学を加味すると、明治がトップ。偏差値だけでは、大学の難しさは測れません。",
     ["早稲田と慶應", "中央は", "推薦と内部進学"]),
    ("points", "POINTS"),   # ナレーションは points_narration() がデータから作る
    ("next", "次回は、学部別シリーズの第2弾、経済学部編。法学部とは、まったく違うドラマがありました。"),
    ("outro", "新常識クロニクルでは、これからも、ランキングや常識の移り変わりを、データで追いかけていきます。あなたの母校、あなたの志望校は、何位でしたか？ ぜひコメントで教えてください。チャンネル登録と高評価も、よろしくお願いします！"),
]


# ---------- 冒頭・説明・振り返りの画面 ----------
def podium(d, cx, base, names, k=(1, 1), gray=False):
    spec = [(-180, 240, "2", 1), (180, 320, "1", 0)]
    for dx, h, no, idx in spec:
        kk = k[idx]
        if kk <= 0:
            continue
        hh = h * (0.4 + 0.6 * out_back(kk))
        col = (150, 154, 166) if gray else (TRIM if no == "1" else (220, 224, 232))
        d.rounded_rectangle([cx + dx - 150, base - hh, cx + dx + 150, base], radius=18, fill=col)
        text(d, (cx + dx, base - hh + 60), no, 80, INK if not gray else (90, 94, 106), anchor="mm")
        text(d, (cx + dx, base - hh - 50), names[idx], 64, WHITE if not gray else (150, 154, 166), anchor="mm")


def at_maker(narr, keys, draw, tail=0.6):
    def make(alen, lead):
        times = [lead + narr.index(k) / len(narr) * alen - 0.15 for k in keys]

        def frame(t):
            return draw(t, times)
        return frame, times[-1] + tail
    return WithAudio(make)


def stamp(d, cx, cy, s, label, k, color=RED, size=72):
    sc = 1.5 - 0.5 * out_back(k)
    w = d.textlength(label, font=font(size)) / 2 + 50
    hh = size * 0.92
    d.rounded_rectangle([cx - w * sc, cy - hh * sc, cx + w * sc, cy + hh * sc], radius=22 * sc, fill=color, outline=WHITE,
                        width=max(3, int(7 * sc)))
    text(d, (cx, cy), label, int(size * sc), WHITE, anchor="mm")


def hook_draw(t, ts):
    im, d = stage()
    k = [seg(t, ts[0], ts[0] + 0.4), seg(t, ts[0] + 0.3, ts[0] + 0.7)]
    podium(d, W / 2, 760, ("早稲田", "慶應"), k)
    s = seg(t, ts[1], ts[1] + 0.4)
    if s > 0:
        stamp(d, W / 2, 230, 1, "20年間 別格", s)
    s2 = seg(t, ts[2], ts[2] + 0.4)
    if s2 > 0:
        chip(d, W / 2, 900, "3位〜10位は 何度も入れ替わる", (62, 120, 220), int(54 * (0.6 + 0.4 * out_back(s2))))
    return im


def top2_draw(t, ts):
    im, d = stage()
    a = seg(t, ts[0], ts[0] + 0.4)
    if a > 0:
        text(d, (W / 2, 140), "法学部 法律学科・一般入試の偏差値", 50, TRIM, anchor="mm")
        text(d, (W / 2, 215), "20年分の傾向をもとにした チャンネルの推定値で再現", 40, WHITE, heavy=False, anchor="mm")
    k1 = seg(t, ts[1], ts[1] + 0.4)
    gray = t >= ts[2]
    podium(d, W / 2, 700, ("早稲田", "慶應"), (k1, k1), gray=gray)
    s = seg(t, ts[2], ts[2] + 0.4)
    if s > 0:
        stamp(d, W / 2, 560, 1, "今回は除外", s)
    s2 = seg(t, ts[3], ts[3] + 0.3)
    if s2 > 0:
        for i in range(SEATS):
            kk = seg(t, ts[3] + i * 0.12, ts[3] + i * 0.12 + 0.35)
            if kk <= 0:
                continue
            sc = 0.6 + 0.4 * out_back(kk)
            x = W / 2 + (i - 3.5) * 190
            d.rounded_rectangle([x - 80 * sc, 880 - 60 * sc, x + 80 * sc, 880 + 60 * sc], radius=20 * sc, fill=WHITE)
            text(d, (x, 880), f"{3 + i}位", int(48 * sc), INK, anchor="mm")
    return im


BASIS_ITEMS = [("なぜ推定値？", "20年前までの偏差値はネットにほとんど残っておらず 予備校ごとに数値もバラバラ", (62, 120, 220)),
               ("もとにしたもの", "司法試験の合格率・志願者数・キャンパス移転・定員/入試ルールの変更", INK),
               ("見てほしいところ", "細かい数字より 大学どうしの入れ替わりの流れ", RED)]


def basis_draw(t, ts):
    im, d = stage()
    panel(d, (140, 130, 1780, 990))
    k0 = seg(t, ts[0], ts[0] + 0.4)
    if k0 > 0:
        text(d, (960, 225), "この動画の偏差値は「チャンネルの推定値」です", 58, RED, anchor="mm")
        text(d, (960, 300), "実際に発表された値ではありません", 40, SUB, heavy=False, anchor="mm")
    for i, (a, b, c) in enumerate(BASIS_ITEMS):
        k = seg(t, ts[1 + i], ts[1 + i] + 0.4)
        if k <= 0:
            continue
        y = 380 + i * 190
        sc = 0.7 + 0.3 * out_back(k)
        d.rounded_rectangle([220, y, 1700, y + 150], radius=75, fill=(240, 236, 228))
        d.ellipse([245, y + 30, 335, y + 120], fill=c)
        text(d, (290, y + 75), str(i + 1), 50, WHITE, anchor="mm")
        text(d, (370, y + 45), a, int(36 * sc), c, anchor="lm")
        size = int(min(44, 44 * 1280 / max(1, d.textlength(b, font=font(44)))) * sc)
        text(d, (370, y + 105), b, size, INK, anchor="lm")
    return im


def legend_draw(t, ts):
    y0 = YEARS[0]
    im = board_static(y0)
    d = ImageDraw.Draw(im)
    for i, u in enumerate(BOARD[y0]):
        y, h = row_y(i, len(BOARD[y0]))
        k = seg(t, ts[0] + i * 0.1, ts[0] + i * 0.1 + 0.35)
        if k > 0:
            draw_row(d, y, h, ranks(y0)[u], u, ("", INK), y0, scale=0.6 + 0.4 * out_back(k))
    q = out_cubic(seg(t, ts[1], ts[1] + 1.0))
    if q > 0:
        draw_pie(d, [a * q + 0.5 * (1 - q) for a in shares(y0)], cnt=counts(y0) if q >= 1 else None)
    shown = [counts(y0)[i] if t >= ts[2 + i] else None for i in range(2)]
    legend(d, [n if n is not None else None for n in shown]) if any(n is not None for n in shown) else None
    return im


LINE_UNIVS = [("中央", (220, 80, 80)), ("明治", (150, 95, 200)), ("上智", (60, 165, 105))]


def lines_draw(t, ts):
    im, d = stage()
    panel(d, (120, 130, 1800, 1000))
    text(d, (W / 2, 195), "偏差値の移り変わり(2007〜2026年・推定値)", 52, INK, anchor="mm")
    gx0, gx1, gy0, gy1 = 300, 1650, 280, 880
    lo, hi = 62, 68

    def ypos(v):
        return gy1 - (v - lo) / (hi - lo) * (gy1 - gy0)

    for v in range(lo, hi + 1):
        y = ypos(v)
        d.line([(gx0, y), (gx1, y)], fill=(225, 222, 214), width=3)
        text(d, (gx0 - 30, y), str(v), 32, SUB, heavy=False, anchor="rm")
    n = len(YEARS)
    for i, y in enumerate(YEARS):
        if (y - YEARS[0]) % 3 == 0 or y == YEARS[-1]:
            text(d, (gx0 + i * (gx1 - gx0) / (n - 1), gy1 + 50), str(y), 30, SUB, heavy=False, anchor="mm")
    for j, (u, col) in enumerate(LINE_UNIVS):
        k = seg(t, ts[j], ts[j] + 1.6)
        if k <= 0:
            continue
        upto = k * (n - 1)
        pts = [(gx0 + i * (gx1 - gx0) / (n - 1), ypos(SCORE[u][y])) for i, y in enumerate(YEARS) if i <= upto + 1e-6]
        if len(pts) >= 2:
            d.line(pts, fill=col, width=12, joint="curve")
        for x, y in pts:
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=col)
        x, y = pts[-1]
        d.rounded_rectangle([x + 16, y - 30, x + 16 + d.textlength(u, font=font(36)) + 30, y + 30], radius=30, fill=col)
        text(d, (x + 31, y), u, 36, WHITE, anchor="lm")
    return im


def law_draw(t, ts):
    im, d = stage()
    panel(d, (120, 130, 1800, 1000))
    text(d, (W / 2, 200), "偏差値が動いた年に よく重なっていたもの", 52, INK, anchor="mm")
    cols = [(380, "司法試験の制度", "中央 2009〜2015", lambda dd, x, y: art.scales(dd, x, y, 340, tilt=0.5)),
            (960, "キャンパスの場所", "青学 2013・中央 2023", lambda dd, x, y: art.building(dd, x, y, 380)),
            (1540, "入試のルール", "定員 2016・共通テスト 2021", lambda dd, x, y: art.exam(dd, x, y, 330, "入試"))]
    layers = []
    for i, (x, name, ex, f) in enumerate(cols):
        k = seg(t, ts[i], ts[i] + 0.45)
        if k <= 0:
            continue
        lay = blank()
        f(ImageDraw.Draw(lay), x, 470)
        sc = 0.6 + 0.4 * out_back(k)
        box = lay.getbbox()
        if box:
            crop = lay.crop(box)
            w_, h_ = crop.size
            crop = crop.resize((max(1, int(w_ * sc)), max(1, int(h_ * sc))))
            layers.append((crop, ((box[0] + box[2]) // 2 - crop.size[0] // 2, (box[1] + box[3]) // 2 - crop.size[1] // 2)))
        text(d, (x, 720), name, 54, RED, anchor="mm")
        text(d, (x, 800), ex, 36, SUB, heavy=False, anchor="mm")
    im = im.convert("RGBA")
    for crop, xy in layers:
        im.alpha_composite(crop, xy)
    return im.convert("RGB")


LAST = YEARS[-1]


def kami_score(u):
    """推薦・内部進学の割合が10%増えるごとに偏差値から1を引く(チャンネル独自の目安)。"""
    return SCORE[u][LAST] - (100 - IPPAN[u]) / 10


def bars_draw(t, ts, mode):
    """mode="ippan": 一般入試の割合 / "kami": 加味したランキング。"""
    im, d = stage()
    panel(d, (160, 120, 1760, 1010))
    if mode == "ippan":
        text(d, (W / 2, 185), f"法学部に一般入試で入った人の割合({LAST}年・推定値)", 48, INK, anchor="mm")
        order = sorted(BOARD[LAST], key=lambda u: -IPPAN[u])
        val = {u: IPPAN[u] for u in order}
        mx, unit = 100, "%"
    else:
        text(d, (W / 2, 185), "推薦・内部進学を加味したランキング(チャンネル独自の計算)", 46, INK, anchor="mm")
        text(d, (W / 2, 240), "偏差値 −(推薦・内部進学の割合 ÷ 10)", 34, SUB, heavy=False, anchor="mm")
        order = sorted(BOARD[LAST], key=lambda u: -kami_score(u))
        val = {u: kami_score(u) for u in order}
        mx, unit = 70, ""
    for i, u in enumerate(order):
        k = seg(t, ts[0] + i * 0.15, ts[0] + i * 0.15 + 0.5)
        if k <= 0:
            continue
        y = 300 + i * 84
        x0 = 560
        lo = 0 if mode == "ippan" else 50
        bw = (1560 - x0 - 140) * (0.75 if mode == "ippan" else 1) * (val[u] - lo) / (mx - lo) * out_cubic(k)
        if mode == "kami":
            text(d, (250, y + 30), f"{i + 1}位", 40, RED if i == 0 else INK, anchor="mm")
        text(d, (320, y + 30), u, 42, INK, anchor="lm")
        d.rounded_rectangle([x0, y + 6, x0 + max(bw, 8), y + 54], radius=24, fill=rc(u))
        lab = f"{val[u]:g}{unit}" if mode == "ippan" else f"{val[u]:g}(偏差値{SCORE[u][LAST]:g})"
        text(d, (x0 + max(bw, 8) + 16, y + 30), lab, 36, INK, anchor="lm")
    if mode == "ippan":
        s = seg(t, ts[1], ts[1] + 0.4)
        if s > 0:
            stamp(d, 1420, 620, 1, "残りは推薦・内部進学", s, color=(62, 120, 220), size=50)
    else:
        s = seg(t, ts[1], ts[1] + 0.4)
        if s > 0:
            stamp(d, 1560, 860, 1, "逆転！", s, size=64)
    return im


SUMMARY_ITEMS = [("早稲田・慶應", "20年間 別格", INK), ("中央", "下がって、都心移転で3位に復活", INK),
                 ("推薦・内部進学を加味すると", "明治がトップ", RED)]


def summary_draw(t, ts):
    im, d = stage()
    panel(d, (200, 150, 1720, 960))
    text(d, (960, 240), "まとめ", 76, INK, anchor="mm")
    for i, (a, b, c) in enumerate(SUMMARY_ITEMS):
        k = seg(t, ts[i], ts[i] + 0.4)
        if k > 0:
            y = 360 + i * 170
            d.rounded_rectangle([280, y, 1640, y + 130], radius=65, fill=(240, 236, 228))
            d.ellipse([300, y + 25, 380, y + 105], fill=c)
            text(d, (340, y + 65), str(i + 1), 48, WHITE, anchor="mm")
            text(d, (420, y + 65), a, 42, SUB, heavy=False, anchor="lm")
            text(d, (1610, y + 65), b, 48, c, anchor="rm")
    return im


# ---------- 20年間の総合ランキング(3位=8点 … 10位=1点) ----------
POINT_OF = {3: 8, 4: 7, 5: 6, 6: 5, 7: 4, 8: 3, 9: 2, 10: 1}


def points():
    out = {u: 0 for u in UNIVS}
    for y in YEARS:
        for u, r in ranks(y).items():
            out[u] += POINT_OF[r]
    return sorted(((u, v) for u, v in out.items() if v > 0), key=lambda x: -x[1])


def points_draw(t, ts):
    im, d = stage()
    panel(d, (200, 120, 1720, 1010))
    text(d, (W / 2, 180), "20年間の総合ランキング(早稲田・慶應を除く)", 46, INK, anchor="mm")
    text(d, (W / 2, 232), "3位=8点 4位=7点 … 10位=1点 で2007〜2026年を合計", 32, SUB, heavy=False, anchor="mm")
    pts = points()
    mx = pts[0][1]
    n = len(pts)
    for i, (u, v) in enumerate(pts):
        j = n - 1 - i                       # 下位から出す
        k = seg(t, ts[0] + j * 0.45, ts[0] + j * 0.45 + 0.5)
        if k <= 0:
            continue
        y = 290 + i * 66
        top = i < 3
        x0 = 560
        bw = (1600 - x0 - 120) * v / mx * out_cubic(k)
        text(d, (300, y + 26), f"{i + 1}位", 38 if top else 32, RED if top else INK, anchor="mm")
        text(d, (370, y + 26), u, 40 if top else 34, INK, anchor="lm")
        d.rounded_rectangle([x0, y + 4, x0 + max(bw, 8), y + 48], radius=22, fill=rc(u))
        text(d, (x0 + max(bw, 8) + 16, y + 26), f"{round(v * min(1, k * 1.3))}点", 36 if top else 30, INK, anchor="lm")
    return im


def points_maker(narr):
    def make(alen, lead):
        n = len(points())
        start = lead + alen * 0.35
        end = start + n * 0.45 + 1.6

        def frame(t):
            return points_draw(t, [start])
        return frame, end
    return WithAudio(make)


NEXT_TITLE = "私大 経済学部編"


def next_frame(t):
    im, d = stage()
    text(d, (W / 2, 260), "次回 学部別シリーズ 第2弾", 64, TRIM, anchor="mm")
    k = out_back(seg(t, 0.3, 0.8))
    if k > 0:
        im = im.convert("RGBA")
        lay = blank()
        art.chart(ImageDraw.Draw(lay), W / 2, 590, 420 * (0.6 + 0.4 * k), [0.3, 0.5, 0.4, 0.7, 0.9], color=(60, 165, 105))
        im.alpha_composite(lay)
        im = im.convert("RGB")
        d = ImageDraw.Draw(im)
    text(d, (W / 2, 860), NEXT_TITLE, 100, WHITE, anchor="mm")
    return im


TOPICS = ["私大 経済学部編", "私大 文学部編", "私大 商学部編", "国公立 法学部編", "住みたい街ランキング", "サウナと妊活の関係"]


def outro_frame(t):
    im, d = stage()
    k = out_back(seg(t, 0.2, 0.7))
    if k > 0:
        text(d, (W / 2, 230), "新常識クロニクル", int(120 * (0.5 + 0.5 * k)), WHITE, anchor="mm")
    a = seg(t, 0.6, 1.0)
    if a > 0:
        text(d, (W / 2, 350), "あなたの母校・志望校は 何位でしたか？", 56, tuple(int(TRIM[j] * a + 30 * (1 - a)) for j in range(3)),
             anchor="mm")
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


# ---------- 組み立て ----------
def dur(narr):
    return max(3.0, len(narr) / 8.0 + 0.8)


def year_telop(y):
    s = " ".join(f"{ranks(y)[u]}{u}({SCORE[u][y]:g})" for u in BOARD[y])
    marks = [f"{u} {badge(y, u)[0]}" for u in BOARD[y] if badge(y, u)[0] in ("初登場", "復帰")]
    dr = dropped(y)
    return f"ボード:{s}" + (" / " + "・".join(marks) if marks else "") + (" / 圏外へ:" + "・".join(dr) if dr else "")


def points_narration():
    p = points()
    top = "。".join(f"{i + 1}位、{u}、{v}点" for i, (u, v) in reversed(list(enumerate(p[:3]))))
    return ("最後に、20年間の総合ランキングです。3位を8点、4位を7点と、1つ下がるごとに1点ずつ減らし、10位を1点として、"
            f"すべての年を足しました。トップ3は、{top}！ 総合王者は、{p[0][0]}でした。")


def build_plan():
    plan = []
    for sc in SCENES:
        if sc == ("points", "POINTS"):
            sc = ("points", points_narration())
        kind = sc[0]
        narr = sc[1] if kind == "summary" else sc[-1]
        if kind == "hook":
            plan.append((at_maker(narr, ["トップは", "20年間", "でも"], hook_draw), 0, dur(narr),
                         ("つかみ", "表彰台 1早稲田 2慶應 →「20年間 別格」→ 3位〜10位は何度も入れ替わる", narr)))
        elif kind == "title":
            img = os.path.join(OUT, "00_title.png")
            series_card(*EPISODES[EPISODE]).save(img)
            plan.append(((lambda im: lambda t: im)(Image.open(img)), 0, dur(narr), ("タイトル", f"新常識クロニクル:{EPISODES[EPISODE][0]}", narr)))
        elif kind == "basis":
            plan.append((at_maker(narr, ["この動画の偏差値", "予備校の偏差値", "司法試験の合格率", "細かい数字"], basis_draw, tail=1.2), 0, dur(narr),
                         ("推定値のお断り", "偏差値はチャンネルの推定値 → ①過去の値がネットにほとんど残っておらず、予備校ごとに数値もバラバラ ②実際の出来事と大きな流れをもとに再現 ③数字より入れ替わりの流れに注目", narr)))
        elif kind == "top2":
            plan.append((at_maker(narr, ["使うのは", "早稲田と慶應は", "今回は除外", "8つの席"], top2_draw, tail=1.4), 0, dur(narr),
                         ("早慶を除外", "法学部 法律学科・一般入試の偏差値(チャンネルの推定値)→ 表彰台が灰色に「今回は除外」→ 3位〜10位の8つの席", narr)))
        elif kind == "legend":
            plan.append((at_maker(narr, ["左が", "右の円グラフ", "関東は", "関西は"], legend_draw), 0, dur(narr),
                         ("見方", "左=3位〜10位の番付と偏差値、右=8つの席の関東・関西の比率(円グラフ)", narr)))
        elif kind == "year":
            y = sc[1]
            fn, anim = year_maker(y)
            plan.append((fn, anim, dur(narr), (f"{y}年", year_telop(y), narr)))
        elif kind == "spot":
            _, y, u, heading, tl, els, narr = sc
            fn, anim = spot_frames(y, u, heading, tl, els)
            plan.append((fn, anim, dur(narr), (f"{y}年 {u}「{heading}」", tl, narr)))
        elif kind == "lines":
            plan.append((at_maker(narr, ["中央は", "明治は", "上智は"], lines_draw, tail=1.8), 0, dur(narr),
                         ("振り返り", "折れ線:中央・明治・上智の偏差値(2007〜2026年)", narr)))
        elif kind == "law":
            plan.append((at_maker(narr, ["司法試験", "キャンパス", "入試のルール"], law_draw), 0, dur(narr),
                         ("振り返り", "司法試験の制度・キャンパスの場所・入試のルール", narr)))
        elif kind == "ippan":
            plan.append((at_maker(narr, ["偏差値が表すのは", "推薦や"], lambda t, ts: bars_draw(t, ts, "ippan"), tail=1.0), 0, dur(narr),
                         ("推薦・内部進学", f"法学部に一般入試で入った人の割合({LAST}年・目安):" + " ".join(f"{u}{IPPAN[u]}%" for u in sorted(BOARD[LAST], key=lambda u: -IPPAN[u])), narr)))
        elif kind == "kami":
            plan.append((at_maker(narr, ["チャンネル独自", "逆転"], lambda t, ts: bars_draw(t, ts, "kami"), tail=1.0), 0, dur(narr),
                         ("加味ランキング", "偏差値−(推薦・内部進学の割合÷10):" + " ".join(f"{i + 1}位{u}{kami_score(u):g}" for i, u in enumerate(sorted(BOARD[LAST], key=lambda u: -kami_score(u)))), narr)))
        elif kind == "summary":
            plan.append((at_maker(narr, sc[2], summary_draw), 0, dur(narr), ("まとめ", "", narr)))
        elif kind == "points":
            plan.append((points_maker(narr), 0, dur(narr) + len(points()) * 0.45 + 1.6,
                         ("総合ランキング", "20年間の総合ランキング(3位=8点〜10位=1点):" + " ".join(f"{i + 1}位{u}{v}点" for i, (u, v) in enumerate(points())), narr)))
        elif kind == "next":
            plan.append((next_frame, 1.0, dur(narr), ("次回予告", NEXT_TITLE, narr)))
        elif kind == "outro":
            plan.append((outro_frame, 4.2, dur(narr), ("エンディング", "チャンネル登録・あなたの母校は何位？", narr)))
    return plan


CHECKS = [
    "**【最重要】偏差値の数値(SCORE)はすべて仮の値**。動画の流れを作るために、知られている大きな流れ(中央の低下と2023年の回復、2016年からの定員厳格化での上昇、2021年の入試改革など)に合わせて置いた目安で、実際の値ではない。河合塾「入試難易予想ランキング表」(各年の Kei-Net・『螢雪時代』など)の各年度の値に差し替える。差し替えたら、年ごとのナレーション(SCENES の year)を書き直す",
    "**どの値を使うか**:河合塾のボーダー偏差値・法学部 法律学科・一般方式(個別試験)を想定。学科・方式で値が違うので、全年・全大学で同じ物差しにそろえる。年度の表記(2026年度入試=2025年に出る値)も統一する",
    "**一般入試の割合(IPPAN)も仮の値**。各大学の「入学者の選抜方法別内訳」(大学ポートレート・各大学の入試結果)で、法学部の入学者のうち一般選抜(共通テスト利用を含む)の割合を確かめる。付属校からの内部進学がどこに入っているかに注意",
    "**加味ランキングの計算**(偏差値 −(100−一般入試の割合)÷10)はチャンネル独自の目安。画面とナレーションで「チャンネル独自の計算」と言っている",
    "**2009 中央**:新司法試験の合格率 2006年 約48%(48.3%)、2010年 約25%(25.4%)。法務省の公表値で確かめる",
    "**2010 明治**:2010年度入試で志願者数が初めて全国1位(早稲田を抜く)。大学の発表・報道で確かめる",
    "**2011 中央**:司法試験の予備試験は2011年に開始",
    "**2013 青山学院**:2013年4月、文系7学部を青山キャンパスに集約(それまでは1・2年生が相模原)",
    "**2015 中央**:法科大学院の募集停止が相次いだ時期(具体的な校数・年を入れるなら文部科学省の資料で)",
    "**2016 立教**:入学定員超過の私学助成の基準が2016年度から段階的に厳格化(文部科学省・日本私立学校振興・共済事業団)",
    "**2021 上智**:2021年度一般選抜で TEAP スコア利用型・共通テスト併用型・共通テスト利用型に変更。早稲田法学部は2021年度から一般選抜で共通テスト必須",
    "**2023 中央**:2023年4月に法学部が多摩キャンパス(八王子市)から茗荷谷キャンパス(文京区)へ。多摩移転は1978年(約45年ぶり)",
    "**「私立大学では推薦・総合型・内部進学で入る人が半分を超える」**:文部科学省の入学者選抜実施状況で、最新年度の私立大学の一般選抜の割合を確かめる",
    "**イラスト**:天秤・校舎・答案・電車・門・人の列・グラフは、すべてスクリプトで描いた図形(`scripts/hougaku_art.py`)。大学のロゴ・校章・実在の建物の写真は使っていない",
]


def write_script(plan):
    total = 0.0
    lines = [f"# 台本:{EPISODES[EPISODE][0]} 〜{EPISODES[EPISODE][1]}〜", "",
             "作成：2026-12-06 / 状態：初稿(**偏差値と一般入試の割合は仮の値**)。`scripts/hougaku_story.py` の SCENES から自動で作っています(台本を直すときは SCENES を直す)。", "",
             f"ナレーション合計：約{sum(len(p[3][2]) for p in plan):,}字。場面の長さは合成したナレーションの長さで決まる。", "",
             "魅力度ランキングの回と同じ作り。早稲田・慶應を除外し、3位〜10位の番付ボード(左)と、8つの席の関東・関西の比率の円グラフ(右)で年ごとに見せる。"
             "順位が入れ替わった大学は「その年、何があった？」の場面でイラストつきで紹介する。最後に推薦・内部進学の割合を加味したランキングを出す。", "",
             "| 時間 | 場面 | 画面のテロップ・内容 | ナレーション |", "|---|---|---|---|"]
    for _, _, sec, (name, tl, narr) in plan:
        m, s = divmod(int(total), 60)
        lines.append(f"| {m}:{s:02d} | {name} | {tl} | {narr} |")
        total += sec
    m, s = divmod(int(total), 60)
    lines += ["", f"合計：約{m}分{s:02d}秒", "", "## 偏差値の表(仮の値)", "",
              "| 年 | " + " | ".join(UNIVS) + " |", "|---|" + "---|" * len(UNIVS)]
    for y in YEARS:
        lines.append(f"| {y} | " + " | ".join(f"{SCORE[u][y]:g}" for u in UNIVS) + " |")
    lines += ["", "## 3位〜10位の推移", "", "| 年 | 3位〜10位 | 関東 | 関西 |", "|---|---|---|---|"]
    for y in YEARS:
        lines.append(f"| {y} | " + " ".join(f"{ranks(y)[u]}{u}" for u in BOARD[y]) + f" | {counts(y)[0]} | {counts(y)[1]} |")
    lines += ["", "## 20年間の総合ランキング(3位=8点 … 10位=1点。早稲田・慶應は除く)", "", "| 順位 | 大学 | 合計点 |", "|---|---|---|"]
    lines += [f"| {i + 1} | {u} | {v} |" for i, (u, v) in enumerate(points())]
    lines += ["", "## 公開前に確認すること"] + [f"- {c}" for c in CHECKS] + [""]
    with open(SCRIPT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    base = SCRIPT_MD.replace("_story.md", "")
    t, marked, plain = 0.0, [], []
    for i, (_, _, sec, (name, _, narr)) in enumerate(plan, 1):
        m, s_ = divmod(int(t), 60)
        marked.append(f"【{i:02d}】{m}:{s_:02d} {name}\n{narr}\n")
        plain.append(narr + "\n")
        t += sec
    with open(base + "_narration.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(marked))
    with open(base + "_narration_plain.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(plain))
    return total


def stills(plan):
    out = os.path.join(OUT, "stills")
    os.makedirs(out, exist_ok=True)
    for i, (fn, anim, sec, meta) in enumerate(plan):
        if isinstance(fn, WithAudio):
            fn, anim = fn.make(dur(meta[2]) - 1.0, 0.35)
        fn(max(anim, 0.0) + 0.5).save(os.path.join(out, f"{i:02d}.png"))
    print(out)


def render(plan, voices, out_name):
    import numpy as np
    import soundfile as sf
    from narrate import RATE
    LEAD = 0.35
    seg_dir = os.path.join(OUT, "_seg")
    os.makedirs(seg_dir, exist_ok=True)
    parts, audio = [], []
    for i, (fn, anim, sec, (name, _, _)) in enumerate(plan):
        mp4 = os.path.join(seg_dir, f"{i:03d}.mp4")
        cw.clip(fn, min(anim, sec), sec, mp4, os.path.join(seg_dir, "_frames"))
        parts.append(mp4)
        if voices is not None:
            real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                        capture_output=True, text=True).stdout)
            n = int(round(real * RATE))
            a = np.zeros(n, dtype="float32")
            v = voices[i][: max(0, n - int(LEAD * RATE))]
            a[int(LEAD * RATE): int(LEAD * RATE) + len(v)] = v
            audio.append(a)
        print(f"{i + 1:3d}/{len(plan)} {name}", flush=True)
    lst = os.path.join(seg_dir, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    out = os.path.join(OUT, out_name)
    if voices is None:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    else:
        silent = os.path.join(seg_dir, "video.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
        wav = os.path.join(OUT, "narration.wav")
        sf.write(wav, np.concatenate(audio), RATE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(seg_dir)
    print("done:", out)


# 2026-12-06 の指摘。台本の文字は変えず、声に送る文章だけ直す(この語をふくむ場面だけ声を作り直す)
VOICE_FIX = [
    ("それに続く3位から10位は", "それに続く、さんいから、じゅういは"),   # 0:09 3位から10位(サンイ でも直らなかった)
    ("動いた年", "動いたとし"),                          # 0:14 動いた年=うごいたとし
    ("「私大法学部、", "「しりつだいがく、ほうがくぶ、"),    # 0:21 私大法学部=しりつだいがく ほうがくぶ
    ("上智に離され", "ジョウチに、はなされ"),            # 2009年 上智に離され
    ("2007年", "二千七年"),                            # 1:32 漢数字で「にせんななねん」になった(2026-12-07 候補C に決定)
    ("2008年", "ニセンハチネン"),
    ("2020年", "ニセンニジュウネン"),
    ("2006年から", "ニセンロクネンから"),
]


# 候補(A・B・C)から選んでもらった声の場面(2026-12-07:つかみ=C、タイトル=A、2007年=C)
CHOSEN = {"つかみ", "タイトル", "2007年"}


def ten_kana(n):
    """点数の読み方:150点=ひゃくごじってん、8点=はってん、1点=いってん(魅力度の回と同じ、かなで送る)。"""
    k = narrate.kana(n)
    if n % 10 == 0 and n % 100 != 0:
        k = k[:-3] + "じっ"
    elif n % 10 == 1:
        k = k[:-2] + "いっ"
    elif n % 10 == 8:
        k = k[:-2] + "はっ"
    return k + "てん"


def voice_text(narr):
    import re
    for a, b in VOICE_FIX:
        narr = narr.replace(a, b)
    return re.sub(r"(\d+)点", lambda m: ten_kana(int(m.group(1))), narr)   # 総合ランキングの点数(2026-12-06 指摘)


def main():
    os.makedirs(OUT, exist_ok=True)
    plan = build_plan()
    if "--script" in sys.argv:
        total = write_script(plan)
        print(f"台本：{SCRIPT_MD}(約{int(total // 60)}分{int(total % 60):02d}秒、{len(plan)}場面、目安)")
        return
    if "--stills" in sys.argv:
        stills(plan)
        return
    if "--silent" in sys.argv:
        # 声なしの試作:声の長さを文字数から推定(1秒あたり約8字)
        new = []
        for fn, anim, sec, meta in plan:
            if isinstance(fn, WithAudio):
                fn, anim = fn.make(sec - 0.9, 0.35)
                sec = max(sec, anim + 0.3)
            new.append((fn, anim, max(sec, anim + 0.3), meta))
        write_script(new)
        render(new, None, "hougaku_story_silent.mp4")
        return
    from narrate import RATE
    LEAD, TAIL = 0.35, 0.55
    voices, new_plan = [], []
    for i, (fn, anim, sec, meta) in enumerate(plan):
        v = cs.voice_for(i, voice_text(meta[2]), os.path.join(OUT, "voice"))
        sec = max(anim + 0.3 if anim else 2.0, LEAD + len(v) / RATE + TAIL)
        if isinstance(fn, WithAudio):
            fn, anim = fn.make(len(v) / RATE, LEAD)
            sec = max(sec, anim + 0.3)
        voices.append(v)
        new_plan.append((fn, anim, sec, meta))
        print(f"声 {i + 1:3d}/{len(plan)} {len(v) / RATE:5.1f}秒 {meta[0]}", flush=True)
    plan = new_plan
    import voice_check
    for i in range(len(plan)):
        narr = plan[i][3][2]
        if plan[i][3][0] in CHOSEN:
            continue   # 聞いて選んでもらった声は作り直さない
        best, best_n = voices[i], voice_check.problems(narr, voices[i], RATE)
        tail = voice_check.extra_sound(voices[i], RATE)
        best_n += [f"最後に余計な音({tail[0]:.1f}秒)"] if tail else []
        for _ in range(5):
            if not best_n:
                break
            print(f"  ! 作り直し {plan[i][3][0]}: {best_n[0]}", flush=True)
            v = cs.voice_for(i, voice_text(narr), os.path.join(OUT, "voice"), fresh=True)
            n = voice_check.problems(narr, v, RATE)
            tl = voice_check.extra_sound(v, RATE)
            n += [f"最後に余計な音({tl[0]:.1f}秒)"] if tl else []
            if len(n) <= len(best_n):
                best, best_n = v, n
        if best_n:
            print(f"  !! まだ問題あり {plan[i][3][0]}: {best_n}", flush=True)
        voices[i] = best
        fn, anim, sec, meta = plan[i]
        plan[i] = (fn, anim, max(anim + 0.3, LEAD + len(best) / RATE + TAIL), meta)
    total = write_script(plan)
    print(f"台本：{SCRIPT_MD}(約{int(total // 60)}分{int(total % 60):02d}秒、{len(plan)}場面)")
    if "--voice" in sys.argv:
        return
    render(plan, voices, "hougaku_story_draft.mp4")


if __name__ == "__main__":
    sys.exit(main())
