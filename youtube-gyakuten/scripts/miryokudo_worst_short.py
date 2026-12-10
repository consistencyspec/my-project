"""魅力度ワースト県の回のショート(縦 1080x1920・約40秒)。「歴代ワーストランキング」の形。

2009年→2026年、魅力度ランキングの下位5県(43〜47位)が年ごとにパタパタ入れ替わる → 最下位の回数(茨城12回)
→「でも本当にワースト？」→ 真のワーストランキングは県名を「？」で止めて、答え(真のワースト1位)は本編で。
  .venv/bin/python scripts/miryokudo_worst_short.py           -> output/miryokudo_worst_short/miryokudo_worst_short.mp4
  .venv/bin/python scripts/miryokudo_worst_short.py --cover   -> output/thumbnails/miryokudo_worst_short.png(縦サムネイル)
声と読み方の設定は本編(miryokudo_worst_voice.py)と同じ。声は voice_check で読み間違い・余計な音を調べ、あれば作り直す。
データ:ブランド総合研究所「地域ブランド調査」(まとめサイトの表から。research/miryokudo-worst-koufukudo.md)。
地図:@svg-maps/japan(Victor Cazanave, CC BY 4.0)。
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402
import miryokudo_worst_voice as wv  # noqa: E402  (読み方の設定)
import voice_check  # noqa: E402
from frames import CURTAIN, CURTAIN_DARK, INK, STAGE, STAGE_LIGHT, TRIM, WHITE, font, text  # noqa: E402
from motion import out_back, out_cubic, seg  # noqa: E402

W, H = 1080, 1920
FPS = 30
RATE = narrate.RATE
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "miryokudo_worst_short")
MAP = os.path.join(HERE, "..", "assets", "japan_map.json")
COVER_SEC = 0.5
LEAD, TAIL = 0.2, 0.35
YELLOW = (255, 214, 60)
RED = (225, 55, 45)
GRAYC = (130, 138, 156)

SCENES = [
    ("hook", "都道府県の魅力度ランキング。今日は、歴代の最下位争いを振り返ります。"),
    ("board1", "2009年から、最下位の席は、ほぼ茨城の指定席。2012年だけは、群馬が最下位でした。"),
    ("board2", "2020年、ついに茨城が抜け出し、最下位は栃木へ。その後も、佐賀、埼玉と、最下位の席は入れ替わります。"),
    ("tally", "18回のうち、茨城が最下位になったのは、12回。でも、魅力度が低い県は、本当にワーストなのでしょうか。"),
    ("question", "幸福度を掛け合わせて、真のワーストを考えると、1位は、意外な県でした。"),
    ("end", "答えは、本編で。"),
]
# 年号「2012年」は「二千十二」と「年」の間をごく短くして送る(聞き比べて選んだ声を使う)
wv.SCENE_FIX.append(("群馬が最下位", [("2012年", "二千十二<#0.002#>年")]))   # 2026-12-10 聞き比べで決定

# 魅力度ランキング(43位以下)。まとめサイトの表のまま(同じ順位が2県・抜けている順位がある年もある)
RANKS = {
    2009: [(47, "茨城"), (46, "佐賀"), (45, "群馬"), (44, "鳥取"), (43, "埼玉")],
    2010: [(47, "茨城"), (46, "佐賀"), (45, "栃木"), (44, "福井"), (43, "埼玉")],
    2011: [(47, "茨城"), (46, "佐賀"), (45, "埼玉"), (44, "群馬"), (43, "徳島")],
    2012: [(47, "群馬"), (46, "茨城"), (45, "佐賀"), (44, "栃木"), (43, "福島")],
    2013: [(47, "茨城"), (46, "佐賀"), (45, "埼玉"), (44, "群馬"), (43, "徳島")],
    2014: [(47, "茨城"), (46, "群馬"), (45, "福井"), (43, "徳島"), (43, "佐賀")],
    2015: [(47, "茨城"), (46, "埼玉"), (45, "佐賀"), (44, "群馬"), (43, "山口")],
    2016: [(47, "茨城"), (46, "栃木"), (45, "群馬"), (44, "徳島"), (42, "鳥取")],
    2017: [(47, "茨城"), (46, "徳島"), (45, "佐賀"), (44, "埼玉"), (43, "栃木")],
    2018: [(47, "茨城"), (46, "徳島"), (44, "栃木"), (44, "佐賀"), (43, "埼玉")],
    2019: [(47, "茨城"), (46, "佐賀"), (45, "群馬"), (44, "徳島"), (43, "栃木")],
    2020: [(47, "栃木"), (46, "徳島"), (45, "佐賀"), (44, "福井"), (42, "茨城")],
    2021: [(47, "茨城"), (46, "佐賀"), (45, "埼玉"), (44, "群馬"), (42, "徳島")],
    2022: [(47, "佐賀"), (46, "茨城"), (45, "埼玉"), (44, "群馬"), (43, "山口")],
    2023: [(47, "茨城"), (46, "佐賀"), (45, "埼玉"), (44, "群馬"), (43, "山口")],
    2024: [(47, "佐賀"), (46, "埼玉"), (45, "茨城"), (44, "鳥取"), (43, "山口")],
    2025: [(47, "埼玉"), (46, "茨城"), (45, "佐賀"), (44, "鳥取"), (43, "山口")],
    2026: [(47, "佐賀"), (46, "茨城"), (45, "群馬"), (44, "埼玉"), (43, "徳島")],
}
YEARS = sorted(RANKS)
LAST_COUNT = [("茨城", 12), ("佐賀", 3), ("群馬", 1), ("栃木", 1), ("埼玉", 1)]
COLOR = {"茨城": (225, 55, 45), "佐賀": (150, 95, 200), "群馬": (60, 165, 105), "埼玉": (62, 120, 220),
         "栃木": (240, 128, 40), "徳島": (30, 160, 170)}
ID = {"茨城": "ibaraki", "佐賀": "saga", "群馬": "gunma", "埼玉": "saitama", "栃木": "tochigi"}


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


_MAP = json.load(open(MAP))


def draw_map(im, hot, ox, oy, sc):
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(layer)
    ids = {ID[p]: c for p, c in hot.items()}
    for pid, polys in _MAP["prefs"].items():
        c = ids.get(pid, (150, 165, 200))
        for poly in polys:
            pts = [(ox + x * sc, oy + y * sc) for x, y in poly]
            if len(pts) > 2:
                g.polygon(pts, fill=c + (255,), outline=(190, 200, 222, 255))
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


def tile(d, x, y, w, h, rank, pref, hi=False):
    c = COLOR.get(pref, GRAYC)
    d.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=c, outline=YELLOW if hi else None, width=10 if hi else 0)
    text(d, (x + 40, y + h / 2), f"{rank}位", 50, WHITE, anchor="lm")
    text(d, (x + w / 2 + 60, y + h / 2), pref, 68, WHITE, anchor="mm")
    if rank == 47:
        d.rounded_rectangle([x + w - 170, y + 22, x + w - 20, y + h - 22], radius=30, fill=WHITE)
        text(d, (x + w - 95, y + h / 2), "最下位", 34, c, anchor="mm")


def board(d, t, vl, years, t_start):
    """years を声の長さに合わせて順にめくる(年ごとに下位5県)。"""
    t0, t1 = LEAD + t_start, LEAD + vl
    n = len(years)
    idx = int(min(n - 1, max(0, (t - t0) / max(0.1, t1 - t0) * n)))
    year = years[idx]
    ty = t0 + idx * (t1 - t0) / n   # この年が出た時刻
    outlined(d, (W / 2, 290), f"{year}年", 130, YELLOW)
    text(d, (W / 2, 400), "魅力度ランキング 歴代ワースト5", 46, WHITE, anchor="mm")
    prev = RANKS[years[idx - 1]] if idx > 0 else None
    for i, (r, p) in enumerate(RANKS[year]):
        changed = prev is None or i >= len(prev) or prev[i][1] != p
        a = out_cubic(seg(t, ty + 0.04 * i, ty + 0.04 * i + 0.3)) if changed else 1.0
        x = 140 + int((1 - a) * 900)
        tile(d, x, 470 + i * 150, 800, 125, r, p, hi=(r == 47))


def frame(kind, narr, t, vl):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    header(d)
    if kind == "hook":
        k = out_back(seg(t, 0.0, 0.4))
        outlined(d, (W / 2, 330), "魅力度ランキング", int(96 * (0.6 + 0.4 * k)), WHITE, sw=8)
        outlined(d, (W / 2, 500), "歴代ワースト", int(150 * (0.6 + 0.4 * k)), RED, stroke=WHITE, sw=8)
        sc = 3.0
        hot = {p: COLOR[p] for p in ID}
        kk = seg(t, 0.4, 0.9)
        if kk > 0:
            draw_map(im, hot if kk >= 1 else {}, W / 2 - 250 * sc, 1080 - 250 * sc, sc)
            d = ImageDraw.Draw(im)
            header(d)
            outlined(d, (W / 2, 330), "魅力度ランキング", 96, WHITE, sw=8)
            outlined(d, (W / 2, 500), "歴代ワースト", 150, RED, stroke=WHITE, sw=8)
    elif kind == "board1":
        board(d, t, vl, YEARS[:11], 0.0)
    elif kind == "board2":
        board(d, t, vl, YEARS[11:], 0.0)
    elif kind == "tally":
        outlined(d, (W / 2, 300), "最下位になった回数", 84, WHITE, sw=8)
        text(d, (W / 2, 400), "2009〜2026年(18回)", 44, (200, 204, 214), heavy=False, anchor="mm")
        for i, (p, c) in enumerate(LAST_COUNT):
            k = out_cubic(seg(t, 0.2 + 0.12 * i, 0.9 + 0.12 * i))
            y = 500 + i * 150
            wbar = int(560 * c / 12 * k)
            d.rounded_rectangle([300, y, 300 + max(wbar, 12), y + 110], radius=18, fill=COLOR[p])
            text(d, (120, y + 55), p, 60, WHITE, anchor="lm")
            text(d, (300 + max(wbar, 12) + 24, y + 55), f"{c}回", 60, WHITE, anchor="lm")
        kq = seg(t, LEAD + vl * 0.45, LEAD + vl * 0.45 + 0.35)
        if kq > 0:
            s = 1.5 - 0.5 * out_back(kq)
            d.rounded_rectangle([W / 2 - 380 * s, 1350 - 75 * s, W / 2 + 380 * s, 1350 + 75 * s], radius=30, fill=YELLOW, outline=INK, width=8)
            text(d, (W / 2, 1350), "本当にワースト？", int(84 * s), INK, anchor="mm")
    elif kind == "question":
        outlined(d, (W / 2, 300), "魅力度 × 幸福度", 96, WHITE, sw=8)
        outlined(d, (W / 2, 430), "真のワーストランキング", 80, RED, stroke=WHITE, sw=8)
        for i in range(5):
            k = out_cubic(seg(t, 0.3 + 0.12 * i, 0.9 + 0.12 * i))
            y = 540 + i * 150
            x = 140 + int((1 - k) * 900)
            d.rounded_rectangle([x, y, x + 800, y + 125], radius=22, fill=RED if i == 0 else GRAYC)
            text(d, (x + 40, y + 62), f"{i + 1}位", 54, WHITE, anchor="lm")
            text(d, (x + 460, y + 62), "？", 80, WHITE, anchor="mm")
    elif kind == "end":
        outlined(d, (W / 2, 520), "真のワースト1位は", 100, WHITE, sw=8)
        k = out_back(seg(t, 0.1, 0.5))
        outlined(d, (W / 2, 820), "？", int(400 * (0.5 + 0.5 * k)), YELLOW, sw=16)
        b = seg(t, 0.6, 1.0)
        if b > 0:
            s2 = 0.6 + 0.4 * out_back(b)
            d.rounded_rectangle([W / 2 - 300 * s2, 1300 - 70 * s2, W / 2 + 300 * s2, 1300 + 70 * s2], radius=70 * s2, fill=(220, 40, 40))
            text(d, (W / 2, 1300), "続きは本編で ▶", int(66 * s2), WHITE, anchor="mm")
        return im
    caption(d, narr, t, vl)
    return im


def cover(path):
    """縦サムネイル。答え(真のワースト1位)は出さない。"""
    im = vstage()
    sc = 3.6
    draw_map(im, {"茨城": RED}, W / 2 - 300 * sc, 960 - 210 * sc, sc)
    vs = vstage()   # 幕を上にかぶせ直す
    im.paste(vs.crop((0, 0, W, 90)), (0, 0))
    im.paste(vs.crop((0, 0, 30, H)), (0, 0))
    im.paste(vs.crop((W - 30, 0, W, H)), (W - 30, 0))
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 200), "新常識クロニクル", 60, TRIM, anchor="mm")
    outlined(d, (W / 2, 420), "都道府県魅力度ランキング", 74, WHITE, sw=8)
    outlined(d, (W / 2, 680), "歴代", 180, YELLOW, sw=14)
    outlined(d, (W / 2, 920), "ワースト", 220, RED, stroke=WHITE, sw=12)
    d.rounded_rectangle([W / 2 - 440, 1300, W / 2 + 440, 1450], radius=36, fill=RED, outline=WHITE, width=9)
    text(d, (W / 2, 1375), "茨城の最下位は18回中12回", 62, WHITE, anchor="mm")
    d.rounded_rectangle([W / 2 - 360, 1510, W / 2 + 360, 1620], radius=55, fill=YELLOW)
    text(d, (W / 2, 1565), "でも本当にワースト？", 64, INK, anchor="mm")
    im.save(path)
    return path


BASE = None
APPROVED = {"board1"}   # 聞き比べて選んでもらった声。作り直さない


def voice(narr, fresh=False):
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(narr)}".encode()).hexdigest()[:12]
    path = os.path.join(OUT, "voice", f"{key}.wav")
    if fresh or not os.path.exists(path):
        sf.write(path, narrate.synth(narr), RATE)
    a, _ = sf.read(path, dtype="float32")
    return np.asarray(a), path


def good_voice(i, narr):
    """読み間違い・余計な音がなくなるまで作り直す(5回まで)。聞き比べて選んだ声(APPROVED)はそのまま使う。"""
    v, path = voice(narr)
    if SCENES[i][0] in APPROVED:
        return v
    for _ in range(5):
        probs = voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)
        if tail:
            probs.append(f"最後に余計な音 {tail}")
        if not probs:
            return v
        print(f"  ! 場面{i} {probs[0]} → 作り直し", flush=True)
        v, path = voice(narr, fresh=True)
    raise SystemExit(f"場面{i}: 問題のない声が作れなかった")


def main():
    thumbs = os.path.join(OUT, "..", "thumbnails")
    if "--cover" in sys.argv:
        os.makedirs(thumbs, exist_ok=True)
        print(cover(os.path.join(thumbs, "miryokudo_worst_short.png")))
        return
    global BASE
    os.makedirs(OUT, exist_ok=True)
    BASE = vstage()
    if "--text" in sys.argv:
        for _, narr in SCENES:
            print(narrate.mm_text(narr))
        return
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
        dur = LEAD + vl + TAIL + (1.5 if kind == "end" else 0.5 if kind in ("board1", "board2", "tally", "question") else 0)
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
    out = os.path.join(OUT, "miryokudo_worst_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    os.makedirs(thumbs, exist_ok=True)
    cover(os.path.join(thumbs, "miryokudo_worst_short.png"))
    print("done:", out, f"{n / FPS:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
