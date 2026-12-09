"""赤ワイン編の追加ショート「レブロンが赤ワインをやめた！」(縦 1080x1920・約45秒)。

NBAのレブロン・ジェームズ選手をモデルにした似顔絵風のキャラ(star_char.py)で、
「心臓にいいと聞いて毎日飲んでいた → 2025年にやめた → 最新の研究のせい？」から本編に誘う。
本人が話したやめた理由は「腰のケガからの復帰のため」。研究が理由だとは言わない(事実と違うので)。
  .venv/bin/python scripts/wine_lebron_short.py           -> output/wine_lebron_short/wine_lebron_short.mp4
  .venv/bin/python scripts/wine_lebron_short.py --cover   -> output/thumbnails/wine_lebron_short.png
出典:ESPN のインタビュー(2021年12月「ワインはほぼ毎日。心臓にいいと聞いた」)、
     ESPN デイブ・マクメナミン記者の報道と本人のポッドキャスト「Mind the Game」(2025-26年シーズン初め、腰の坐骨神経痛のリハビリ中にワインとクッキーをやめた)
"""
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coffee_story as cs  # noqa: E402
import wine_short as ws  # noqa: E402  (赤ワインの読み方・舞台・字幕・議席の場面をそのまま使う)
from frames import BAD, GOOD, INK, PANEL, SUB, TRIM, WHITE, font, text  # noqa: E402
from motion import out_back, out_cubic, seg  # noqa: E402
from star_char import star  # noqa: E402

cs.VOICE_FIX[:0] = [("と明かします", "と、あかします"), ("いい派が78議席を取る", "いい派が、ななじゅうはち議席を取る")]   # 「訳します」に聞こえないように/78は候補D

W, H, FPS = ws.W, ws.H, ws.FPS
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "wine_lebron_short")
LEAD, TAIL = ws.LEAD, ws.TAIL
FINAL = ws.FINAL

# キャラの場面:("char", 見出し, パネル, グラス("hold"/"cross"/"swap"=持っている→×), 顔, ナレーション)
# 議席の場面:("seats", 見出し, 年, パネル, flips, 静止の議席, ナレーション) → wine_short.frame で描く
SCENES = [
    ("char", "レブロンが\n赤ワインをやめた！", None, "swap", "firm",
     "NBAのスーパースター、レブロン・ジェームズ選手が、赤ワインをやめました。"),
    ("char", "2021年", "ワインはほぼ毎日\n心臓にいいと聞いて", "hold", "smile",
     "ワイン好きで有名な彼は、2021年のインタビューで、ワインはほぼ毎日飲んでいる、心臓にいいと聞いたから、と話していました。"),
    ("char", "2025年", "腰のケガのリハビリ中\nワインとクッキーをやめた", "swap", "firm",
     "ところが2025年、腰のケガのリハビリ中に、ワインと、大好きなクッキーをやめた、と明かします。"),
    ("char", "最新の研究のせい？", "本人の理由は\nケガからの復帰のため", "none", "think",
     "最新の研究に影響されたのでしょうか？ 本人が話した理由は、ケガからの復帰のため。でも実は、研究の世界でも、赤ワインの評価は大きく揺れていたんです。"),
    ("seats", "心臓にいい？", None, "一時は78議席の圧勝\nその後、落とし穴が…", [(0.05, 50, 66), (0.2, 66, 78), (0.6, 78, 66), (0.75, 66, 56)], None,
     "ワインを飲む人は、心臓病が少ない。一時は、いい派が78議席を取る、圧勝でした。ところがその後、研究の落とし穴が、次々と見つかります。"),
    ("seats", "最終結果は？", None, "赤ワインは心臓にいい？\n答えは本編で", [], FINAL,
     "赤ワインは、本当に心臓にいいのか？ 最終結果は、本編で。"),
]


def caption(d, narr, t, voice_len):
    chunks = ws.caption_chunks(narr)
    total = sum(len(c) for c in chunks)
    acc, cur = 0, chunks[-1]
    for c in chunks:
        if t < LEAD + (acc + len(c)) / total * voice_len:
            cur = c
            break
        acc += len(c)
    lines = ws.wrap(d, cur, 54, 900)
    y = 1700 - (len(lines) - 1) * 36
    for ln in lines:
        d.text((W / 2, y), ln, font=font(54), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=(14, 19, 32))
        y += 72


def char_frame(scene, t, voice_len):
    _, head, panel_text, glass, mood, narr = scene
    im = ws.BASE.copy()
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 140), "新常識クロニクル", 44, TRIM, anchor="mm")
    k = out_back(seg(t, 0.0, 0.35))
    if k > 0:
        lines = head.split("\n")
        base = min(130, min(130 * 940 / d.textlength(ln, font=font(130)) for ln in lines))
        size = int(base * (0.6 + 0.4 * k))
        for i, ln in enumerate(lines):
            text(d, (W / 2, 270 + i * 135 + (0 if len(lines) > 1 else 40)), ln, size, WHITE if i == 0 else BAD, anchor="mm")
    # キャラ(下から出てくる)
    a = out_cubic(seg(t, 0.1, 0.5))
    g = glass
    if glass == "swap":
        g = "cross" if t > LEAD + 0.25 * voice_len else "hold"
    star(d, W / 2 - 60, 690 + (1 - a) * 300, 330, glass=g, mood=mood)
    if mood == "think":
        for i, (qx, qy, qs) in enumerate(((W / 2 + 230, 560, 120), (W / 2 + 330, 470, 90))):
            if seg(t, 0.5 + i * 0.2, 0.8 + i * 0.2) > 0:
                text(d, (qx, qy), "？", qs, TRIM, anchor="mm")
    # パネル(下・すべり込む)
    if panel_text:
        a = out_cubic(seg(t, 0.25, 0.6))
        dx = int((1 - a) * 900)
        x0, y0, x1, y1 = 90 + dx, 1250, W - 90 + dx, 1530
        d.rounded_rectangle([x0 + 8, y0 + 12, x1 + 8, y1 + 12], radius=40, fill=(14, 19, 32))
        d.rounded_rectangle([x0, y0, x1, y1], radius=40, fill=PANEL)
        for i, ln in enumerate(panel_text.split("\n")):
            size = int(min(66, 66 * 820 / max(1, d.textlength(ln, font=font(66)))))
            text(d, ((x0 + x1) / 2, y0 + 85 + i * 105), ln, size, INK if i == 0 else (GOOD if glass == "hold" else BAD), anchor="mm")
    text(d, (W - 60, H - 50), "※イラストはイメージです", 30, SUB, anchor="rm")
    caption(d, narr, t, voice_len)
    return im


def frame(scene, t, dur, voice_len):
    if scene[0] == "char":
        return char_frame(scene, t, voice_len)
    return ws.frame(scene[1:], t, dur, voice_len)


def cover(path):
    """縦サムネイル(1080x1920)。答え(最終結果)は出さない。"""
    im = ws.vstage()
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 230), "新常識クロニクル", 64, TRIM, anchor="mm")
    text(d, (W / 2, 400), "レブロンが", 140, WHITE, anchor="mm")
    text(d, (W / 2, 570), "赤ワインを", 140, WHITE, anchor="mm")
    text(d, (W / 2, 740), "やめた！", 150, BAD, anchor="mm")
    star(d, W / 2 - 60, 1060, 290, glass="cross", mood="firm")
    d.rounded_rectangle([90, 1500, W - 90, 1730], radius=40, fill=(220, 60, 60))
    text(d, (W / 2, 1565), "「心臓にいい」と聞いて", 64, WHITE, anchor="mm")
    text(d, (W / 2, 1665), "毎日飲んでいたのに…", 70, WHITE, anchor="mm")
    text(d, (W - 60, H - 50), "※イラストはイメージです", 30, SUB, anchor="rm")
    im.save(path)
    return path


def main():
    thumbs = os.path.join(OUT, "..", "thumbnails")
    if "--cover" in sys.argv:
        os.makedirs(thumbs, exist_ok=True)
        print(cover(os.path.join(thumbs, "wine_lebron_short.png")))
        return
    if "--still" in sys.argv:   # 各場面の途中のコマを確かめる
        ws.BASE = ws.vstage()
        os.makedirs(OUT, exist_ok=True)
        for i, sc in enumerate(SCENES):
            frame(sc, 3.0, 6.0, 5.0).save(os.path.join(OUT, f"still_{i}.png"))
        return
    ws.BASE = ws.vstage()
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, "_frames")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    audio, n = [], 0
    cov = os.path.join(OUT, "_cover.png")
    cover(cov)
    for _ in range(int(ws.COVER_SEC * FPS)):
        shutil.copy(cov, os.path.join(tmp, f"{n:05d}.png"))
        n += 1
    audio.append(np.zeros(int(round(int(ws.COVER_SEC * FPS) / FPS * 24000)), dtype="float32"))
    for i, sc in enumerate(SCENES):
        v = cs.voice_for(i, sc[-1], os.path.join(OUT, "voice"))
        vl = len(v) / 24000
        dur = LEAD + vl + TAIL + (1.2 if i == len(SCENES) - 1 else 0)
        frames = int(round(dur * FPS))
        for f in range(frames):
            frame(sc, f / FPS, dur, vl).save(os.path.join(tmp, f"{n:05d}.png"))
            n += 1
        a = np.zeros(int(round(frames / FPS * 24000)), dtype="float32")
        a[int(LEAD * 24000): int(LEAD * 24000) + len(v)] = v[: len(a) - int(LEAD * 24000)]
        audio.append(a)
        print(f"{i + 1}/{len(SCENES)} {sc[1].splitlines()[0]} {dur:.1f}秒", flush=True)
    wav = os.path.join(OUT, "narration.wav")
    sf.write(wav, np.concatenate(audio), 24000)
    out = os.path.join(OUT, "wine_lebron_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    print("done:", out, f"{n / FPS:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
