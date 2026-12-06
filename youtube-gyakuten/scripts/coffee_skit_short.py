"""コーヒーの回へ誘導するショート(縦 1080x1920・アニメのコント仕立て)。

日曜の昼、コーヒーを入れる旦那に奥さんが「飲み過ぎじゃない？」。どっちの研究が正しいの？→ 答えは本編で。
絵は静止画で、動くのは「声」と「効果音」が鳴っているときだけ(口パク・体の弾み・擬音のポップ・揺れ)。
声は MiniMax(旦那=男声・奥さん=女声。どちらもコミカル寄りの声)。効果音と BGM はこのスクリプトで合成する。

  .venv/bin/python scripts/coffee_skit_short.py            -> output/coffee_skit/coffee_skit.mp4
  .venv/bin/python scripts/coffee_skit_short.py --stills   -> 各カットの静止画だけ(確認用)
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
        (1.25, "voice", ("夫", "さ〜て、コーヒーでも入れるか", "さぁーて、コーヒーでも、いれるかぁ")),
        (1.3, "sfx", ("pour", "コポコポ…", 780, 780)),
    ], tail=0.3),
    dict(bg="kitchen", cast=[("夫", "pour", 250, 1700, 0.95), ("妻", "sus", 840, 1720, 0.98)], enter="妻", events=[
        (0.05, "sfx", ("slide", "ヌッ", 830, 560)),
        (0.55, "voice", ("妻", "あんた、飲み過ぎじゃない？", "あんた、のみすぎじゃない？")),
    ], tail=0.35),
    dict(bg="blue", cast=[("夫", "proud", 540, 1950, 1.45)], events=[
        (0.2, "voice", ("夫", "え？ 1日4、5杯なら良いらしいぞ", "え？ いちにち、よん、ごはいなら、いいらしいぞ")),
        (0.25, "sfx", ("kira", "キラーン", 790, 170)),
    ], tail=0.3),
    dict(bg="pink", cast=[("妻", "angry", 540, 1960, 1.45)], events=[
        (0.05, "sfx", ("don", "ドーン", 250, 190)),
        (0.3, "voice", ("妻", "は？ 最近の研究知らないの？", "は？ 最近の研究、知らないの？")),
    ], tail=0.3),
    dict(bg="gray", cast=[("夫", "doubt", 540, 1950, 1.45)], events=[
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
    ], tail=1.6),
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


def husband(pose, m):
    """旦那:丸い顔・薄い頭・ポロシャツ。(1000x1500 の座標で描く)"""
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
    # 鼻
    A(d, [hx - 22, ey + 40, hx + 22, ey + 85], 300, 60 + 360, 9)
    # 口
    my = hy + 175
    st = m if pose != "shout" else max(1, m) + (1 if m else 0)
    mouth(d, hx, my, 52 if pose != "shout" else 70, min(st, 2), mk)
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
    """奥さん:もこもこのパーマ・エプロン。"""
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
        items, end = [], 0.0
        for t, kind, val in cut["events"]:
            if kind == "voice":
                a = voice(val[0], val[2])
                items.append(dict(t=t, kind="voice", who=val[0], cap=val[1], audio=a))
                end = max(end, t + len(a) / SR)
            elif kind == "sfx":
                a = sfx(val[0])
                items.append(dict(t=t, kind="sfx", name=val[0], word=val[1], x=val[2], y=val[3], audio=a))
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
        end_text(im, d, t)
    # 字幕(話している間だけ)
    for it in cut["items"]:
        if it["kind"] == "voice" and it["cap"] and cut["bg"] not in ("burst", "end"):
            if it["t"] - 0.05 <= t <= it["t"] + len(it["audio"]) / SR + 0.25:
                col = SPEAKER[it["who"]]
                name = "旦那" if it["who"] == "夫" else "奥さん"
                lines = [x for part in it["cap"].split("\n") for x in wrap(d, part, 62, 980)]
                y0 = 1560 - (len(lines) - 1) * 44
                d.rounded_rectangle([60, y0 - 130, 280, y0 - 60], radius=35, fill=col, outline=(255, 255, 255), width=6)
                d.text((170, y0 - 95), name, font=font(44), fill=(255, 255, 255), anchor="mm")
                for i, ln in enumerate(lines):
                    d.text((W / 2, y0 + i * 88), ln, font=font(62), fill=(255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=col)
    return im.convert("RGB")


def end_text(im, d, t):
    gold, white = (232, 190, 92), (255, 255, 255)
    k1 = out_back((t - 0.1) / 0.35)
    if k1 > 0:
        d.text((W / 2, 230), "新常識クロニクル", font=font(max(10, int(64 * k1))), fill=gold, anchor="mm")
        d.text((W / 2, 420), "コーヒーは", font=font(max(10, int(150 * k1))), fill=white, anchor="mm")
        d.text((W / 2, 600), "体にいい？悪い？", font=font(max(10, int(118 * k1))), fill=(240, 128, 40), anchor="mm")
    # 二人のミニキャラ(声に合わせて弾む)
    for who, pose, x in (("夫", "doubt", 300), ("妻", "angry", 780)):
        sp = sprite(who, pose, 0, 0.5)
        im.alpha_composite(sp, (int(x - sp.width / 2), int(1450 - sp.height)))
    d.rectangle([0, 1420, W, 1460], fill=(27, 36, 58))
    k2 = out_back((t - 0.45) / 0.35)
    if k2 > 0:
        s = 0.6 + 0.4 * k2
        d.rounded_rectangle([W / 2 - 380 * s, 1600 - 75 * s, W / 2 + 380 * s, 1600 + 75 * s], radius=int(75 * s), fill=(220, 40, 40),
                            outline=white, width=8)
        d.text((W / 2, 1600), "答えは本編で ▶", font=font(int(80 * s)), fill=white, anchor="mm")
        d.text((W / 2, 1760), "研究の歴史30年を、データでたどります", font=font(40, False), fill=(210, 215, 230), anchor="mm")


def main():
    os.makedirs(OUT, exist_ok=True)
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
