"""ぎっくり腰の回のショート(縦 1080x1920・約40秒)。「歴代の常識の変遷」の形。

1970年代「とにかく寝ていろ」→ 1978年「痛めたら、まず冷やせ」→ 1986年「安静は2日で十分」→ 1995年「寝ているより動け」
と、年ごとに「当時の常識」のカードがめくれ、古い常識は左の年表に×つきで積み上がる。
最後は「冷やす？温める？ 今の新常識は？」で止めて、答え(本編の結論)は出さない。
  .venv/bin/python scripts/gikkuri_short.py           -> output/gikkuri_short/gikkuri_short.mp4
  .venv/bin/python scripts/gikkuri_short.py --cover   -> output/thumbnails/gikkuri_short.png(縦サムネイル)
声と読み方の設定は本編(gikkuri_voice.py)と同じ。年の読みは voice_check.reading_check で聞き分け、
「千九百<#0.01#>七十年代」の間は voice_check.close_gap で 0.01秒に詰める(2026-12-12 の指示)。
"""
import hashlib
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402
import gikkuri_voice as wv  # noqa: E402  (読み方の設定)
import voice_check  # noqa: E402
from frames import CURTAIN, CURTAIN_DARK, INK, LW, STAGE, STAGE_LIGHT, TRIM, WHITE, font, line, text  # noqa: E402
from motion import out_back, out_cubic, seg  # noqa: E402

W, H = 1080, 1920
FPS = 30
RATE = narrate.RATE
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "gikkuri_short")
COVER_SEC = 0.5
LEAD, TAIL = 0.2, 0.35
YELLOW = (255, 214, 60)
RED = (225, 55, 45)
COLD = (74, 168, 255)
HOT = (255, 122, 61)
MOVE = (54, 201, 138)
REST = (154, 165, 181)

SCENES = [
    ("hook", "ぎっくり腰になったら、どうする？ その常識は、時代とともに、何度も変わってきました。"),
    ("era0", "1970年代まで、ぎっくり腰の常識は、とにかく寝ていろ。何週間も、ベッドで安静でした。"),
    ("era1", "1978年、ライス処置が登場。痛めたら、まず冷やせ、が新しい常識になります。"),
    ("era2", "1986年、安静は2日で十分、という研究が出ます。"),
    ("era3", "1995年には、寝ているより、普段どおり動くほうが早く治る、と分かりました。"),
    ("question", "そして残った論争が、冷やすのか、温めるのか。今の新常識は、どっちだと思いますか？"),
    ("end", "答えは、本編で。"),
]
# (年の表示, 常識, 色, 絵)
ERAS = [("1970年代", "とにかく\n寝ていろ", REST, "bed"), ("1978年", "痛めたら\nまず冷やせ", COLD, "ice"),
        ("1986年", "安静は\n2日で十分", MOVE, "days"), ("1995年", "寝ているより\n動け", MOVE, "walk")]
SHORT = ["寝ていろ", "冷やせ", "安静は2日", "動け"]
# 年の読みの聞き分け(場面 → (正しい読み, 間違った読み)のリスト)
READ = {"era0": [("せんきゅうひゃくななじゅうねんだい", "せんきゅうひゃくなじゅうねんだい")],
        "era1": [("せんきゅうひゃくななじゅうはちねん", "せんきゅうひゃくななじゅうはちとし"),
                 ("せんきゅうひゃくななじゅうはちねん", "せんきゅうひゃくなじゅうはちねん")],
        "era2": [("せんきゅうひゃくはちじゅうろくねん", "せんきゅうひゃくはちじゅうろくとし")],
        "era3": [("せんきゅうひゃくきゅうじゅうごねん", "せんきゅうひゃくきゅうじゅうごとし")]}
# 2026-12-12 指示:「2日で十分」の十分=じゅうぶん、1995年はもっとなめらかに(ひらがなで送る)
wv.SCENE_FIX[0:0] = [("2日で十分", [("十分", "じゅうぶん")]), ("1995年には", [("1995年", "せんきゅうひゃくきゅうじゅうごねん")])]
APPROVED = {"era2", "era3"}   # 聞き比べて選んでもらった声(2026-12-12 どちらもC)。作り直さない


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
    d.text(xy, s, font=font(size), fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke, align="center")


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


# ---------- 絵 ----------
def ice_pack(d, cx, cy, s):
    import math
    d.rounded_rectangle([cx - s, cy - s * 0.65, cx + s, cy + s * 0.65], radius=s * 0.3, fill=COLD, outline=INK, width=LW)
    for a in range(3):
        ang = math.pi * a / 3
        dx, dy = math.cos(ang) * s * 0.42, math.sin(ang) * s * 0.42
        line(d, [(cx - dx, cy - dy), (cx + dx, cy + dy)], WHITE, LW)


def heat_pack(d, cx, cy, s):
    import math
    d.rounded_rectangle([cx - s, cy - s * 0.55, cx + s, cy + s * 0.75], radius=s * 0.3, fill=HOT, outline=INK, width=LW)
    for i in (-1, 0, 1):
        x = cx + i * s * 0.45
        line(d, [(x + s * 0.08 * math.sin(j * 1.3), cy - s * 0.75 - j * s * 0.12) for j in range(6)], WHITE, LW)


def bed(d, cx, cy, s):
    d.rounded_rectangle([cx - s, cy, cx + s, cy + s * 0.35], radius=10, fill=(200, 205, 220), outline=INK, width=LW)
    line(d, [(cx - s, cy - s * 0.4), (cx - s, cy + s * 0.6)], INK, LW + 2)
    line(d, [(cx + s, cy + s * 0.05), (cx + s, cy + s * 0.6)], INK, LW + 2)
    d.ellipse([cx - s * 0.85, cy - s * 0.3, cx - s * 0.5, cy + s * 0.02], fill=(214, 228, 250), outline=INK, width=LW)
    d.rounded_rectangle([cx - s * 0.5, cy - s * 0.2, cx + s * 0.9, cy + s * 0.05], radius=20, fill=REST, outline=INK, width=LW)
    text(d, (cx + s * 0.6, cy - s * 0.6), "Zzz", int(s * 0.3), (120, 126, 140), anchor="mm")


def era_icon(d, kind, cx, cy):
    if kind == "bed":
        bed(d, cx, cy, 180)
    elif kind == "ice":
        ice_pack(d, cx, cy, 150)
    elif kind == "days":
        for i, (lab, v, c) in enumerate([("2日", 0.35, MOVE), ("7日", 1.0, REST)]):
            x = cx - 110 + i * 220
            h = 220 * v
            d.rounded_rectangle([x - 70, cy + 110 - h, x + 70, cy + 110], radius=14, fill=c)
            text(d, (x, cy + 160), lab, 48, INK, anchor="mm")
    else:   # 足あと
        for fx, fy in [(-150, 60), (-60, -20), (30, 60), (120, -20)]:
            d.ellipse([cx + fx - 30, cy + fy - 48, cx + fx + 30, cy + fy + 48], fill=MOVE)


def history(d, upto):
    """左上から、これまでの(古くなった)常識を×つきで積む。"""
    for i in range(upto):
        y = 235 + i * 76
        yr, _, c, _ = ERAS[i]
        s = f"{yr.replace('年代', 's').replace('年', '')} {SHORT[i]}"
        w = d.textlength(s, font=font(42)) + 50
        d.rounded_rectangle([70, y - 32, 70 + w, y + 32], radius=32, fill=(60, 68, 92))
        text(d, (95, y), s, 42, (210, 214, 224), anchor="lm")
        line(d, [(85, y), (55 + w, y)], RED, 7)


def era_card(im, i, t, vl):
    d = ImageDraw.Draw(im)
    history(d, i)
    yr, rule, c, icon = ERAS[i]
    x = int((1 - out_cubic(seg(t, 0.0, 0.35))) * 900)
    y0 = 235 + i * 76 + 40
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([90, y0, W - 90, y0 + 1040], radius=44, fill=(250, 248, 244), outline=c, width=14)
    cd.rounded_rectangle([90, y0, W - 90, y0 + 150], radius=44, fill=c)
    cd.rectangle([90, y0 + 100, W - 90, y0 + 150], fill=c)
    text(cd, (W / 2, y0 + 78), yr, 92, WHITE, anchor="mm")
    text(cd, (W / 2, y0 + 220), "当時の常識", 44, (120, 126, 140), anchor="mm")
    cd.multiline_text((W / 2, y0 + 400), rule, font=font(104), fill=INK, anchor="mm", align="center", spacing=20)
    era_icon(cd, icon, W / 2, y0 + 760)
    moved = card.transform(card.size, Image.AFFINE, (1, 0, -x, 0, 1, 0))
    im.paste(moved, (0, 0), moved)
    # 「新常識！」のはんこ(1978・1995)
    if i in (1, 3):
        kk = seg(t, LEAD + vl * 0.55, LEAD + vl * 0.55 + 0.3)
        if kk > 0:
            s = 1.6 - 0.6 * out_back(kk)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([W / 2 - 230, 1300 - 70, W / 2 + 230, 1300 + 70], radius=20, outline=RED, width=12,
                                 fill=(255, 255, 255, 235))
            text(ld, (W / 2, 1300), "新常識！", 90, RED, anchor="mm")
            lay = lay.rotate(-8, center=(W / 2, 1300), resample=Image.BICUBIC)
            part = lay.crop(lay.getbbox())
            r = part.resize((int(part.width * s), int(part.height * s)), Image.BICUBIC)
            im.paste(r, (int(W - 250 - r.width / 2), int(y0 + 610 - r.height / 2)), r)


def frame(kind, narr, t, vl):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    header(d)
    if kind == "hook":
        k = out_back(seg(t, 0.0, 0.4))
        outlined(d, (W / 2, 360), "ぎっくり腰の", int(100 * (0.6 + 0.4 * k)), WHITE, sw=8)
        outlined(d, (W / 2, 520), "常識", int(190 * (0.6 + 0.4 * k)), YELLOW, sw=12)
        outlined(d, (W / 2, 700), "歴代の変遷", int(120 * (0.6 + 0.4 * k)), RED, stroke=WHITE, sw=8)
        for j, (s, c) in enumerate(zip(SHORT[:2] + SHORT[3:] + ["？"], [REST, COLD, MOVE, YELLOW])):
            kk = out_back(seg(t, 0.6 + 0.25 * j, 0.95 + 0.25 * j))
            if kk > 0:
                y = 920 + j * 150
                w = (d.textlength(s, font=font(70)) + 90) * (0.6 + 0.4 * kk)
                d.rounded_rectangle([W / 2 - w / 2, y - 55, W / 2 + w / 2, y + 55], radius=55, fill=c)
                text(d, (W / 2, y), s, int(70 * (0.6 + 0.4 * kk)), WHITE if c != YELLOW else INK, anchor="mm")
                if j < 3:
                    text(d, (W / 2, y + 78), "▼", 34, TRIM, anchor="mm")
    elif kind.startswith("era"):
        era_card(im, int(kind[3]), t, vl)
        d = ImageDraw.Draw(im)
    elif kind == "question":
        history(d, 4)
        k = out_back(seg(t, 0.1, 0.5))
        y = 620
        for cx, lab, c, ic in ((300, "冷やす？", COLD, ice_pack), (W - 300, "温める？", HOT, heat_pack)):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([cx - 220, y, cx + 220, y + 520], radius=36, fill=(250, 248, 244), outline=c, width=12)
            ic(ld, cx, y + 190, 110)
            text(ld, (cx, y + 410), lab, 76, c, anchor="mm")
            if k > 0:
                im.paste(lay, (0, int((1 - k) * 300)), lay)
        d = ImageDraw.Draw(im)
        if k > 0:
            outlined(d, (W / 2, y + 260), "VS", 110, YELLOW, sw=10)
        kq = seg(t, LEAD + vl * 0.5, LEAD + vl * 0.5 + 0.35)
        if kq > 0:
            s = 1.4 - 0.4 * out_back(kq)
            d.rounded_rectangle([W / 2 - 400 * s, 1330 - 80 * s, W / 2 + 400 * s, 1330 + 80 * s], radius=36, fill=YELLOW, outline=INK, width=8)
            text(d, (W / 2, 1330), "今の新常識は？", int(88 * s), INK, anchor="mm")
    elif kind == "end":
        outlined(d, (W / 2, 480), "今の新常識は", 104, WHITE, sw=8)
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
    """縦サムネイル。答え(今の新常識)は出さない。"""
    im = vstage()
    d = ImageDraw.Draw(im)
    text(d, (W / 2, 200), "新常識クロニクル", 60, TRIM, anchor="mm")
    outlined(d, (W / 2, 400), "ぎっくり腰の", 110, WHITE, sw=10)
    outlined(d, (W / 2, 600), "常識", 230, YELLOW, sw=14)
    outlined(d, (W / 2, 800), "歴代の変遷", 140, RED, stroke=WHITE, sw=10)
    for j, (s, c) in enumerate([("寝ていろ", REST), ("冷やせ", COLD), ("動け", MOVE), ("？", YELLOW)]):
        y = 1010 + j * 170
        w = d.textlength(s, font=font(80)) + 110
        d.rounded_rectangle([W / 2 - w / 2, y - 62, W / 2 + w / 2, y + 62], radius=62, fill=c)
        text(d, (W / 2, y), s, 80, WHITE if c != YELLOW else INK, anchor="mm")
        if j < 3:
            text(d, (W / 2, y + 88), "▼", 38, TRIM, anchor="mm")
    im.save(path)
    return path


BASE = None


def voice(narr, fresh=False):
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(narr)}".encode()).hexdigest()[:12]
    path = os.path.join(OUT, "voice", f"{key}.wav")
    if fresh or not os.path.exists(path):
        sf.write(path, narrate.synth(narr), RATE)
    a, _ = sf.read(path, dtype="float32")
    return np.asarray(a), path


def fix_gap(kind, v):
    """era0:「千九百」と「七十年代」の間(0.3秒ほど)を 0.01秒に詰める。最初の 0.3〜1.6秒にある長い無音。"""
    if kind != "era0":
        return v
    gs = voice_check.silences(v, RATE, 0.3, 1.6, min_ms=150)
    if gs:
        v = voice_check.close_gap(v, RATE, *gs[0])
        # 詰めたあとも前後に 50ms ほどの小さな無音が残ることがあるので、もう一度詰める
        st = gs[0][0]
        rest = [g for g in voice_check.silences(v, RATE, st - 0.15, st + 0.15, min_ms=30)]
        if rest:
            v = voice_check.close_gap(v, RATE, *rest[0])
    return v


def good_voice(i, kind, narr):
    """読み間違い・余計な音・年の読み違いがなくなるまで作り直す(8回まで)。"""
    v, path = voice(narr)
    if kind in APPROVED:
        return v
    for _ in range(8):
        v2 = fix_gap(kind, v)
        probs = voice_check.problems(narr, v2, RATE)
        tail = voice_check.extra_sound(v2, RATE)
        if tail:
            probs.append(f"最後に余計な音 {tail}")
        for good, bad in READ.get(kind, []):
            r = voice_check.reading_check(v2, RATE, good, bad)
            if r:
                probs.append(r)
        if not probs:
            if v2 is not v:
                sf.write(path, v2, RATE)   # 詰めた声を保存(次からはそのまま使う)
            return v2
        print(f"  ! 場面{i} {probs[0]} → 作り直し", flush=True)
        v, path = voice(narr, fresh=True)
    raise SystemExit(f"場面{i}: 問題のない声が作れなかった")


def main():
    thumbs = os.path.join(OUT, "..", "thumbnails")
    os.makedirs(thumbs, exist_ok=True)
    if "--cover" in sys.argv:
        print(cover(os.path.join(thumbs, "gikkuri_short.png")))
        return
    global BASE
    os.makedirs(OUT, exist_ok=True)
    BASE = vstage()
    if "--text" in sys.argv:
        for _, narr in SCENES:
            print(narrate.mm_text(narr))
        return
    if "--stills" in sys.argv:
        d = os.path.join(OUT, "stills")
        os.makedirs(d, exist_ok=True)
        for i, (kind, narr) in enumerate(SCENES):
            frame(kind, narr, 4.0, 4.0).save(os.path.join(d, f"{i}_{kind}.png"))
        print(d)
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
        v = good_voice(i, kind, narr)
        vl = len(v) / RATE
        dur = LEAD + vl + TAIL + (1.5 if kind == "end" else 0.4)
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
    out = os.path.join(OUT, "gikkuri_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    cover(os.path.join(thumbs, "gikkuri_short.png"))
    print("done:", out, f"{n / FPS:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
