"""コーヒーの回へ誘導するショート(縦 1080x1920・アニメのコント仕立て)。

日曜の昼、コーヒーを入れる旦那に奥さんが「飲み過ぎじゃない？」。どっちの研究が正しいの？→ 答えは本編で。
絵は静止画で、動くのは「声」と「効果音」が鳴っているときだけ(口パク・体の弾み・擬音のポップ・揺れ)。
声は MiniMax(旦那=男声・奥さん=女声。どちらもコミカル寄りの声)。効果音と BGM はこのスクリプトで合成する。

  .venv/bin/python scripts/coffee_skit_short.py            -> output/coffee_skit/coffee_skit.mp4
  .venv/bin/python scripts/coffee_skit_short.py --stills   -> 各カットの静止画だけ(確認用)
  .venv/bin/python scripts/coffee_skit_short.py --thumb    -> output/coffee_skit/coffee_skit_thumbnail.png(縦1080x1920)
声は output/coffee_skit/voice/ にキャッシュする(台詞や声の設定を変えると作り直す)。
"""
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import font, mug  # noqa: E402

W, H = 1080, 1920
FPS = 30
SR = 24000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "coffee_skit")

# ---------------- 声(MiniMax) ----------------
MODEL = "speech-2.8-hd"
VOICES = {   # 声を変えるときはここだけ直す
    "夫": dict(voice_id="Japanese_GenerousIzakayaOwner", speed=1.12, pitch=0),   # 陽気な中年男性
    "妻": dict(voice_id="Japanese_DecisivePrincess", speed=1.15, pitch=1),      # きっぱりしたツッコミ
}
# 笑い声・はしゃいだ声になる感情(happy / surprised / fluent)は使わない(シリーズ共通の決まり)

# ---------------- 色・線 ----------------
LINE = (74, 48, 38)       # こげ茶の太い線(全部の絵で共通)
SKIN = (255, 226, 196)
CHEEK = (250, 170, 160)
LW = 11

# ---------------- 台本 ----------------
# カット:(背景, 登場する人[(名前, ポーズ, x, y, 大きさ)], 出来事[(秒, 種類, 中身)], 長さの余白)
#   出来事の種類:"voice"=(話す人, 字幕, 声に送る文) / "sfx"=(効果音, 擬音の文字, x, y) / "title"=文字
CUTS = [
    dict(bg="kitchen", cast=[("夫", "pour", 290, 1700, 1.0)], events=[
        (0.15, "sfx", ("chime", None, 0, 0)),
        (0.15, "title", "日曜の昼"),
        (1.25, "voice", ("夫", "さーて、コーヒーでも入れるか", "さーて、コーヒーでも入れるか")),
        (1.3, "sfx", ("pour", "コポコポ…", 780, 780)),
    ], tail=0.3),
    dict(bg="kitchen", cast=[("夫", "pour", 250, 1700, 0.95), ("妻", "sus", 840, 1720, 0.98)], enter="妻", events=[
        (0.05, "sfx", ("slide", "ヌッ", 830, 560)),
        (0.55, "voice", ("妻", "あんた、飲み過ぎじゃない？", "あんた、のみすぎじゃない？")),
    ], tail=0.35),
    dict(bg="blue", cast=[("夫", "proud", 540, 1950, 1.45)], events=[
        (0.2, "voice", ("夫", "え？ 1日4、5杯なら良いらしいぞ", "え？ いちにちしごはいなら、いいらしいぞ")),
        (0.25, "sfx", ("kira", "キラーン", 790, 170)),
    ], tail=0.3),
    dict(bg="pink", cast=[("妻", "angry_g", 540, 1960, 1.45)], events=[
        (0.05, "sfx", ("don", "ドーン", 250, 190)),
        (0.3, "voice", ("妻", "は？ 最近の研究知らないの？", "は？ 最近の研究、知らないの？")),
    ], tail=0.3),
    dict(bg="gray", cast=[("夫", "doubt_g", 540, 1950, 1.45)], events=[
        (0.05, "sfx", ("gaan", "ガーン", 260, 190)),
        (0.75, "voice", ("夫", "いや、俺のも最新の研究って\n言ってたような…", "いや、おれのも、最新の研究って、言ってたような…")),
    ], tail=0.45, bgm_off=True),
    dict(bg="burst", cast=[("夫", "shout", 300, 1800, 0.95), ("妻", "shout", 790, 1810, 0.93)], events=[
        (0.1, "sfx", ("crash", None, 0, 0)),
        (0.15, "voice", ("夫", "どっちなんだよ！", "どっちなんだよ！")),
        (0.15, "voice", ("妻", "", "どっちなのよ！")),
    ], tail=0.35),
    dict(bg="end", cast=[], events=[
        (0.1, "sfx", ("jingle", None, 0, 0)),
        (0.45, "voice", ("妻", "答えは本編で！", "答えは、ほんぺんで！")),
        ("+0.12", "voice", ("妻", "下のリンクからどうぞ！", "したのリンクから、どうぞ！")),
        ("+0.0", "sfx", ("pikon", None, 0, 0)),
        ("+0.55", "sfx", ("pikon", None, 0, 0)),
        ("+0.55", "sfx", ("pikon", None, 0, 0)),
    ], tail=1.2),
]


# ================= 声 =================
def voice(who, text):
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    vs = dict(VOICES[who], vol=1)
    key = hashlib.md5(json.dumps([MODEL, vs, text], ensure_ascii=False).encode()).hexdigest()[:12]
    path = os.path.join(OUT, "voice", f"{key}.wav")
    if not os.path.exists(path):
        body = {"model": MODEL, "text": text, "stream": False, "language_boost": "Japanese", "output_format": "hex",
                "voice_setting": vs, "pronunciation_dict": {"tone": ["コーヒー/こおひい"]},
                "audio_setting": {"sample_rate": SR, "format": "wav", "channel": 1}}
        for attempt in range(4):
            req = urllib.request.Request("https://api.minimax.io/v1/t2a_v2", data=json.dumps(body).encode(),
                                         headers={"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"})
            j = json.load(urllib.request.urlopen(req, timeout=180))
            code = j["base_resp"]["status_code"]
            if code == 0:
                open(path, "wb").write(bytes.fromhex(j["data"]["audio"]))
                break
            if code in (1001, 1002, 1039):
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f"MiniMax error {code}: {j['base_resp']['status_msg']}")
        print(f"  声を作成: {who} {text}", flush=True)
    a, sr = sf.read(path, dtype="float32")
    a = a if a.ndim == 1 else a.mean(axis=1)
    # 前後の無音を切る
    idx = np.where(np.abs(a) > 0.01)[0]
    return a[max(0, idx[0] - 600): idx[-1] + 1200] if len(idx) else a


# ================= 効果音・BGM(合成) =================
def env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def tone(freq, dur, r=0.25, kind="sine", vol=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(freq, n)) / SR if np.ndim(freq) else 2 * np.pi * freq * t
    w = np.sin(ph) if kind == "sine" else (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph))
    return (w * env(n, r=r) * vol).astype("float32")


def mix_at(buf, a, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    a = a[: len(buf) - i]
    buf[i: i + len(a)] += a * gain


def sfx(name):
    rng = np.random.default_rng(len(name))
    if name == "chime":       # ポワン
        out = np.zeros(int(1.2 * SR), "float32")
        for k, f in enumerate((784, 988, 1175)):
            mix_at(out, tone(f, 1.0, 0.35, "bell", 0.28), k * 0.09)
        return out
    if name == "pour":        # コポコポ
        out = np.zeros(int(1.8 * SR), "float32")
        for k in range(16):
            f0 = rng.uniform(380, 700)
            d = rng.uniform(0.04, 0.08)
            n = int(d * SR)
            blip = np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f0 * 1.9, n)) / SR) * np.hanning(n) * 0.35
            mix_at(out, blip.astype("float32"), k * 0.1 + rng.uniform(0, 0.04))
        return out
    if name == "slide":       # ヌッ(スライドホイッスルを下から上へ)
        n = int(0.45 * SR)
        f = np.linspace(300, 1100, n) ** 1.0
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(n) * 0.3).astype("float32")
    if name == "kira":        # キラーン
        out = np.zeros(int(1.3 * SR), "float32")
        for k, f in enumerate((1568, 2093, 2637, 3136, 4186)):
            mix_at(out, tone(f, 0.9, 0.3, "sine", 0.16), k * 0.05)
        return out
    if name == "don":         # ドーン(低い太鼓)
        n = int(0.8 * SR)
        f = np.linspace(120, 45, n)
        a = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.22) * 0.9
        a += rng.normal(0, 1, n) * env(n, 0.001, 0.03) * 0.25
        return a.astype("float32")
    if name == "gaan":        # ガーン(不協和音のピアノ)
        out = np.zeros(int(1.6 * SR), "float32")
        for f in (98, 104, 147, 156, 208):
            mix_at(out, tone(f, 1.6, 0.6, "bell", 0.18), 0)
        return np.tanh(out * 1.6).astype("float32")
    if name == "crash":       # どっちなんだよ！(ジャン！)
        n = int(0.9 * SR)
        a = rng.normal(0, 1, n) * env(n, 0.002, 0.18) * 0.22
        for f in (262, 330, 392, 523):
            a += tone(f, 0.9, 0.3, "bell", 0.16)
        return a.astype("float32")
    if name == "pikon":       # ピコン(矢印が弾む)
        out = tone(1319, 0.25, 0.06, "bell", 0.22)
        mix_at(out, tone(1760, 0.2, 0.05, "bell", 0.18), 0.06)
        return out
    if name == "jingle":      # しめのジングル
        out = np.zeros(int(1.6 * SR), "float32")
        for k, f in enumerate((523, 659, 784, 1047)):
            mix_at(out, tone(f, 0.6, 0.18, "bell", 0.22), k * 0.11)
        mix_at(out, tone(1047, 1.0, 0.4, "bell", 0.2), 0.5)
        mix_at(out, tone(523, 1.0, 0.4, "bell", 0.15), 0.5)
        return out
    raise KeyError(name)


def bgm(dur):
    """のんきな日曜の昼の BGM(マリンバ風・ゆるいベース)。"""
    bpm = 112
    beat = 60 / bpm
    out = np.zeros(int(dur * SR) + SR, "float32")
    mel = [72, 76, 79, 76, 77, 74, 71, 74, 72, 76, 79, 84, 81, 79, 76, 74]
    bass = [48, 55, 53, 55]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    i = 0
    while i * beat / 2 < dur:
        m = mel[i % len(mel)]
        if i % 8 != 7:
            mix_at(out, tone(hz(m), 0.35, 0.09, "bell", 0.07), i * beat / 2)
        if i % 2 == 0:
            mix_at(out, tone(hz(bass[(i // 4) % 4]), 0.5, 0.18, "sine", 0.12), i * beat / 2)
        i += 1
    return out


# ================= 絵 =================
SS = 2   # なめらかに描くための倍率


def oline(d, pts, w, fill):
    """ふちどりつきの太い線(腕など)。"""
    pts = [(x * SS, y * SS) for x, y in pts]
    for col, ww in ((LINE, (w + 2 * LW) * SS), (fill, w * SS)):
        d.line(pts, fill=col, width=int(ww), joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - ww / 2, y - ww / 2, x + ww / 2, y + ww / 2], fill=col)


def E(d, box, fill=None, w=LW, outline=LINE):
    d.ellipse([v * SS for v in box], fill=fill, outline=outline if w else None, width=int(w * SS))


def L(d, pts, w=LW, col=LINE):
    pts = [(x * SS, y * SS) for x, y in pts]
    d.line(pts, fill=col, width=int(w * SS), joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = w * SS / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def A(d, box, a0, a1, w=LW, col=LINE):
    d.arc([v * SS for v in box], a0, a1, fill=col, width=int(w * SS))


def P(d, pts, fill, w=LW):
    pts = [(x * SS, y * SS) for x, y in pts]
    d.polygon(pts, fill=fill)
    d.line(pts + [pts[0]], fill=LINE, width=int(w * SS), joint="curve")


def hand(d, x, y, r=34):
    E(d, [x - r, y - r, x + r, y + r], SKIN)


def mouth(d, cx, cy, size, state, kind):
    """state 0=閉じ 1=半開き 2=開き。kind で口の形を変える。"""
    if state == 0:
        if kind == "smile":
            A(d, [cx - size, cy - size * 0.7, cx + size, cy + size * 0.5], 20, 160)
        elif kind == "frown":
            A(d, [cx - size * 0.8, cy, cx + size * 0.8, cy + size * 0.9], 200, 340)
        elif kind == "wavy":
            L(d, [(cx - size, cy), (cx - size / 2, cy - 8), (cx, cy), (cx + size / 2, cy - 8), (cx + size, cy)], 8)
        else:
            L(d, [(cx - size * 0.6, cy), (cx + size * 0.6, cy)], 9)
        return
    h = size * (0.55 if state == 1 else 1.0)
    wdt = size * (0.85 if state == 1 else 1.0)
    E(d, [cx - wdt, cy - h * 0.5, cx + wdt, cy + h], (150, 40, 50), 9)
    E(d, [cx - wdt * 0.55, cy + h * 0.35, cx + wdt * 0.55, cy + h * 0.95], (240, 110, 120), 0)


# ---------------- 劇画タッチの顔(ドーン・ガーンのカットだけ) ----------------
SKIN_G = (248, 212, 178)
INK_G = (34, 24, 22)


def mx(pts):
    """左右反転(顔の中心 x=500)。"""
    return [(1000 - x, y) for x, y in pts]


def hatch(im, poly, spacing=16, w=4, col=INK_G, ang=45, alpha=255):
    """poly の中だけに平行線(影のハッチング)を引く。"""
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon([(x * SS, y * SS) for x, y in poly], fill=255)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    xs, ys = [x for x, _ in poly], [y for _, y in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    span = (x1 - x0) + (y1 - y0)
    if ang == 90:
        for x in np.arange(x0, x1, spacing):
            ld.line([(x * SS, y0 * SS), (x * SS, y1 * SS)], fill=col + (alpha,), width=int(w * SS))
    else:
        t = math.tan(math.radians(ang))
        for k in np.arange(-span, span, spacing):
            ld.line([((x0 + k) * SS, y1 * SS), ((x0 + k + (y1 - y0) / t) * SS, y0 * SS)], fill=col + (alpha,), width=int(w * SS))
    a = lay.getchannel("A")
    from PIL import ImageChops
    lay.putalpha(ImageChops.multiply(a, mask))
    im.alpha_composite(lay)


def head_poly(cx, cy, rx, ry, low):
    """上は楕円、下はあごの角ばった形。"""
    top = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in range(180, 361, 10)]
    return top + low


def gekiga_husband(im, d, m):
    hx, hy, ey = 500, 520, 545
    for sx in (-1, 1):   # 耳
        E(d, [hx + sx * 285 - 42, 450, hx + sx * 285 + 42, 610], SKIN_G, 11, INK_G)
        A(d, [hx + sx * 285 - 22, 475, hx + sx * 285 + 22, 585], 90 - sx * 90 - 70, 90 - sx * 90 + 70, 7, INK_G)
    low = [(790, 600), (770, 710), (705, 800), (610, 858), (500, 872), (390, 858), (295, 800), (230, 710), (210, 600)]
    poly = head_poly(hx, hy, 290, 300, low)
    P(d, poly, SKIN_G, 13)
    # 影(右側と、あご)
    hatch(im, [(650, 250), (780, 400), (795, 560), (775, 705), (705, 800), (610, 858), (655, 720), (690, 560), (670, 400)], 15, 4)
    hatch(im, [(690, 700), (775, 705), (705, 800), (610, 858)], 13, 4, ang=-45)
    hatch(im, [(360, 840), (640, 840), (610, 858), (500, 872), (390, 858)], 10, 4, ang=0.0001 + 30)
    # ガーンの縦線(おでこ)
    hatch(im, [(hx + 275 * math.cos(math.radians(t)), hy + 285 * math.sin(math.radians(t))) for t in range(205, 336, 5)], 17, 5, (60, 70, 130), 90)
    # 髪(横と、てっぺん)
    for sx in (-1, 1):
        for k in range(6):
            L(d, [(hx + sx * (240 + k * 9), 400 + k * 18), (hx + sx * (290 + k * 5), 410 + k * 18)], 6, INK_G)
    for k in (-1, 0, 1):
        L(d, [(hx + k * 40, 222), (hx + k * 50 + 20, 160), (hx + k * 30 + 45, 140)], 8, INK_G)
    # おでこのしわ
    for k, y in enumerate((395, 420, 445)):
        A(d, [370 - k * 10, y - 18, 630 + k * 10, y + 30], 205, 335, 6, INK_G)
    # まゆ(驚いて上がった太いまゆ)と眉間のしわ
    brow = [(318, 478), (395, 438), (465, 450), (462, 468), (395, 462), (325, 500)]
    P(d, brow, INK_G, 4)
    P(d, mx(brow), INK_G, 4)
    for x in (488, 512):
        L(d, [(x, 465), (x + (x - 500) * 0.3, 505)], 5, INK_G)
    # 目(白目に小さな黒目)・くま・目じりのしわ
    for sx in (-1, 1):
        ex = hx + sx * 100
        E(d, [ex - 50, ey - 26, ex + 50, ey + 26], (255, 255, 255), 8, INK_G)
        E(d, [ex - 8, ey - 8, ex + 8, ey + 8], INK_G, 0)
        for k in range(3):
            A(d, [ex - 50 + k * 6, ey + 6 + k * 14, ex + 50 - k * 6, ey + 46 + k * 14], 20, 160, 5, INK_G)
        for k in range(3):
            L(d, [(ex + sx * 82, ey - 14 + k * 16), (ex + sx * 112, ey - 24 + k * 22)], 4, INK_G)
    # メガネ(太いふち)と光
    for sx in (-1, 1):
        gx = hx + sx * 100
        E(d, [gx - 74, ey - 66, gx + 74, ey + 66], None, 14, INK_G)
        L(d, [(gx - 40, ey - 30), (gx - 5, ey - 58)], 7, (255, 255, 255))
        L(d, [(gx + 20, ey + 50), (gx + 52, ey + 22)], 5, (255, 255, 255))
        L(d, [(hx + sx * 174, ey - 10), (hx + sx * 270, ey - 32)], 12, INK_G)
    A(d, [hx - 30, ey - 22, hx + 30, ey + 14], 200, 340, 12, INK_G)
    # 鼻(線と小鼻と影)
    L(d, [(505, 600), (520, 660), (535, 690)], 7, INK_G)
    A(d, [445, 668, 495, 708], 120, 300, 7, INK_G)
    A(d, [515, 668, 565, 708], 240, 420, 7, INK_G)
    hatch(im, [(510, 600), (548, 680), (525, 690)], 9, 3)
    # ほうれい線
    A(d, [370, 650, 470, 820], 110, 200, 7, INK_G)
    A(d, [530, 650, 630, 820], 340, 70, 7, INK_G)
    # 口(閉じ=食いしばった歯 / 開き=上下の歯が見える)
    my = 760
    if m == 0:
        d.rounded_rectangle([425 * SS, (my - 22) * SS, 575 * SS, (my + 22) * SS], radius=10 * SS, fill=(255, 255, 255), outline=INK_G, width=7 * SS)
        L(d, [(428, my), (572, my)], 5, INK_G)
        for x in range(447, 575, 22):
            L(d, [(x, my - 20), (x, my + 20)], 4, INK_G)
    else:
        h = 34 if m == 1 else 58
        P(d, [(415, my - 26), (585, my - 26), (565, my - 26 + h), (435, my - 26 + h)], (90, 20, 25), 8)
        d.rectangle([425 * SS, (my - 22) * SS, 575 * SS, (my - 6) * SS], fill=(255, 255, 255))
        d.rectangle([440 * SS, (my - 30 + h) * SS, 560 * SS, (my - 30 + h + 0) * SS + 1], fill=(255, 255, 255))
        for x in range(447, 575, 22):
            L(d, [(x, my - 22), (x, my - 7)], 3, INK_G)
    # ぶしょうひげ(点)
    rng = np.random.default_rng(3)
    for _ in range(140):
        x, y = rng.uniform(330, 670), rng.uniform(790, 860)
        if (x - 500) ** 2 / 170 ** 2 + (y - 760) ** 2 / 105 ** 2 < 1:
            E(d, [x - 2.5, y - 2.5, x + 2.5, y + 2.5], INK_G, 0)
    # 汗
    for (x, y, r) in ((230, 470, 26), (780, 640, 22), (205, 690, 18), (760, 420, 16)):
        P(d, [(x, y - r * 2.4), (x + r, y), (x, y + r), (x - r, y)], (180, 220, 250), 6)
        L(d, [(x - r * 0.3, y - r * 0.6), (x - r * 0.3, y)], 4, (255, 255, 255))


def gekiga_wife(im, d, m):
    hx, hy, ey = 500, 540, 565
    hair, hair_d = (150, 92, 60), (95, 55, 35)
    low = [(755, 570), (735, 690), (675, 780), (585, 838), (500, 858), (415, 838), (325, 780), (265, 690), (245, 570)]
    P(d, head_poly(hx, hy, 255, 260, low), SKIN_G, 13)
    # 怒りの影(前髪の下の目もと)と右のほお
    hatch(im, [(250, 400), (750, 400), (755, 490), (245, 490)], 12, 4, ang=30)
    hatch(im, [(650, 560), (755, 570), (735, 690), (675, 780), (640, 690)], 14, 4)
    # 前髪(毛の流れの線つき)
    for k in range(-3, 4):
        cx = hx + k * 72
        box = [cx - 72, hy - 330, cx + 72, hy - 175 + abs(k) * 12]
        E(d, box, hair, 11, INK_G)
        for j in range(3):
            A(d, [box[0] + 14 + j * 14, box[1] + 14 + j * 12, box[2] - 14 - j * 14, box[3] - 10 - j * 6], 200, 320, 4, hair_d)
    # まゆ(するどく吊り上がる)と眉間のしわ
    brow = [(318, 470), (472, 518), (468, 536), (322, 494)]
    P(d, brow, INK_G, 4)
    P(d, mx(brow), INK_G, 4)
    for x in (484, 500, 516):
        L(d, [(x, 482), (x, 530)], 5, INK_G)
    # 目(切れ長・黒目に光・太いまつげ)
    for flip in (False, True):
        eye = [(335, 572), (380, 545), (448, 552), (475, 572), (420, 590), (365, 588)]
        eye = mx(eye) if flip else eye
        P(d, eye, (255, 255, 255), 6)
        ix = 1000 - 418 if flip else 418
        E(d, [ix - 24, ey - 20, ix + 24, ey + 24], (90, 50, 30), 0)
        E(d, [ix - 11, ey - 7, ix + 11, ey + 13], INK_G, 0)
        E(d, [ix + 4, ey - 12, ix + 14, ey - 2], (255, 255, 255), 0)
        lid = [(330, 575), (380, 543), (450, 550), (480, 575)]
        L(d, mx(lid) if flip else lid, 12, INK_G)
        for k in range(3):
            pts = [(338 - k * 4, 568 - k * 8), (310 - k * 6, 552 - k * 12)]
            L(d, mx(pts) if flip else pts, 6, INK_G)
        low_l = [(370, 600), (430, 602)]
        L(d, mx(low_l) if flip else low_l, 4, INK_G)
    # 青筋
    vx, vy = 650, 400
    for a0 in (0, 90, 180, 270):
        A(d, [vx - 60 + (a0 in (0, 270)) * 60, vy - 60 + (a0 in (0, 90)) * 60,
              vx + (a0 in (0, 270)) * 60, vy + (a0 in (0, 90)) * 60], a0 + 180, a0 + 270, 13, (210, 30, 45))
    # 鼻
    L(d, [(505, 600), (495, 665)], 6, INK_G)
    A(d, [475, 655, 515, 685], 90, 230, 6, INK_G)
    hatch(im, [(508, 605), (530, 670), (505, 672)], 8, 3)
    # 口(閉じ=きゅっと結んだ唇 / 開き=歯を食いしばって叫ぶ)
    my = 745
    lip = (200, 50, 60)
    if m == 0:
        P(d, [(430, my), (470, my - 16), (500, my - 8), (530, my - 16), (570, my), (500, my + 4)], lip, 6)
        P(d, [(435, my + 2), (500, my + 6), (565, my + 2), (530, my + 26), (470, my + 26)], lip, 6)
        L(d, [(480, my + 14), (505, my + 12)], 4, (255, 210, 210))
    else:
        h = 30 if m == 1 else 52
        P(d, [(420, my - 18), (580, my - 18), (556, my - 18 + h), (444, my - 18 + h)], (100, 20, 30), 9)
        d.rectangle([430 * SS, (my - 13) * SS, 570 * SS, (my + 1) * SS], fill=(255, 255, 255))
        for x in range(450, 570, 20):
            L(d, [(x, my - 13), (x, my)], 3, INK_G)
        L(d, [(415, my - 20), (585, my - 20)], 8, lip)
    A(d, [430, 790, 570, 840], 30, 150, 5, INK_G)   # あごの線


def husband(pose, m):
    """旦那:丸い顔・薄い頭・メガネ・ポロシャツ。(1000x1500 の座標で描く)。pose が _g で終わると顔だけ劇画タッチ"""
    g = pose.endswith("_g")
    pose = pose.replace("_g", "")
    im = Image.new("RGBA", (1000 * SS, 1500 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    shirt, pants = (130, 190, 230), (120, 96, 80)
    # 体
    P(d, [(300, 830), (700, 830), (780, 1420), (220, 1420)], shirt)
    P(d, [(240, 1400), (760, 1400), (750, 1500), (250, 1500)], pants)
    P(d, [(430, 830), (570, 830), (500, 905)], (255, 255, 255), 8)   # えり
    # 腕(後ろ側)
    if pose == "pour":
        oline(d, [(320, 900), (230, 1080), (250, 1180)], 70, shirt)
    if pose in ("doubt",):
        oline(d, [(680, 900), (760, 1120), (720, 1220)], 70, shirt)
        hand(d, 720, 1230)
    # 頭
    hx, hy = 500, 520
    E(d, [hx - 320, hy - 40, hx - 240, hy + 80], SKIN)   # 耳
    E(d, [hx + 240, hy - 40, hx + 320, hy + 80], SKIN)
    E(d, [hx - 290, hy - 270, hx + 290, hy + 290], SKIN)
    # 横の髪と、てっぺんの3本
    for sx in (-1, 1):
        for k in range(3):
            L(d, [(hx + sx * (250 + k * 8), hy - 120 + k * 28), (hx + sx * (290 + k * 6), hy - 105 + k * 28)], 9)
    for k in (-1, 0, 1):
        L(d, [(hx + k * 40, hy - 268), (hx + k * 50 + 20, hy - 330), (hx + k * 30 + 45, hy - 350)], 10)
    # ほっぺ
    E(d, [hx - 230, hy + 80, hx - 140, hy + 140], CHEEK, 0)
    E(d, [hx + 140, hy + 80, hx + 230, hy + 140], CHEEK, 0)
    ey = hy + 10
    # 目・まゆ
    if pose == "pour":    # にこにこ(閉じた目)
        for sx in (-1, 1):
            A(d, [hx + sx * 95 - 40, ey - 30, hx + sx * 95 + 40, ey + 30], 200, 340, 12)
        mk = "smile"
    elif pose == "proud":   # 得意げ(目を閉じて鼻高々)
        for sx in (-1, 1):
            A(d, [hx + sx * 95 - 42, ey - 40, hx + sx * 95 + 42, ey + 10], 20, 160, 12)
            L(d, [(hx + sx * 60, ey - 90), (hx + sx * 140, ey - 105)], 11)
        mk = "smile"
    elif pose == "doubt":   # 自信がなくなる(目が泳ぐ・汗)
        for sx in (-1, 1):
            E(d, [hx + sx * 95 - 34, ey - 34, hx + sx * 95 + 34, ey + 34], (255, 255, 255), 9)
            E(d, [hx + sx * 95 + 2, ey - 16, hx + sx * 95 + 26, ey + 8], LINE, 0)
            L(d, [(hx + sx * 55, ey - 70 - (sx < 0) * 20), (hx + sx * 135, ey - 85 + (sx < 0) * 10)], 11)
        for k in range(4):   # 青い縦線
            L(d, [(hx - 150 + k * 50, hy - 220), (hx - 150 + k * 50, hy - 120)], 9, (110, 150, 220))
        P(d, [(hx + 230, hy - 120), (hx + 260, hy - 40), (hx + 240, hy - 20), (hx + 215, hy - 40)], (170, 220, 255), 7)   # 汗
        mk = "wavy"
    else:   # shout:目を三角に
        for sx in (-1, 1):
            L(d, [(hx + sx * 60, ey - 35), (hx + sx * 130, ey), (hx + sx * 60, ey + 30)], 13)
        mk = "open"
    # メガネ(丸ぶち)
    for sx in (-1, 1):
        gx = hx + sx * 98
        E(d, [gx - 68, ey - 62, gx + 68, ey + 62], None, 12)
        A(d, [gx - 48, ey - 44, gx + 10, ey + 10], 200, 250, 7, (255, 255, 255))   # レンズの光
        L(d, [(hx + sx * 166, ey - 10), (hx + sx * 262, ey - 30)], 11)            # つる
    A(d, [hx - 34, ey - 22, hx + 34, ey + 14], 200, 340, 11)                      # ブリッジ
    # 鼻
    A(d, [hx - 22, ey + 40, hx + 22, ey + 85], 300, 60 + 360, 9)
    # 口
    my = hy + 175
    st = m if pose != "shout" else max(1, m) + (1 if m else 0)
    mouth(d, hx, my, 52 if pose != "shout" else 70, min(st, 2), mk)
    if g:
        gekiga_husband(im, d, m)
    # 腕(前)
    if pose == "pour":       # ケトルを持つ
        P(d, [(905, 790), (995, 690), (985, 680), (890, 760)], (190, 196, 210), 8)   # 注ぎ口
        E(d, [770, 720, 935, 880], (205, 210, 222))
        E(d, [830, 700, 875, 735], (150, 156, 170), 8)
        A(d, [735, 690, 845, 850], 120, 300, 16)
        oline(d, [(690, 900), (760, 900), (770, 830)], 70, shirt)
        hand(d, 770, 815)
    if pose == "proud":      # カップを持ち上げ、もう片方は腰
        oline(d, [(680, 900), (790, 870), (830, 760)], 70, shirt)
        hand(d, 830, 745)
        oline(d, [(320, 900), (230, 1060), (330, 1130)], 70, shirt)
    if pose == "doubt":      # ほおをかく
        oline(d, [(320, 900), (250, 860), (240, 700)], 70, shirt)
        hand(d, 245, 690)
    if pose == "shout":      # 両手を上げる
        for sx in (-1, 1):
            oline(d, [(500 + sx * 190, 900), (500 + sx * 330, 760), (500 + sx * 360, 600)], 70, shirt)
            hand(d, 500 + sx * 360, 590)
    if pose == "proud":
        mug(d, 760 * SS, 640 * SS - 60 * SS, 190 * SS, steam=False, w=LW * SS)
    return im


def wife(pose, m):
    """奥さん:もこもこのパーマ・エプロン。pose が _g で終わると顔だけ劇画タッチ"""
    g = pose.endswith("_g")
    pose = pose.replace("_g", "")
    im = Image.new("RGBA", (1000 * SS, 1500 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dress, apron, hair = (236, 130, 150), (255, 248, 236), (150, 92, 60)
    hx, hy = 500, 540
    # 後ろ髪(もこもこ)
    for ang in range(-200, 25, 22):
        a = math.radians(ang)
        cx, cy = hx + 285 * math.cos(a), hy - 30 + 300 * math.sin(a)
        E(d, [cx - 95, cy - 95, cx + 95, cy + 95], hair, 9)
    # 体
    P(d, [(320, 840), (680, 840), (790, 1500), (210, 1500)], dress)
    P(d, [(380, 960), (620, 960), (680, 1500), (320, 1500)], apron)
    L(d, [(380, 960), (330, 850)], 10)
    L(d, [(620, 960), (670, 850)], 10)
    # 腕(後ろ)
    if pose in ("angry",):   # 腰に手
        for sx in (-1, 1):
            oline(d, [(500 + sx * 170, 900), (500 + sx * 300, 1060), (500 + sx * 210, 1150)], 66, dress)
    if pose == "sus":
        oline(d, [(330, 900), (270, 1080), (330, 1170)], 66, dress)
    # 顔
    E(d, [hx - 255, hy - 260, hx + 255, hy + 285], SKIN)
    # 前髪
    for k in range(-3, 4):
        cx = hx + k * 72
        E(d, [cx - 70, hy - 330, cx + 70, hy - 180 + abs(k) * 12], hair, 9)
    E(d, [hx - 215, hy + 90, hx - 130, hy + 145], CHEEK, 0)
    E(d, [hx + 130, hy + 90, hx + 215, hy + 145], CHEEK, 0)
    ey = hy + 20
    if pose == "sus":      # じとっ(半目)
        for sx in (-1, 1):
            E(d, [hx + sx * 90 - 18, ey - 4, hx + sx * 90 + 18, ey + 30], LINE, 0)
            L(d, [(hx + sx * 90 - 46, ey - 6), (hx + sx * 90 + 46, ey - 6)], 12)
        mk = "frown"
    elif pose == "angry":  # 怒り(つり眉・青筋)
        for sx in (-1, 1):
            E(d, [hx + sx * 90 - 22, ey - 22, hx + sx * 90 + 22, ey + 22], LINE, 0)
            L(d, [(hx + sx * 40, ey - 50), (hx + sx * 140, ey - 85)], 13)
        vx, vy = hx + 150, hy - 150   # 怒りマーク
        for a0 in (0, 90, 180, 270):
            A(d, [vx - 50 + (a0 in (0, 270)) * 50, vy - 50 + (a0 in (0, 90)) * 50,
                  vx + (a0 in (0, 270)) * 50, vy + (a0 in (0, 90)) * 50], a0 + 180, a0 + 270, 11, (220, 50, 60))
        mk = "frown"
    else:                  # shout
        for sx in (-1, 1):
            L(d, [(hx + sx * 55, ey - 35), (hx + sx * 125, ey), (hx + sx * 55, ey + 30)], 13)
        mk = "open"
    # まつげ
    for sx in (-1, 1):
        L(d, [(hx + sx * 128, ey - 10), (hx + sx * 150, ey - 25)], 8)
    A(d, [hx - 18, ey + 50, hx + 18, ey + 85], 300, 420, 9)
    my = hy + 175
    st = m if pose != "shout" else min(2, m + 1)
    mouth(d, hx, my, 46 if pose != "shout" else 62, st, mk)
    if g:
        gekiga_wife(im, d, m)
    if pose == "sus":      # 指さし
        oline(d, [(670, 900), (720, 1020), (640, 1040)], 66, dress)
        hand(d, 620, 1040, 32)
        oline(d, [(600, 1040), (520, 1030)], 16, SKIN)
    if pose == "shout":
        for sx in (-1, 1):
            oline(d, [(500 + sx * 170, 900), (500 + sx * 310, 760), (500 + sx * 340, 610)], 66, dress)
            hand(d, 500 + sx * 340, 600, 32)
    return im


_sprites = {}


def sprite(who, pose, m, scale):
    key = (who, pose, m, scale)
    if key not in _sprites:
        im = (husband if who == "夫" else wife)(pose, m)
        im = im.resize((int(1000 * scale), int(1500 * scale)), Image.LANCZOS)
        _sprites[key] = im
    return _sprites[key]


# ---------------- 背景 ----------------
def kitchen():
    im = Image.new("RGB", (W * SS, H * SS), (252, 241, 216))
    d = ImageDraw.Draw(im)
    s = SS
    # 壁の模様(小さな水玉)
    for y in range(0, 1400, 90):
        for x in range((y // 90) % 2 * 45, W, 90):
            d.ellipse([(x - 6) * s, (y - 6) * s, (x + 6) * s, (y + 6) * s], fill=(246, 228, 196))
    # 窓(昼の青空と日ざし)
    d.rounded_rectangle([90 * s, 200 * s, 560 * s, 700 * s], radius=20 * s, fill=(170, 220, 250), outline=LINE, width=LW * s)
    d.ellipse([400 * s, 250 * s, 500 * s, 350 * s], fill=(255, 236, 140))
    for cx, cy in ((180, 420), (330, 560)):
        for dx, r in ((0, 40), (45, 52), (95, 38)):
            d.ellipse([(cx + dx - r) * s, (cy - r) * s, (cx + dx + r) * s, (cy + r) * s], fill=(255, 255, 255))
    d.line([(325 * s, 200 * s), (325 * s, 700 * s)], fill=LINE, width=LW * s)
    d.line([(90 * s, 450 * s), (560 * s, 450 * s)], fill=LINE, width=LW * s)
    # 時計(12時)
    cx, cy, r = 820, 330, 110
    d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=(255, 255, 255), outline=LINE, width=LW * s)
    d.line([(cx * s, cy * s), (cx * s, (cy - 80) * s)], fill=LINE, width=12 * s)
    d.line([(cx * s, cy * s), ((cx + 6) * s, (cy - 55) * s)], fill=LINE, width=16 * s)
    for k in range(12):
        a = k * math.pi / 6
        d.ellipse([(cx + 88 * math.sin(a) - 6) * s, (cy - 88 * math.cos(a) - 6) * s,
                   (cx + 88 * math.sin(a) + 6) * s, (cy - 88 * math.cos(a) + 6) * s], fill=LINE)
    # カレンダー(日曜=赤)
    d.rectangle([700 * s, 520 * s, 940 * s, 760 * s], fill=(255, 255, 255), outline=LINE, width=LW * s)
    d.rectangle([700 * s, 520 * s, 940 * s, 590 * s], fill=(230, 80, 80), outline=LINE, width=LW * s)
    d.text((820 * s, 680 * s), "日", font=font(120 * s), fill=(230, 80, 80), anchor="mm")
    # 床
    d.rectangle([0, 1400 * s, W * s, H * s], fill=(222, 182, 132))
    for x in range(-200, W + 200, 160):
        d.line([(x * s, 1400 * s), ((x - 120) * s, H * s)], fill=(200, 160, 112), width=6 * s)
    # 調理台(左)
    d.rectangle([0, 1080 * s, 980 * s, 1420 * s], fill=(244, 238, 228), outline=LINE, width=LW * s)
    d.rectangle([0, 1040 * s, 1010 * s, 1095 * s], fill=(205, 170, 135), outline=LINE, width=LW * s)
    for x0 in (40, 340, 640):
        d.rounded_rectangle([x0 * s, 1140 * s, (x0 + 260) * s, 1380 * s], radius=14 * s, outline=LINE, width=8 * s)
        d.line([((x0 + 110) * s, 1170 * s), ((x0 + 150) * s, 1170 * s)], fill=LINE, width=10 * s)
    # ドリッパーとサーバー
    x, y = 800, 880
    d.rounded_rectangle([x * s, (y + 60) * s, (x + 130) * s, (y + 165) * s], radius=30 * s, fill=(210, 235, 245), outline=LINE, width=9 * s)
    d.rectangle([(x + 10) * s, (y + 110) * s, (x + 120) * s, (y + 158) * s], fill=(120, 60, 30))
    d.polygon([((x - 10) * s, y * s), ((x + 140) * s, y * s), ((x + 95) * s, (y + 62) * s), ((x + 35) * s, (y + 62) * s)],
              fill=(240, 120, 80), outline=LINE, width=9 * s)
    return im.resize((W, H), Image.LANCZOS)


def flat(color, dots, lines=False):
    im = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(im)
    if lines:   # 集中線
        cx, cy = W / 2, H * 0.42
        for k in range(72):
            a = k * 2 * math.pi / 72
            w = 0.02 if k % 2 else 0.035
            d.polygon([(cx + 300 * math.cos(a), cy + 300 * math.sin(a)),
                       (cx + 2400 * math.cos(a - w), cy + 2400 * math.sin(a - w)),
                       (cx + 2400 * math.cos(a + w), cy + 2400 * math.sin(a + w))], fill=dots)
    else:
        for y in range(0, H, 70):
            for x in range((y // 70) % 2 * 35, W, 70):
                d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=dots)
    return im


def end_card():
    im = Image.new("RGB", (W, H), (27, 36, 58))
    d = ImageDraw.Draw(im)
    light = Image.new("L", (W, H), 0)
    ImageDraw.Draw(light).ellipse([-100, 300, W + 100, 1700], fill=255)
    im = Image.composite(Image.new("RGB", (W, H), (58, 72, 108)), im, light.filter(ImageFilter.GaussianBlur(150)))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 46], fill=(176, 38, 48))
    for x in range(0, W + 80, 80):
        d.pieslice([x - 40, 6, x + 40, 86], 0, 180, fill=(176, 38, 48))
        d.arc([x - 40, 6, x + 40, 86], 0, 180, fill=(232, 190, 92), width=4)
    return im


BGS = {}


def background(name):
    if name not in BGS:
        BGS[name] = {"kitchen": kitchen, "blue": lambda: flat((200, 230, 250), (180, 214, 242)),
                     "pink": lambda: flat((255, 214, 220), (250, 190, 200), True),
                     "gray": lambda: flat((205, 210, 225), (185, 190, 210)),
                     "burst": lambda: flat((255, 236, 150), (255, 210, 90), True), "end": end_card}[name]()
    return BGS[name]


# ---------------- 文字 ----------------
def outlined(d, xy, s, size, fill, stroke=(74, 48, 38), sw=None, anchor="mm", rot=0, base=None):
    if rot and base is not None:
        f = font(size)
        bb = d.textbbox((0, 0), s, font=f, stroke_width=sw or size // 9)
        lay = Image.new("RGBA", (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((20 - bb[0], 20 - bb[1]), s, font=f, fill=fill, stroke_width=sw or size // 9, stroke_fill=stroke)
        lay = lay.rotate(rot, expand=True, resample=Image.BICUBIC)
        base.alpha_composite(lay, (int(xy[0] - lay.width / 2), int(xy[1] - lay.height / 2)))
        return
    d.text(xy, s, font=font(size), fill=fill, stroke_width=sw or size // 9, stroke_fill=stroke, anchor=anchor)


SFX_COLOR = {"pour": ((140, 80, 40), (255, 255, 255)), "slide": ((120, 70, 160), (255, 255, 255)),
             "kira": ((255, 210, 60), (74, 48, 38)), "don": ((230, 60, 70), (255, 255, 255)),
             "gaan": ((60, 70, 120), (255, 255, 255))}
SPEAKER = {"夫": (60, 130, 210), "妻": (220, 80, 120)}


def wrap(d, s, size, width):
    lines, cur = [], ""
    for ch in s:
        if d.textlength(cur + ch, font=font(size)) > width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    return lines + ([cur] if cur else [])


def out_back(x, s=1.9):
    x = max(0.0, min(1.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


# ================= 組み立て =================
def plan():
    """カットごとに音を並べ、長さと「音が鳴っている区間」を決める。"""
    cuts = []
    for cut in CUTS:
        items, end, last = [], 0.0, 0.0
        for t, kind, val in cut["events"]:
            if isinstance(t, str):   # "+秒" = ひとつ前の声の終わり(効果音なら、ひとつ前の効果音の始まり)からの秒数
                t = last + float(t)
            if kind == "voice":
                a = voice(val[0], val[2])
                items.append(dict(t=t, kind="voice", who=val[0], cap=val[1], audio=a))
                last = t + len(a) / SR
                end = max(end, t + len(a) / SR)
            elif kind == "sfx":
                a = sfx(val[0])
                items.append(dict(t=t, kind="sfx", name=val[0], word=val[1], x=val[2], y=val[3], audio=a))
                last = t
                end = max(end, t + min(len(a) / SR, 0.9))
            else:
                items.append(dict(t=t, kind="title", text=val))
        cuts.append(dict(cut, items=items, dur=end + cut["tail"]))
    return cuts


def level(a, t, win=0.045):
    i = int(t * SR)
    w = int(win * SR)
    if i < 0 or i >= len(a):
        return 0.0
    x = a[max(0, i - w // 2): i + w // 2]
    return float(np.sqrt((x ** 2).mean())) if len(x) else 0.0


def draw(cut, t):
    im = background(cut["bg"]).copy().convert("RGBA")
    d = ImageDraw.Draw(im)
    # 話している人の声の大きさ
    talk = {}
    for it in cut["items"]:
        if it["kind"] == "voice":
            lv = level(it["audio"], t - it["t"])
            talk[it["who"]] = max(talk.get(it["who"], 0), lv)
    shake = 0
    for it in cut["items"]:
        if it["kind"] == "sfx" and it["name"] in ("don", "gaan", "crash"):
            k = t - it["t"]
            if 0 <= k < 0.35:
                shake = int(18 * (1 - k / 0.35) * math.sin(k * 70))
    for who, pose, x, y, sc in cut["cast"]:
        lv = talk.get(who, 0)
        m = 0 if lv < 0.02 else (1 if lv < 0.07 else 2)
        bob = -int(min(1, lv * 8) * 14)
        dx = shake
        if cut.get("enter") == who:   # 「ヌッ」の音に合わせて横からすべり込む
            k = out_back((t - 0.05) / 0.4)
            dx += int((1 - k) * 700)
        sp = sprite(who, pose, m, sc)
        im.alpha_composite(sp, (int(x - sp.width / 2 + dx), int(y - sp.height + bob)))
        # 「キラーン」のときの光
    for it in cut["items"]:
        k = t - it["t"]
        if k < 0:
            continue
        if it["kind"] == "title":
            s = out_back(k / 0.35)
            if s > 0:
                bx, by = W / 2, 250
                d.rounded_rectangle([bx - 300 * s, by - 95 * s, bx + 300 * s, by + 95 * s], radius=int(40 * s) + 1,
                                    fill=(255, 255, 255), outline=LINE, width=max(1, int(10 * s)))
                outlined(d, (bx, by), it["text"], max(10, int(110 * s)), (230, 80, 80), (255, 255, 255), 2)
        elif it["kind"] == "sfx" and it["word"]:
            fg, st = SFX_COLOR[it["name"]]
            s = out_back(k / 0.3)
            wob = math.sin(k * 30) * 6 * max(0, 1 - k / 0.6)
            outlined(d, (it["x"], it["y"]), it["word"], max(10, int(130 * s)), fg, st, 12, rot=-8 + wob, base=im)
            if it["name"] == "kira":   # 光の十字
                for (sx, sy, r) in ((it["x"] - 230, it["y"] + 120, 50), (it["x"] + 90, it["y"] + 170, 34)):
                    r *= s
                    d.polygon([(sx, sy - r), (sx + r * 0.2, sy - r * 0.2), (sx + r, sy), (sx + r * 0.2, sy + r * 0.2),
                               (sx, sy + r), (sx - r * 0.2, sy + r * 0.2), (sx - r, sy), (sx - r * 0.2, sy - r * 0.2)],
                              fill=(255, 230, 90), outline=LINE)
    if cut["bg"] == "burst":   # 「どっちなんだよ！」の大きな文字
        k = out_back((t - 0.15) / 0.3)
        if k > 0:
            outlined(d, (W / 2 + shake, 330), "どっちなんだよ！", max(10, int(128 * k)), (230, 60, 70), (255, 255, 255), 14, rot=4, base=im)
    if cut["bg"] == "end":
        end_text(im, d, t, cut)
    # 字幕(話している間だけ)
    for it in cut["items"]:
        if it["kind"] == "voice" and it["cap"] and cut["bg"] not in ("burst", "end"):
            if it["t"] - 0.05 <= t <= it["t"] + len(it["audio"]) / SR + 0.25:
                col = SPEAKER[it["who"]]
                lines = [x for part in it["cap"].split("\n") for x in wrap(d, part, 62, 980)]
                y0 = 1560 - (len(lines) - 1) * 44
                for i, ln in enumerate(lines):
                    d.text((W / 2, y0 + i * 88), ln, font=font(62), fill=(255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=col)
    return im.convert("RGB")


def end_text(im, d, t, cut):
    """しめ:題名 → 二人 →「下のリンクから本編へ」と、画面下の関連動画のリンクを矢印で指す。
    矢印は「ピコン」の音に合わせて弾む。ショートの画面下(1500より下)はタイトルなどが重なるので、文字は上に置く。"""
    gold, white = (232, 190, 92), (255, 255, 255)
    k1 = out_back((t - 0.1) / 0.35)
    if k1 > 0:
        d.text((W / 2, 200), "新常識クロニクル", font=font(max(10, int(60 * k1))), fill=gold, anchor="mm")
        d.text((W / 2, 370), "コーヒーは結局", font=font(max(10, int(128 * k1))), fill=white, anchor="mm")
        d.text((W / 2, 545), "体にいい？悪い？", font=font(max(10, int(118 * k1))), fill=(240, 128, 40), anchor="mm")
    for who, pose, x in (("夫", "doubt", 300), ("妻", "angry", 780)):
        sp = sprite(who, pose, 0, 0.4)
        im.alpha_composite(sp, (int(x - sp.width / 2), int(1185 - sp.height)))
    d.rectangle([0, 1160, W, 1195], fill=(27, 36, 58))
    voices = [it for it in cut["items"] if it["kind"] == "voice"]
    pikons = [it["t"] for it in cut["items"] if it["kind"] == "sfx" and it["name"] == "pikon"]
    k2 = out_back((t - voices[0]["t"]) / 0.3)
    if k2 > 0:
        d.text((W / 2, 1270), "答えは本編で！", font=font(max(10, int(96 * k2))), fill=white, anchor="mm")
    k3 = out_back((t - voices[1]["t"]) / 0.3)
    if k3 > 0:
        s = 0.6 + 0.4 * k3
        d.rounded_rectangle([W / 2 - 400 * s, 1395 - 70 * s, W / 2 + 400 * s, 1395 + 70 * s], radius=int(70 * s), fill=(220, 40, 40),
                            outline=white, width=8)
        d.text((W / 2, 1395), "下のリンクから本編へ", font=font(int(70 * s)), fill=white, anchor="mm")
    if pikons and t >= pikons[0]:
        last = max(p for p in pikons if p <= t)
        k = t - last
        bounce = 34 * math.exp(-k * 7) * abs(math.sin(k * 16)) if k < 0.6 else 0
        ax, ay = 250, 1490 + bounce   # 矢印(左下の関連動画のリンクの方へ)
        pts = [(ax - 28, ay), (ax + 28, ay), (ax + 28, ay + 40), (ax + 62, ay + 40), (ax, ay + 100), (ax - 62, ay + 40), (ax - 28, ay + 40)]
        d.polygon(pts, fill=(255, 220, 70), outline=white)
        d.line(pts + [pts[0]], fill=white, width=6)


def bubble(im, d, box, tail, txt, size, col):
    """吹き出し(しっぽつき)。"""
    x0, y0, x1, y1 = box
    d.polygon(tail, fill=(255, 255, 255), outline=LINE)
    d.rounded_rectangle(box, radius=50, fill=(255, 255, 255), outline=LINE, width=8)
    d.polygon([(tail[0][0] + 6, tail[0][1] - 6), (tail[1][0] - 6, tail[1][1] - 6), tail[2]], fill=(255, 255, 255))
    lines = txt.split("\n")
    for i, ln in enumerate(lines):
        d.text(((x0 + x1) / 2, (y0 + y1) / 2 + (i - (len(lines) - 1) / 2) * size * 1.2), ln, font=font(size), fill=col, anchor="mm")


def thumbnail():
    """ショート用の縦長サムネイル。題名+言い合う夫婦。"""
    im = flat((255, 236, 150), (255, 210, 90), True).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.text((W / 2, 120), "新常識クロニクル", font=font(56), fill=(176, 38, 48), anchor="mm", stroke_width=8, stroke_fill=(255, 255, 255))
    d.text((W / 2, 290), "コーヒーは結局", font=font(140), fill=(255, 255, 255), anchor="mm", stroke_width=16, stroke_fill=LINE)
    d.text((W / 2, 480), "体にいい？悪い？", font=font(126), fill=(240, 110, 30), anchor="mm", stroke_width=16, stroke_fill=(255, 255, 255))
    for who, pose, x, y, sc in (("夫", "proud", 290, 1990, 0.82), ("妻", "angry_g", 800, 2000, 0.82)):
        sp = sprite(who, pose, 0, sc)
        im.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height)))
    d = ImageDraw.Draw(im)
    bubble(im, d, [40, 600, 560, 800], [(250, 790), (330, 790), (300, 930)], "1日4、5杯なら\n良いらしいぞ", 58, (40, 100, 190))
    bubble(im, d, [540, 650, 1050, 850], [(780, 840), (860, 840), (800, 960)], "最近の研究\n知らないの？", 58, (210, 50, 90))
    outlined(d, (W / 2, 1120), "VS", 150, (230, 40, 50), (255, 255, 255), 14, rot=-8, base=im)
    path = os.path.join(OUT, "coffee_skit_thumbnail.png")
    im.convert("RGB").save(path)
    return path


def main():
    os.makedirs(OUT, exist_ok=True)
    if "--thumb" in sys.argv:
        print(thumbnail())
        return
    cuts = plan()
    if "--stills" in sys.argv:
        for i, c in enumerate(cuts):
            draw(c, c["dur"] - 0.2).save(os.path.join(OUT, f"still_{i + 1}.png"))
        print("stills ->", OUT)
        return
    total = sum(c["dur"] for c in cuts)
    voice_buf = np.zeros(int((total + 1) * SR), "float32")
    sfx_buf = np.zeros_like(voice_buf)
    music = bgm(total + 1)[: len(voice_buf)]
    gain = np.full(len(voice_buf), 1.0, "float32")
    tmp = os.path.join(OUT, "_frames")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    t0, n = 0.0, 0
    for i, c in enumerate(cuts):
        for it in c["items"]:
            if it["kind"] == "voice":
                mix_at(voice_buf, it["audio"], t0 + it["t"])
            elif it["kind"] == "sfx":
                mix_at(sfx_buf, it["audio"], t0 + it["t"], 0.8)
        if c.get("bgm_off"):   # 「ガーン」のあとは BGM を止めて間を作る
            gain[int(t0 * SR): int((t0 + c["dur"]) * SR)] = 0
        if c["bg"] == "end":
            gain[int(t0 * SR):] = 0
        frames = int(round(c["dur"] * FPS))
        for f in range(frames):
            draw(c, f / FPS).save(os.path.join(tmp, f"{n:05d}.png"))
            n += 1
        print(f"カット{i + 1}: {c['dur']:.1f}秒", flush=True)
        t0 += frames / FPS
    # BGM の音量を声の間だけ下げる(ダッキング)
    g = np.convolve(np.abs(voice_buf) > 0.02, np.ones(SR // 5) / (SR // 5), "same")
    gain = np.convolve(gain, np.ones(SR // 20) / (SR // 20), "same")
    mixed = voice_buf + sfx_buf + music * gain * (1 - 0.5 * np.minimum(1, g * 3))
    mixed = mixed[: int(t0 * SR)]
    wav = os.path.join(OUT, "mix.wav")
    sf.write(wav, mixed / max(1.0, np.abs(mixed).max()), SR)
    out = os.path.join(OUT, "coffee_skit.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%05d.png"), "-i", wav,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(tmp)
    print("done:", out, f"{t0:.1f}秒")


if __name__ == "__main__":
    main()
