"""ホットハンド編:コインの説明のモーション(2026-12-08「分かりにくいのでモーションをつけて」)。

動きはナレーションに合わせる。合図の時刻は、その場面の声を Whisper で聞き取った単語の時刻から取る(cues())。
  第3話「スペイン」:コインが1枚ずつ出る →「表の次」に矢印が伸びて ○/× → この並びは50% → 14通りの表が1行ずつ出る → 平均約40%
  第3話「なぜ？」 :左の箱(まとめて数えると50%)→ 右の箱(並びごとに平均すると約40%)→ 理由が1行ずつ
"""
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hothand_war as hw  # noqa: E402
from frames import BAD, GOOD, INK, SUB, W, H, panel, stage, text  # noqa: E402
from motion import out_back, out_cubic, seg  # noqa: E402

WHITE = (255, 255, 255)


def cues(wav, keys, lead):
    """keys の各語を、声の中で言い始めた時刻(場面の頭からの秒)にする。見つからなければ None。"""
    import soundfile as sf
    import scipy.signal as ss
    import voice_check
    m = voice_check._load()
    a, r = sf.read(wav, dtype="float32")
    if not m:
        return {k: None for k in keys}
    segs, _ = m.transcribe(ss.resample_poly(a, 16000, r), language="ja", beam_size=5, word_timestamps=True)
    words = [w for s in segs for w in s.words]
    out = {}
    for k in keys:
        acc, found = "", None
        for i, w in enumerate(words):
            acc += w.word.strip()
            if k in acc:
                # k の最初の文字を含む単語までさかのぼる
                j, tail = i, ""
                while j >= 0:
                    tail = words[j].word.strip() + tail
                    if k in tail:
                        found = words[j].start
                        break
                    j -= 1
                break
        out[k] = None if found is None else lead + found
    return out


def layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def fade_in(im, lay, a, dy=0):
    if a <= 0:
        return
    if a < 1:
        lay = lay.copy()
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    im.alpha_composite(lay, (0, int((1 - a) * dy)))


def base_panel(title, sub=None, y=210):
    im, d = stage()
    panel(d, (140, 130, W - 140, 990))
    text(d, (W / 2, y), title, 58 if y == 210 else 54, INK, anchor="mm")
    if sub:
        text(d, (W / 2, 290), sub, 40, SUB, heavy=False, anchor="mm")
    return im.convert("RGBA")


# ---------- 第3話「スペイン」 ----------
SEQ = "表表裏表"
XS = [560 + i * 270 for i in range(4)]


def rule_frame(t, c):
    """c: {'coin': [4つの出る時刻], 'arc': [2つ], 'bar': 時刻}。"""
    im = base_panel("問題:表が出たら、その次も表が出る割合は？", "コインを4回投げて、並びごとに数えてみる")
    d = ImageDraw.Draw(im)
    for i, f in enumerate(SEQ):
        k = seg(t, c["coin"][i], c["coin"][i] + 0.35)
        if k <= 0:
            continue
        text(d, (XS[i], 380), f"{i + 1}回目", 34, SUB, heavy=False, anchor="mm")
        r = 70 * out_back(k)
        lit = t >= c["arc"][0] and i > 0 and SEQ[i - 1] == "表"   # 矢印が来たら「表の次」を光らせる
        dim = t >= c["arc"][0] and not lit
        hw.coin(d, XS[i], 480, max(2, r), f, counted=(True if lit else (False if dim else None)))
    # 表 → 次 の矢印(弧が伸びる)と ○/×
    arcs = [(0, True), (1, False)]
    for n, (i, ok) in enumerate(arcs):
        k = seg(t, c["arc"][n], c["arc"][n] + 0.6)
        if k <= 0:
            continue
        x0, x1 = XS[i] + 30, XS[i + 1] - 30
        d.arc([x0, 560, x1, 680], 180 - 180 * out_cubic(k), 180, fill=GOOD, width=7)
        if k >= 1:
            lay = layer()
            text(ImageDraw.Draw(lay), ((x0 + x1) / 2, 720), "表 → 表 ○" if ok else "表 → 裏 ×", 44,
                 GOOD if ok else BAD, anchor="mm")
            fade_in(im, lay, seg(t, c["arc"][n] + 0.6, c["arc"][n] + 0.9), 20)
    if t >= c["arc"][1] + 0.6:
        lay = layer()
        text(ImageDraw.Draw(lay), (XS[3], 720), "(最後は次がない)", 30, SUB, heavy=False, anchor="mm")
        fade_in(im, lay, seg(t, c["arc"][1] + 0.6, c["arc"][1] + 1.0))
    k = seg(t, c["bar"], c["bar"] + 0.4)
    if k > 0:
        lay = layer()
        dd = ImageDraw.Draw(lay)
        s = out_back(k)
        dd.rounded_rectangle([W / 2 - 560 * s, 850 - 50 * s, W / 2 + 560 * s, 850 + 50 * s], radius=50 * s, fill=GOOD)
        if k >= 1:
            text(dd, (W / 2, 850), "この並びは  表の次が2回、そのうち表が1回 → 50%", 46, WHITE, anchor="mm")
        fade_in(im, lay, min(1, k * 2))
    return im


def table_rows():
    rows = []
    for k in range(16):
        q = "".join("表" if (k >> (3 - i)) & 1 else "裏" for i in range(4))
        after = [q[i + 1] for i in range(3) if q[i] == "表"]
        if after:
            rows.append((q, sum(a == "表" for a in after), len(after)))
    rows.sort(key=lambda x: x[1] / x[2])
    return rows


def table_frame(t, c):
    """c: {'start': 1行目が出る時刻, 'step': 行の間隔, 'avg': 平均の帯が出る時刻}。"""
    im = base_panel("全16通りのうち、表の次がある14通りで割合を出すと…", y=190)
    d = ImageDraw.Draw(im)
    hw.coin(d, 520, 262, 22, "表")
    text(d, (556, 262), "表", 34, INK, anchor="lm")
    hw.coin(d, 680, 262, 22, "裏")
    text(d, (716, 262), "裏", 34, INK, anchor="lm")
    hw.coin(d, 860, 262, 22, "表", counted=True)
    text(d, (900, 262), "＝表の次の回(ここが表なら成功)", 34, GOOD, anchor="lm")
    d.line([(W / 2, 315), (W / 2, 860)], fill=(222, 218, 210), width=3)
    rows = table_rows()
    for j, (q, hit, n) in enumerate(rows):
        t0 = c["start"] + j * c["step"]
        k = seg(t, t0, t0 + 0.3)
        if k <= 0:
            continue
        lay = layer()
        dd = ImageDraw.Draw(lay)
        col, row = j // 7, j % 7
        x, y = 250 + col * 800, 345 + row * 78
        for i, f in enumerate(q):
            hw.coin(dd, x + i * 70, y, 26, f, counted=(i > 0 and q[i - 1] == "表"))
        pct = hit / n
        cc = GOOD if pct > 0.5 else (BAD if pct < 0.5 else SUB)
        text(dd, (x + 300, y), f"{hit}/{n}", 34, SUB, heavy=False, anchor="lm")
        text(dd, (x + 560, y), f"{round(pct * 100)}%", 44, cc, anchor="rm")
        fade_in(im, lay, k, 24)
    k = seg(t, c["avg"], c["avg"] + 0.45)
    if k > 0:
        lay = layer()
        dd = ImageDraw.Draw(lay)
        s = out_back(k)
        dd.rounded_rectangle([W / 2 - 600 * s, 938 - 38 * s, W / 2 + 600 * s, 938 + 38 * s], radius=38 * s, fill=GOOD)
        if k >= 1:
            avg = sum(h / n for _, h, n in rows) / len(rows)
            text(dd, (W / 2, 938), f"14通りの割合を平均すると 約{round(avg * 100)}%(50%にならない)", 46, WHITE, anchor="mm")
        fade_in(im, lay, min(1, k * 2))
    return im


def spain_frame_fn(c):
    """第3話「スペイン」の場面全体。c['switch'] で数え方の例 → 14通りの表 に切りかえる。"""
    def f(t):
        if t < c["switch"]:
            im = rule_frame(t, c)
        else:
            a = seg(t, c["switch"], c["switch"] + 0.35)
            im = table_frame(t, c)
            if a < 1:
                im = Image.blend(rule_frame(t, c), im, a)
        if t < 0.3:
            im = Image.blend(stage()[0].convert("RGBA"), im, t / 0.3)
        return im.convert("RGB")
    return f


# ---------- 第3話「なぜ？」 ----------
def why_frame_fn(c):
    """c: {'left': 時刻, 'right': 時刻, 'lines': [3つの時刻]}。"""
    boxes = [("全部まとめて数えると", "表の次は 全部で24回", "そのうち表は12回", "50%", GOOD, SUB),
             ("並びごとに割合を出して平均すると", "表表表表 → 3回とも○", "でも「100%」1つ分", "約40%", BAD, BAD)]
    lines = ["表が続いた並びは、何回成功しても「100%」1つにまとめられる。",
             "表のすぐ後に裏が来る並びは「0%」として、たくさん数えられる。",
             "→ 平均すると、表の次の成功率が低く見えてしまう"]

    def f(t):
        im = base_panel("なぜ50%にならないの？")
        for i, (head, a, b, big, edge, col) in enumerate(boxes):
            t0 = c["left"] if i == 0 else c["right"]
            k = seg(t, t0, t0 + 0.4)
            if k <= 0:
                continue
            lay = layer()
            d = ImageDraw.Draw(lay)
            x0 = 210 + i * 760
            d.rounded_rectangle([x0, 290, x0 + 740, 720], radius=30, outline=edge, width=6, fill=(255, 255, 255))
            text(d, (x0 + 370, 350), head, 40, INK, anchor="mm")
            text(d, (x0 + 370, 450), a, 40, INK, heavy=False, anchor="mm")
            text(d, (x0 + 370, 520), b, 40, INK, heavy=False, anchor="mm")
            kb = seg(t, t0 + 0.6, t0 + 1.0)
            if kb > 0:
                text(d, (x0 + 370, 640), big, int(100 * (0.6 + 0.4 * out_back(kb))), col, anchor="mm")
            fade_in(im, lay, k, 30)
        for n, s in enumerate(lines):
            k = seg(t, c["lines"][n], c["lines"][n] + 0.4)
            if k <= 0:
                continue
            lay = layer()
            text(ImageDraw.Draw(lay), (W / 2, 790 + n * 62), s, 38, GOOD if n == 2 else INK, anchor="mm")
            fade_in(im, lay, k, 16)
        if t < 0.3:
            im = Image.blend(stage()[0].convert("RGBA"), im, t / 0.3)
        return im.convert("RGB")
    return f


def plan_cues(spain_wav, why_wav, lead, spain_len, why_len):
    """声から合図の時刻を決める(聞き取れない語は、文字の位置から見積もった時刻を使う)。"""
    s = cues(spain_wav, ["コイン", "出たら", "次もまた", "並びごと", "全部の並び", "答え"], lead)
    est = lambda frac, total: lead + frac * total  # noqa: E731
    coin0 = s["コイン"] or est(0.33, spain_len)
    arc0 = s["出たら"] or est(0.45, spain_len)
    arc1 = s["次もまた"] or est(0.52, spain_len)
    bar = s["並びごと"] or est(0.62, spain_len)
    switch = s["全部の並び"] or est(0.74, spain_len)
    avg = s["答え"] or est(0.9, spain_len)
    spain = {"coin": [coin0 + i * 0.3 for i in range(4)], "arc": [arc0, arc1 + 0.4], "bar": bar,
             "switch": switch, "start": switch + 0.3, "step": max(0.12, (avg - switch - 0.6) / 14), "avg": avg}
    w = cues(why_wav, ["並びごと", "3回続", "逆に", "年の研究"], lead)
    why = {"left": lead, "right": w["並びごと"] or est(0.2, why_len),
           "lines": [w["3回続"] or est(0.33, why_len), w["逆に"] or est(0.55, why_len),
                     (w["年の研究"] or est(0.78, why_len)) - 0.8]}
    return spain, why
