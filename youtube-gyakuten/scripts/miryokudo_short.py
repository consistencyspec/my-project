"""4位〜10位の魅力度戦争 のショート動画(縦 1080x1920・約40秒)。steps_short.py と同じ作り。

1位・2位は動かない → 4位〜10位は毎年入れ替わる(番付が18年分パタパタ変わる)→ 13県だけが戦ってきた(日本地図)
→ 18年分を点数にすると いちばん強かったのは？(棒グラフの県名は「？」)で止めて、答え(総合王者)は本編で。
  .venv/bin/python scripts/miryokudo_short.py           -> output/miryokudo_short/miryokudo_short.mp4
  .venv/bin/python scripts/miryokudo_short.py --cover   -> output/thumbnails/miryokudo_short.png(縦サムネイル)
声と読み方の設定は本編(miryokudo_story.py)と同じ。声は voice_check で読み間違い・余計な音を調べ、あれば作り直す。
地図:@svg-maps/japan(Victor Cazanave, CC BY 4.0)。投稿の説明欄にクレジットを書く。
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_story as cs  # noqa: E402  (声の作り方)
import miryokudo_story as m  # noqa: E402  (データと読み方の設定)
import miryokudo_thumb as th  # noqa: E402  (地図データ)
import voice_check  # noqa: E402
from frames import CURTAIN, CURTAIN_DARK, INK, STAGE, STAGE_LIGHT, TRIM, WHITE, font, text  # noqa: E402
from motion import out_back, out_cubic, seg  # noqa: E402

W, H = 1080, 1920
FPS = 30
RATE = 24000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "miryokudo_short")
COVER_SEC = 0.5
LEAD, TAIL = 0.2, 0.35
YELLOW = (255, 214, 60)
RED = (225, 55, 45)

SCENES = [
    ("hook", "都道府県の魅力度ランキング。1位の北海道と、2位の京都は、18年間、一度も入れ替わっていません。"),
    ("board", "本当の戦いは、4位から10位。7つの席を、毎年、県どうしが奪い合ってきました。"),
    ("map", "世界遺産で一気に5位へ駆け上がった県、新幹線で初めて飛び込んできた県。18年間でトップ10に入れたのは、わずか13の県です。"),
    ("bars", "では、18年分を点数にして足すと、いちばん強かったのは、どの県なのか。"),
    ("end", "答えは、本編で。"),
]


def vstage():
    im = Image.new("RGB", (W, H), STAGE)
    light = Image.new("L", (W, H), 0)
    ImageDraw.Draw(light).ellipse([W * -0.1, H * 0.15, W * 1.1, H * 0.95], fill=255)
    light = light.filter(ImageFilter.GaussianBlur(160))
    im = Image.composite(Image.new("RGB", (W, H), STAGE_LIGHT), im, light)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 46], fill=CURTAIN)
    for x in range(0, W, 80):
        d.rectangle([x + 50, 0, x + 62, 46], fill=CURTAIN_DARK)
    for x in range(0, W + 80, 80):
        d.pieslice([x - 40, 6, x + 40, 86], 0, 180, fill=CURTAIN)
        d.arc([x - 40, 6, x + 40, 86], 0, 180, fill=TRIM, width=4)
    for x0 in (0, W - 30):
        d.rectangle([x0, 0, x0 + 30, H], fill=CURTAIN_DARK)
    return im


def outlined(d, xy, s, size, fill, stroke=INK, sw=10):
    d.text(xy, s, font=font(size), fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)


MAP = json.load(open(th.MAP))


def draw_map(im, hot, ox, oy, sc, k=1.0, shade=0):
    """日本地図。hot の県を赤く(k で 0→1 に色がつく)。"""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    base = (150, 165, 200)
    hot_ids = {th.ID[p] for p in hot}
    for pid, polys in MAP["prefs"].items():
        c = tuple(int(b + (r - b) * k) for b, r in zip(base, RED)) if pid in hot_ids else base
        for poly in polys:
            pts = [(ox + x * sc, oy + y * sc) for x, y in poly]
            if len(pts) > 2:
                g.polygon(pts, fill=c + (255,), outline=(200, 210, 230, 255))
    if shade:
        sh = Image.new("RGBA", im.size, (15, 18, 30, shade))
        layer = Image.alpha_composite(layer, Image.composite(sh, Image.new("RGBA", im.size), layer.split()[3]))
    im.paste(layer, (0, 0), layer)


def caption_chunks(narr):
    parts = [p + "。" for p in narr.replace("？", "？。").split("。") if p.strip()]
    return [p.replace("？。", "？") for p in parts]


def wrap(d, s, size, width):
    lines, cur = [], ""
    for ch in s:
        if d.textlength(cur + ch, font=font(size)) > width and cur and ch not in "、。！？」":
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    return lines + ([cur] if cur else [])


def caption(d, narr, t, vl):
    chunks = caption_chunks(narr)
    total = sum(len(c) for c in chunks)
    acc, cur = 0, chunks[-1]
    for c in chunks:
        if t < LEAD + (acc + len(c)) / total * vl:
            cur = c
            break
        acc += len(c)
    lines = wrap(d, cur, 54, 900)
    y = 1730 - (len(lines) - 1) * 36
    for ln in lines:
        d.text((W / 2, y), ln, font=font(54), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=(14, 19, 32))
        y += 72


def header(d):
    text(d, (W / 2, 140), "新常識クロニクル", 44, TRIM, anchor="mm")


def tile(d, x, y, w, h, rank, pref):
    d.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=m.rc(pref))
    text(d, (x + 40, y + h / 2), f"{rank}位", 50, WHITE, anchor="lm")
    text(d, (x + w / 2 + 50, y + h / 2), pref, 64, WHITE, anchor="mm")


def frame(kind, narr, t, vl):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    header(d)
    if kind == "hook":
        k = out_back(seg(t, 0.0, 0.4))
        outlined(d, (W / 2, 300), "4位〜10位の", int(110 * (0.6 + 0.4 * k)), YELLOW)
        outlined(d, (W / 2, 450), "魅力度戦争", int(150 * (0.6 + 0.4 * k)), RED, stroke=WHITE, sw=8)
        # 表彰台(1位・2位)と「18年間 不動」
        base = 1300
        for dx, h, no, name in ((-170, 260, "2", "京都"), (170, 360, "1", "北海道")):
            kk = out_back(seg(t, 0.5 + (0.3 if no == "1" else 0), 1.0 + (0.3 if no == "1" else 0)))
            if kk <= 0:
                continue
            hh = h * (0.4 + 0.6 * kk)
            d.rounded_rectangle([W / 2 + dx - 150, base - hh, W / 2 + dx + 150, base], radius=20, fill=TRIM if no == "1" else (220, 224, 232))
            text(d, (W / 2 + dx, base - hh + 70), no, 96, INK, anchor="mm")
            text(d, (W / 2 + dx, base - hh - 55), name, 70, WHITE, anchor="mm")
        ks = seg(t, LEAD + vl * 0.55, LEAD + vl * 0.55 + 0.35)
        if ks > 0:
            sc = 1.5 - 0.5 * out_back(ks)
            d.rounded_rectangle([W / 2 - 260 * sc, 1400 - 70 * sc, W / 2 + 260 * sc, 1400 + 70 * sc], radius=30, fill=RED, outline=WHITE, width=8)
            text(d, (W / 2, 1400), "18年間 不動", int(84 * sc), WHITE, anchor="mm")
    elif kind == "board":
        # 番付が 2009 → 2026 とパタパタ入れ替わる
        t0, t1 = LEAD + 0.6, LEAD + vl
        idx = int(min(len(m.YEARS) - 1, max(0, (t - t0) / (t1 - t0) * len(m.YEARS))))
        year = m.YEARS[idx]
        outlined(d, (W / 2, 300), f"{year}年", 120, YELLOW)
        prefs = m.BOARD[year][:7]
        for i, p in enumerate(prefs):
            a = out_cubic(seg(t, 0.05 * i, 0.05 * i + 0.4))
            x = 140 + int((1 - a) * 900)
            tile(d, x, 430 + i * 145, 800, 120, 4 + i, p)
        d.rounded_rectangle([W / 2 - 330, 1480, W / 2 + 330, 1580], radius=50, fill=YELLOW)
        text(d, (W / 2, 1530), "7つの席を奪い合い", 60, INK, anchor="mm")
    elif kind == "map":
        sc = 2.15
        ox, oy = W / 2 - 219 * sc + 10, 300
        k = out_cubic(seg(t, LEAD + vl * 0.55, LEAD + vl * 0.55 + 0.8))
        draw_map(im, m.all_prefs(), ox, oy, sc, k)
        d = ImageDraw.Draw(im)
        header(d)
        kc = seg(t, LEAD + vl * 0.7, LEAD + vl * 0.7 + 0.4)
        if kc > 0:
            s = 0.6 + 0.4 * out_back(kc)
            d.rounded_rectangle([W / 2 - 330 * s, 1480 - 75 * s, W / 2 + 330 * s, 1480 + 75 * s], radius=40, fill=RED, outline=WHITE, width=8)
            text(d, (W / 2, 1480), "戦えたのは13県だけ", int(66 * s), WHITE, anchor="mm")
    elif kind == "bars":
        outlined(d, (W / 2, 300), "18年分の総合ランキング", 76, WHITE, sw=8)
        text(d, (W / 2, 400), "3位=8点 … 10位=1点 で合計", 44, (200, 204, 214), heavy=False, anchor="mm")
        pts = m.points()[:7]
        top = pts[0][1]
        for i, (_, v) in enumerate(pts):
            k = out_cubic(seg(t, 0.2 + 0.12 * i, 0.9 + 0.12 * i))
            y = 500 + i * 140
            wbar = int(640 * v / top * k)
            d.rounded_rectangle([300, y, 300 + max(wbar, 10), y + 100], radius=18, fill=YELLOW if i == 0 else (150, 165, 200))
            text(d, (120, y + 50), f"{i + 1}位", 54, WHITE, anchor="lm")
            text(d, (300 + max(wbar, 10) + 20, y + 50), "？", 64, WHITE, anchor="lm")
        kq = seg(t, LEAD + vl * 0.6, LEAD + vl * 0.6 + 0.35)
        if kq > 0:
            s = 1.5 - 0.5 * out_back(kq)
            d.rounded_rectangle([W / 2 - 300 * s, 1530 - 70 * s, W / 2 + 300 * s, 1530 + 70 * s], radius=30, fill=RED, outline=WHITE, width=8)
            text(d, (W / 2, 1530), "総合王者は？", int(76 * s), WHITE, anchor="mm")
    elif kind == "end":
        outlined(d, (W / 2, 520), "総合王者は", 110, WHITE, sw=8)
        k = out_back(seg(t, 0.1, 0.5))
        outlined(d, (W / 2, 800), "？", int(400 * (0.5 + 0.5 * k)), YELLOW, sw=16)
        b = seg(t, 0.6, 1.0)
        if b > 0:
            s2 = 0.6 + 0.4 * out_back(b)
            d.rounded_rectangle([W / 2 - 300 * s2, 1300 - 70 * s2, W / 2 + 300 * s2, 1300 + 70 * s2], radius=70 * s2, fill=(220, 40, 40))
            text(d, (W / 2, 1300), "続きは本編で ▶", int(66 * s2), WHITE, anchor="mm")
        return im
    caption(d, narr, t, vl)
    return im


def cover(path):
    """ショート用の縦サムネイル。本編のサムネイルと同じく 地図+「4位〜10位の魅力度戦争」。答えは出さない。"""
    im = vstage().convert("RGBA")
    sc = 3.3
    draw_map(im, m.all_prefs(), W / 2 - 235 * sc, 960 - 245 * sc, sc, 1.0, shade=40)   # トップ10に入った13県を赤く
    im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    vs = vstage()   # 幕を上にかぶせ直す
    im.paste(vs.crop((0, 0, W, 90)), (0, 0))
    im.paste(vs.crop((0, 0, 30, H)), (0, 0))
    im.paste(vs.crop((W - 30, 0, W, H)), (W - 30, 0))
    text(d, (W / 2, 200), "新常識クロニクル", 60, TRIM, anchor="mm")
    outlined(d, (W / 2, 420), "都道府県魅力度ランキング", 74, WHITE, sw=8)
    outlined(d, (W / 2, 700), "4位〜10位の", 140, YELLOW, sw=14)
    outlined(d, (W / 2, 950), "魅力度", 220, RED, stroke=WHITE, sw=12)
    outlined(d, (W / 2, 1200), "戦争", 220, RED, stroke=WHITE, sw=12)
    # ショートのつかみ(スマホの下の方は再生ボタンなどで隠れるので、真ん中より少し下までに置く)
    d.rounded_rectangle([W / 2 - 440, 1380, W / 2 + 440, 1530], radius=36, fill=RED, outline=WHITE, width=9)
    text(d, (W / 2, 1455), "18年で戦えたのは13県だけ", 62, WHITE, anchor="mm")
    d.rounded_rectangle([W / 2 - 230, 1590, W / 2 + 230, 1700], radius=55, fill=YELLOW)
    text(d, (W / 2, 1645), "マニアック回", 64, INK, anchor="mm")
    im.save(path)
    return path


BASE = None


def good_voice(i, narr):
    """読み間違い・余計な音がなくなるまで作り直す(5回まで)。"""
    v = cs.voice_for(i, narr, os.path.join(OUT, "voice"))
    for _ in range(5):
        probs = voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)
        if tail:
            probs.append(f"最後に余計な音 {tail}")
        if not probs:
            return v
        print(f"  ! 場面{i} {probs[0]} → 作り直し", flush=True)
        v = cs.voice_for(i, narr, os.path.join(OUT, "voice"), fresh=True)
    raise SystemExit(f"場面{i}: 問題のない声が作れなかった")


def main():
    if "--cover" in sys.argv:
        os.makedirs(os.path.join(OUT, "..", "thumbnails"), exist_ok=True)
        print(cover(os.path.join(OUT, "..", "thumbnails", "miryokudo_short.png")))
        return
    global BASE
    os.makedirs(OUT, exist_ok=True)
    BASE = vstage()
    tmp = os.path.join(OUT, "_frames")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    audio, n = [], 0
    cov = os.path.join(OUT, "_cover.png")
    cover(cov)
    for _ in range(int(COVER_SEC * FPS)):
        shutil.copy(cov, os.path.join(tmp, f"{n:05d}.png"))
        n += 1
    audio.append(np.zeros(int(round(int(COVER_SEC * FPS) / FPS * RATE)), dtype="float32"))
    for i, (kind, narr) in enumerate(SCENES):
        v = good_voice(i, narr)
        vl = len(v) / RATE
        dur = LEAD + vl + TAIL + (1.5 if kind == "end" else 0.3 if kind in ("board", "map", "bars") else 0)
        frames = int(round(dur * FPS))
        for f in range(frames):
            frame(kind, narr, f / FPS, vl).save(os.path.join(tmp, f"{n:05d}.png"))
            n += 1
        a = np.zeros(int(round(frames / FPS * RATE)), dtype="float32")
        a[int(LEAD * RATE): int(LEAD * RATE) + len(v)] = v[: len(a) - int(LEAD * RATE)]
        audio.append(a)
        print(f"{i + 1}/{len(SCENES)} {kind} {dur:.1f}秒", flush=True)
    wav = os.path.join(OUT, "narration.wav")
    sf.write(wav, np.concatenate(audio), RATE)
    out = os.path.join(OUT, "miryokudo_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    print("done:", out, f"{n / FPS:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
