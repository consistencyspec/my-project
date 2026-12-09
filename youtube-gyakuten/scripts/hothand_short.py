"""よく当たる売り場は本当？(ホットハンド編)のショート動画(縦 1080x1920・60秒以内)。wine_short.py と同じ作り。

宝くじ売り場 → カジノで確率派が圧勝 → 1985年「ホットハンドは錯覚」→ 2015年 計算の落とし穴、まで見せて止める。
落とし穴の中身(コインの話)・スポーツでの逆転・最終判定は出さず「続きは本編で」(ショートの決まり)。
  .venv/bin/python scripts/hothand_short.py          -> output/hothand_short/hothand_short.mp4
  .venv/bin/python scripts/hothand_short.py --cover  -> output/thumbnails/hothand_short.png(縦サムネイル)
声と読み方は本編(hothand_voice.py)と同じ設定。笑い声・はしゃいだ声は使わない。
"""
import os
import shutil
import subprocess
import sys

import numpy as np
import scipy.signal as ss
import soundfile as sf
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hothand_voice as hv  # noqa: E402  (本編の読み方の設定:年号=漢数字・得=とく など)
import hothand_war as hw  # noqa: E402
import narrate  # noqa: E402
import voice_check  # noqa: E402
from frames import BAD, GOOD, INK, LBL, PANEL, TRIM, WHITE, font, text  # noqa: E402
from motion import angle_at, out_back, out_cubic, reverse_stamp, seats_motion, seg  # noqa: E402
from wine_short_cover import vstage  # noqa: E402

W, H = 1080, 1920
FPS = 30
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "hothand_short")
COVER_SEC = 0.5
FINAL = 40   # 最後の場面:議席の数は「？」で隠す
LEAD, TAIL = 0.2, 0.35
RATE = narrate.RATE

# (見出し, パネルの文, [(議席が動き始める割合, 前, 後)], 止めた議席, ナレーション)
SCENES = [
    ("よく当たる\n売り場は本当？", None, [], 50,
     "年末ジャンボの季節。何時間も行列ができる、よく当たる売り場。そこで買うと、本当に当たりやすいんでしょうか？"),
    ("2008年", "当たりが出た売り場は\n売り上げ12〜38%増", [(0.72, 50, 44)], None,
     "2008年、アメリカの研究では、高額の当たりが出た売り場は、翌週の売り上げが12〜38%も増えていました。でも、1枚の当たる確率は、どこで買っても同じです。"),
    ("カジノ", "流れを読んで賭けても\n確率は変わらない", [(0.15, 44, 38), (0.6, 38, 35)], None,
     "カジノでも、勝ったお客さんほど、たくさん賭けるようになります。でも、ルーレットの確率は変わりません。確率派が圧勝です。"),
    ("1985年", "学者の結論\nホットハンドは錯覚", [(0.45, 35, 25)], None,
     "1985年には、学者も、続けて成功すると思うのは錯覚だ、と結論づけました。"),
    ("2015年", "スペインの経済学者が\n計算の落とし穴を発見", [(0.5, 25, 40)], None,
     "ところが2015年、スペインの経済学者が、その計算に、落とし穴を見つけます。"),
    ("勝つのは\nどっち？", "宝くじ・スポーツ・投資\n最終判定は本編で", [], FINAL,
     "流れは本当にあるのか。宝くじ、スポーツ、投資。勝つのはどっち？ 最終判定は、本編で。"),
]

BASE = None


def caption_chunks(narr):
    parts = [p + "。" for p in narr.replace("！", "！。").replace("？", "？。").split("。") if p.strip()]
    return [p.replace("！。", "！").replace("？。", "？") for p in parts]


def wrap(d, s, size, width):
    lines, cur = [], ""
    for ch in s:
        if d.textlength(cur + ch, font=font(size)) > width and cur and ch not in "、。！？」":
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    return lines + ([cur] if cur else [])


def frame(scene, t, voice_len, last):
    head, panel_text, flips, seats_static, narr = scene
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 140), "新常識クロニクル", 44, TRIM, anchor="mm")
    k = out_back(seg(t, 0.0, 0.35))
    if k > 0:
        lines = head.split("\n")
        size = int((110 if len(lines) > 1 else 150) * (0.6 + 0.4 * k))
        for i, ln in enumerate(lines):
            text(d, (W / 2, 280 + i * 130 + (0 if len(lines) > 1 else 30)), ln, size,
                 WHITE if i == 0 or len(lines) == 1 else GOOD, anchor="mm")
    if panel_text:
        a = out_cubic(seg(t, 0.25, 0.6))
        dx = int((1 - a) * 900)
        x0, y0, x1, y1 = 90 + dx, 500, W - 90 + dx, 780
        d.rounded_rectangle([x0 + 8, y0 + 12, x1 + 8, y1 + 12], radius=40, fill=(14, 19, 32))
        d.rounded_rectangle([x0, y0, x1, y1], radius=40, fill=PANEL)
        good_news = (flips[-1][2] > flips[0][1]) if flips else True
        for i, ln in enumerate(panel_text.split("\n")):
            size = int(min(70, 70 * 820 / max(1, d.textlength(ln, font=font(70)))))
            text(d, ((x0 + x1) / 2, y0 + 85 + i * 105), ln, size, INK if i == 0 else (GOOD if good_news else BAD), anchor="mm")
    else:   # つかみ:行列のできる売り場
        hw.shop(d, W / 2 - 170, 650, 300, "1等出ました")
        hw.queue(d, W / 2 + 10, 540, 5, 160)
    cx, cy, R = W / 2, 1290, 430
    good = seats_static if seats_static is not None else (flips[0][1] if flips else 50)
    before, after, p, q = good, good, 1.0, 1.0
    for start, b, a_ in flips:
        ts = LEAD + start * voice_len
        if t >= ts:
            before, after = b, a_
            p = out_cubic(seg(t, ts, ts + 0.9))
            q = seg(t, ts, ts + 1.6)
        elif before == after == good:
            before = after = b
    seats_motion(d, cx, cy, R, before, after, p, angle_at(before, after, q))
    shown = round(before + (after - before) * p)
    for x, lab, n, c in ((cx - R * 0.72, LBL[0], shown, GOOD), (cx + R * 0.72, LBL[1], 100 - shown, BAD)):
        text(d, (x, cy + 25), lab, 50, c, anchor="ma")
        text(d, (x, cy + 80), "？" if last else str(n), 110, WHITE, anchor="ma")
    for start, b, a_ in flips:
        if (b < 50 < a_) or (a_ < 50 < b):
            ts = LEAD + start * voice_len
            reverse_stamp(d, cx, cy - R * 0.62, 95, seg(t, ts + 0.8, ts + 1.2))
    if last:
        kk = seg(t, 0.4, 0.8)
        if kk > 0:
            sc = 1.5 - 0.5 * out_back(kk)
            r = 140 * sc
            sx, sy = cx, cy - 90
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(27, 36, 58), outline=(220, 60, 60), width=max(4, int(12 * sc)))
            text(d, (sx, sy - 30 * sc), "最終判定", int(54 * sc), (220, 60, 60), anchor="mm")
            text(d, (sx, sy + 40 * sc), "は本編で", int(36 * sc), WHITE, anchor="mm")
        b = seg(t, 1.6, 2.0)
        if b > 0:
            s2 = 0.6 + 0.4 * out_back(b)
            d.rounded_rectangle([W / 2 - 300 * s2, 1690 - 60 * s2, W / 2 + 300 * s2, 1690 + 60 * s2], radius=60 * s2, fill=(220, 40, 40))
            text(d, (W / 2, 1690), "続きは本編で ▶", int(60 * s2), WHITE, anchor="mm")
        return im
    chunks = caption_chunks(narr)
    total = sum(len(c) for c in chunks)
    acc, cur = 0, chunks[-1]
    for c in chunks:
        if t < LEAD + (acc + len(c)) / total * voice_len:
            cur = c
            break
        acc += len(c)
    lines = wrap(d, cur, 54, 900)
    y = 1700 - (len(lines) - 1) * 36
    for ln in lines:
        d.text((W / 2, y), ln, font=font(54), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=(14, 19, 32))
        y += 72
    return im


def cover(path):
    im = vstage()
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 260), "新常識クロニクル", 64, TRIM, anchor="mm")
    text(d, (W / 2, 440), "よく当たる", 150, WHITE, anchor="mm")
    text(d, (W / 2, 640), "売り場は本当？", 130, GOOD, anchor="mm")
    hw.shop(d, W / 2 - 180, 960, 340, "1等出ました")
    hw.queue(d, W / 2 + 20, 830, 5, 180)
    d.rounded_rectangle([90, 1210, W - 90, 1420], radius=40, fill=(220, 60, 60))
    text(d, (W / 2, 1270), "学者は「流れは錯覚」", 64, WHITE, anchor="mm")
    text(d, (W / 2, 1365), "それが大逆転！？", 76, WHITE, anchor="mm")
    for cx, lab, c in ((W / 2 - 230, LBL[0], GOOD), (W / 2 + 230, LBL[1], BAD)):
        d.rounded_rectangle([cx - 160, 1530, cx + 160, 1640], radius=55, fill=c)
        text(d, (cx, 1585), lab, 64, WHITE, anchor="mm")
    text(d, (W / 2, 1585), "vs", 60, TRIM, anchor="mm")
    im.save(path)
    return path


def voice(narr):
    """本編と同じ声。聞き取りで余計な音・読み間違いがあれば作り直す(最大3回)。"""
    a, _ = hv.voice(narr)
    for n in range(3):
        probs = voice_check.problems(narr, a, RATE)
        extra = voice_check.extra_sound(a, RATE)
        if extra:
            probs.append(f"最後に余計な音({extra[0]:.1f}秒)")
        if not probs:
            break
        print(f"  ! {narr[:16]}…: {probs[0][:70]} → 作り直し {n + 1}/3", flush=True)
        a, _ = hv.voice(narr, fresh=True)
    return trim_tail(narr, a)


def trim_tail(narr, a):
    """最後の言葉(句点の前の数文字)より後ろに声が入っていたら、そこで切る(「はぁ」などの変な声対策)。"""
    import re
    m = voice_check._load()
    segs, _ = m.transcribe(ss.resample_poly(a, 16000, RATE), language="ja", beam_size=5, word_timestamps=True)
    words = [w for s in segs for w in s.words]
    key = re.sub(r"[、。！？!?\s]", "", narr)[-2:]   # 例:「本編で。」→「編で」
    ends = [w.end for i, w in enumerate(words) if key in "".join(x.word for x in words[max(0, i - 2): i + 1]).replace(" ", "")]
    if not ends or ends[-1] >= words[-1].end - 0.05:
        return a
    cut = int((ends[-1] + 0.12) * RATE)
    print(f"  ✂ 最後の言葉のあとの音を切りました({ends[-1]:.2f}秒以降)", flush=True)
    fade = min(int(0.08 * RATE), len(a) - cut)
    b = a[:cut].copy()
    b[-fade:] *= np.linspace(1, 0, fade)
    return b


def main():
    os.makedirs(os.path.join(OUT, "..", "thumbnails"), exist_ok=True)
    cov_path = cover(os.path.join(OUT, "..", "thumbnails", "hothand_short.png"))
    if "--cover" in sys.argv:
        print(cov_path)
        return
    global BASE
    os.makedirs(hv.CACHE, exist_ok=True)
    BASE = vstage()
    tmp = os.path.join(OUT, "_frames")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    audio, n = [], 0
    for _ in range(int(COVER_SEC * FPS)):
        shutil.copy(cov_path, os.path.join(tmp, f"{n:05d}.png"))
        n += 1
    audio.append(np.zeros(int(round(int(COVER_SEC * FPS) / FPS * RATE)), dtype="float32"))
    for i, sc in enumerate(SCENES):
        last = i == len(SCENES) - 1
        v = voice(sc[4])
        vl = len(v) / RATE
        dur = LEAD + vl + TAIL + (1.2 if last else 0)
        frames = int(round(dur * FPS))
        for f in range(frames):
            frame(sc, f / FPS, vl, last).save(os.path.join(tmp, f"{n:05d}.png"))
            n += 1
        a = np.zeros(int(round(frames / FPS * RATE)), dtype="float32")
        a[int(LEAD * RATE): int(LEAD * RATE) + len(v)] = v[: len(a) - int(LEAD * RATE)]
        audio.append(a)
        print(f"{i + 1}/{len(SCENES)} {sc[0].splitlines()[0]} {dur:.1f}秒", flush=True)
    wav = os.path.join(OUT, "narration.wav")
    sf.write(wav, np.concatenate(audio), RATE)
    out = os.path.join(OUT, "hothand_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    print("done:", out, f"{n / FPS:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
