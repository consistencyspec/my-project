"""私大法学部 ランキング推移20年史 のショート動画(縦 1080x1920・約40秒)。miryokudo_short.py と同じ作り。

早稲田・慶應は別格 → 3位〜10位の8つの席が20年分パタパタ入れ替わる → 中央は3位から落ちて、また戻った(理由は「？」)
→ 推薦・内部進学を加味すると1位が入れ替わる(大学名は「？」)で止めて、答えは本編で。
  .venv/bin/python scripts/hougaku_short.py           -> output/hougaku_short/hougaku_short.mp4
  .venv/bin/python scripts/hougaku_short.py --cover   -> output/thumbnails/hougaku_short.png(縦サムネイル)
声と読み方の設定は本編(hougaku_story.py)と同じ。声は voice_check で読み間違い・余計な音を調べ、あれば作り直す。
順位は本編と同じくチャンネルの推定値なので、画面の下に常に「※順位はチャンネルの推定値」と出す。
"""
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_story as cs  # noqa: E402  (声の作り方)
import hougaku_story as hs  # noqa: E402  (データと読み方の設定)
import voice_check  # noqa: E402
from frames import CURTAIN, CURTAIN_DARK, INK, STAGE, STAGE_LIGHT, TRIM, WHITE, font, text  # noqa: E402
from motion import out_back, out_cubic, seg  # noqa: E402

W, H = 1080, 1920
FPS = 30
RATE = 24000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "hougaku_short")
COVER_SEC = 0.5
LEAD, TAIL = 0.2, 0.35
YELLOW = (255, 214, 60)
RED = (225, 55, 45)
GRAYTXT = (190, 196, 214)

SCENES = [
    ("hook", "私大法学部のランキング。早稲田と慶應は、20年間、ずっと別格です。"),
    ("board", "本当の戦いは、そのあと。8つの席を、MARCHと関関同立が、毎年奪い合ってきました。"),
    ("chuo", "かつてトップを争った中央は、ランキングを大きく落とし、そこから復活。いったい何があったのか。"),
    ("kami", "さらに、推薦と内部進学を加味すると、トップが入れ替わります。"),
    ("end", "答えは、本編で。"),
]
# 声に送る文章だけ直す(本編と同じ読み方の設定に加えて)
VOICE_FIX = [("関関同立", "かんかんどうりつ"), ("私大法学部", "しりつだいがく、ほうがくぶ")]


def voice_text(narr):
    narr = hs.voice_text(narr)
    for a, b in VOICE_FIX:
        narr = narr.replace(a, b)
    return narr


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
    y = 1700 - (len(lines) - 1) * 36
    for ln in lines:
        d.text((W / 2, y), ln, font=font(54), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=(14, 19, 32))
        y += 72


def header(d):
    text(d, (W / 2, 140), "新常識クロニクル", 44, TRIM, anchor="mm")
    text(d, (W / 2, 1855), "※順位はチャンネルの推定値", 30, GRAYTXT, heavy=False, anchor="mm")


def tile(d, x, y, w, h, rank, u):
    d.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=hs.rc(u))
    text(d, (x + 40, y + h / 2), f"{rank}位", 50, WHITE, anchor="lm")
    text(d, (x + w / 2 + 50, y + h / 2), u, 62, WHITE, anchor="mm")


def stamp(d, cx, cy, label, k, size=76, color=RED):
    s = 1.5 - 0.5 * out_back(k)
    w = d.textlength(label, font=font(size)) / 2 + 50
    d.rounded_rectangle([cx - w * s, cy - size * 0.95 * s, cx + w * s, cy + size * 0.95 * s], radius=30, fill=color, outline=WHITE, width=8)
    text(d, (cx, cy), label, int(size * s), WHITE, anchor="mm")


def chuo_chart(d, t, k_draw, box=(170, 520, 960, 1250)):
    """中央の順位の折れ線(上が3位)。k_draw で左から描いていく。"""
    x0, y0, x1, y1 = box
    ys = hs.YEARS
    lo, hi = 3, 7
    for r in (3, 5, 7):
        y = y0 + (r - lo) / (hi - lo) * (y1 - y0)
        d.line([(x0, y), (x1, y)], fill=(70, 84, 120), width=4)
        text(d, (x0 - 16, y), f"{r}位", 40, GRAYTXT, anchor="rm")
    n = len(ys)
    upto = k_draw * (n - 1)
    pts = []
    for i, y in enumerate(ys):
        if i > upto + 1e-6:
            break
        r = min(hs.ranks_all(y)["中央"], hi)
        pts.append((x0 + i * (x1 - x0) / (n - 1), y0 + (r - lo) / (hi - lo) * (y1 - y0)))
    if len(pts) >= 2:
        d.line(pts, fill=RED, width=20, joint="curve")
    for x, y in pts:
        d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=RED)
    text(d, (x0, y1 + 60), str(ys[0]), 40, GRAYTXT, anchor="mm")
    text(d, (x1, y1 + 60), str(ys[-1]), 40, GRAYTXT, anchor="mm")
    return pts


def frame(kind, narr, t, vl):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    header(d)
    if kind == "hook":
        k = out_back(seg(t, 0.0, 0.4))
        outlined(d, (W / 2, 300), "私大法学部", int(120 * (0.6 + 0.4 * k)), YELLOW)
        outlined(d, (W / 2, 450), "20年戦争", int(150 * (0.6 + 0.4 * k)), RED, stroke=WHITE, sw=8)
        base = 1300
        for dx, h, no, name in ((-170, 260, "2", "慶應"), (170, 360, "1", "早稲田")):
            kk = out_back(seg(t, 0.5 + (0.3 if no == "1" else 0), 1.0 + (0.3 if no == "1" else 0)))
            if kk <= 0:
                continue
            hh = h * (0.4 + 0.6 * kk)
            d.rounded_rectangle([W / 2 + dx - 150, base - hh, W / 2 + dx + 150, base], radius=20, fill=TRIM if no == "1" else (220, 224, 232))
            text(d, (W / 2 + dx, base - hh + 70), no, 96, INK, anchor="mm")
            text(d, (W / 2 + dx, base - hh - 55), name, 70, WHITE, anchor="mm")
        ks = seg(t, LEAD + vl * 0.6, LEAD + vl * 0.6 + 0.35)
        if ks > 0:
            stamp(d, W / 2, 1420, "20年間 別格", ks, 80)
    elif kind == "board":
        t0, t1 = LEAD + 0.6, LEAD + vl
        idx = int(min(len(hs.YEARS) - 1, max(0, (t - t0) / (t1 - t0) * len(hs.YEARS))))
        year = hs.YEARS[idx]
        outlined(d, (W / 2, 290), f"{year}年", 120, YELLOW)
        b = hs.BOARD[year][:8]
        rk = hs.ranks(year)
        for i, u in enumerate(b):
            a = out_cubic(seg(t, 0.05 * i, 0.05 * i + 0.4))
            x = 140 + int((1 - a) * 900)
            tile(d, x, 400 + i * 128, 800, 108, rk[u], u)
        d.rounded_rectangle([W / 2 - 330, 1460, W / 2 + 330, 1560], radius=50, fill=YELLOW)
        text(d, (W / 2, 1510), "8つの席を奪い合い", 60, INK, anchor="mm")
    elif kind == "chuo":
        outlined(d, (W / 2, 300), "中央のランキング", 96, WHITE, sw=8)
        k = out_cubic(seg(t, LEAD + 0.2, LEAD + vl * 0.7))
        pts = chuo_chart(d, t, k)
        low = max(range(len(pts)), key=lambda i: pts[i][1]) if pts else None
        if k > 0.45 and low is not None:
            text(d, (pts[low][0], pts[low][1] + 70), "どん底", 50, (150, 190, 255), anchor="mm")
        kq = seg(t, LEAD + vl * 0.75, LEAD + vl * 0.75 + 0.35)
        if kq > 0:
            stamp(d, W / 2, 1480, "何があった？", kq, 80)
    elif kind == "kami":
        outlined(d, (W / 2, 290), "推薦・内部進学を", 84, WHITE, sw=8)
        outlined(d, (W / 2, 400), "加味すると…", 84, YELLOW, sw=8)
        n = len(hs.BOARD[hs.LAST])
        for i in range(n):
            k = out_cubic(seg(t, 0.2 + 0.1 * i, 0.8 + 0.1 * i))
            y = 500 + i * 118
            wbar = int(620 * (1 - i * 0.07) * k)
            d.rounded_rectangle([300, y, 300 + max(wbar, 10), y + 90], radius=18, fill=YELLOW if i == 0 else (150, 165, 200))
            text(d, (120, y + 45), f"{i + 1}位", 52, WHITE, anchor="lm")
            text(d, (300 + max(wbar, 10) + 20, y + 45), "？", 60, WHITE, anchor="lm")
        kq = seg(t, LEAD + vl * 0.6, LEAD + vl * 0.6 + 0.35)
        if kq > 0:
            stamp(d, W / 2, 1520, "トップが入れ替わる", kq, 70)
    elif kind == "end":
        outlined(d, (W / 2, 480), "中央に何が？", 110, WHITE, sw=8)
        outlined(d, (W / 2, 640), "加味した1位は？", 100, YELLOW, sw=8)
        k = out_back(seg(t, 0.1, 0.5))
        outlined(d, (W / 2, 930), "？", int(330 * (0.5 + 0.5 * k)), YELLOW, sw=16)
        b = seg(t, 0.6, 1.0)
        if b > 0:
            s2 = 0.6 + 0.4 * out_back(b)
            d.rounded_rectangle([W / 2 - 300 * s2, 1300 - 70 * s2, W / 2 + 300 * s2, 1300 + 70 * s2], radius=70 * s2, fill=(220, 40, 40))
            text(d, (W / 2, 1300), "続きは本編で ▶", int(66 * s2), WHITE, anchor="mm")
        return im
    caption(d, narr, t, vl)
    return im


def cover(path):
    """ショート用の縦サムネイル。本編のサムネイルと同じく「中央法の復活劇」。答えは出さない。"""
    im = vstage()
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 200), "新常識クロニクル", 60, TRIM, anchor="mm")
    outlined(d, (W / 2, 360), "私大法学部 20年史", 80, WHITE, sw=8)
    chuo_chart(d, 0, 1.0, box=(170, 1050, 960, 1330))
    outlined(d, (W / 2, 580), "中央法の", 160, YELLOW, sw=14)
    outlined(d, (W / 2, 820), "復活劇", 250, RED, stroke=WHITE, sw=12)
    d.rounded_rectangle([W / 2 - 440, 1460, W / 2 + 440, 1600], radius=36, fill=RED, outline=WHITE, width=9)
    text(d, (W / 2, 1530), "推薦・内部進学も加味", 66, WHITE, anchor="mm")
    text(d, (W / 2, 1680), "※順位はチャンネルの推定値", 36, GRAYTXT, heavy=False, anchor="mm")
    im.save(path)
    return path


BASE = None


def good_voice(i, narr):
    """読み間違い・余計な音がなくなるまで作り直す(5回まで)。"""
    cache = os.path.join(OUT, "voice")
    v = cs.voice_for(i, voice_text(narr), cache)
    for _ in range(5):
        probs = voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)
        if tail:
            probs.append(f"最後に余計な音 {tail}")
        if not probs:
            return v
        print(f"  ! 場面{i} {probs[0]} → 作り直し", flush=True)
        v = cs.voice_for(i, voice_text(narr), cache, fresh=True)
    print(f"  !! 場面{i}: 問題が残った({probs})", flush=True)
    return v


def main():
    if "--cover" in sys.argv:
        os.makedirs(os.path.join(OUT, "..", "thumbnails"), exist_ok=True)
        print(cover(os.path.join(OUT, "..", "thumbnails", "hougaku_short.png")))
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
        dur = LEAD + vl + TAIL + (1.5 if kind == "end" else 0.5 if kind in ("board", "chuo", "kami") else 0)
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
    out = os.path.join(OUT, "hougaku_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    print("done:", out, f"{n / FPS:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
