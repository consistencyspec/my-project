"""朝ごはん100年バトル(新常識クロニクル):スライドデッキを動画にする。

  .venv/bin/python scripts/asagohan_slides_video.py --text    -> 送る文章(読み方を直したもの)だけ表示
  .venv/bin/python scripts/asagohan_slides_video.py --frames  -> スライドの絵だけ作る
  .venv/bin/python scripts/asagohan_slides_video.py           -> 声・絵・動画を作る(保存した声は使い回す)
  CHECK_ONLY="slideid1,slideid2" をつけると、そのスライドだけ声を作り直す

デッキ:content/asagohan_deck(claude.ai のスライド「朝ごはん100年バトル」の写し)。
各スライドの <aside>(発表者ノート)をナレーションにする。
声:MiniMax speech-2.8-hd・Japanese_IntellectualSenior・速さ 1.2(narrate.py と同じ)。
絵:スライドの HTML を Chromium で 1920x1080 に描き、出てくるときの動き(1.2秒)をコマ送りで撮る。
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.join(HERE, "..", "content", "asagohan_deck")
OUT = os.path.join(HERE, "..", "output", "asagohan")
NARR_TXT = os.path.join(HERE, "..", "content", "asagohan_narration.txt")
FPS = 30
CHECK_ONLY = [w for w in os.environ.get("CHECK_ONLY", "").split(",") if w]

narrate.MM_SPEED = 1.2
narrate.MM_DICT += ["新常識/しんじょうしき", "受験生/じゅけんせい", "目玉焼き/めだまやき", "実況/じっきょう", "伏線/ふくせん",
                    "優等生/ゆうとうせい", "提唱/ていしょう", "栄養士/えいようし", "郡/ぐん", "減量/げんりょう",
                    "代謝/たいしゃ", "時間栄養学/じかんえいようがく", "体内時計/たいないどけい", "空腹感/くうふくかん",
                    "正答率/せいとうりつ", "判定勝ち/はんていがち", "薄毛対策/うすげたいさく", "列伝/れつでん",
                    "書き換えられて/かきかえられて", "総カロリー/そうカロリー", "抜く/ぬく", "抜いて/ぬいて",
                    "相関/そうかん", "因果/いんが", "観察研究/かんさつけんきゅう", "全粒パン/ぜんりゅうパン",
                    "納豆/なっとう", "禁物/きんもつ", "血糖値/けっとうち", "一番/いちばん", "顔を出します/かおをだします"]
narrate.TEXT_READ += [("「食べるべき」寄り", "食べるべき寄り"), ("「食べなくてもOK」寄り", "食べなくてもオーケー寄り"),
                      ("」、", "」"), ("10代", "じゅうだい"), ("ラウンド2", "ラウンドツー"), ("『Good Health』", "グッドヘルス"), ("BMJ", "ビーエムジェイ"), ("RCT", "アールシーティー"),
                      ("低GI", "ていジーアイ"), ("OK", "オーケー"), ("2〜3時間", "にさんじかん"),
                      ("1つ目", "ひとつめ"), ("2つ目", "ふたつめ"), ("3つ目", "みっつめ"), ("3つ", "みっつ"),
                      ("7つ", "ななつ"), ("13の", "じゅうさんの"), ("％", "%"), ("全国学力・学習状況調査", "ぜんこくがくりょく、がくしゅうじょうきょうちょうさ")]
# 年号は漢数字で送る(NEW_EPISODE.md の決まり)。4で終わる年は narrate が「〜よねん」にする
KAN = "〇一二三四五六七八九"


def year_kanji(y):
    out, n = "", y
    for u, name in ((1000, "千"), (100, "百"), (10, "十")):
        d, n = divmod(n, u)
        if d:
            out += ("" if d == 1 else KAN[d]) + name
    return out + (KAN[n] if n else "")


YEARS = [1917, 1940, 1970, 1990, 2000, 2010, 2013, 2019, 2022, 2026]
SCENE_FIX = [("", [(f"{y}年", year_kanji(y) + "年") for y in YEARS])]
# 2026-12-14 指摘の読み違い。辞書(MM_DICT・TEXT_READ)に足すと全部の声が作り直しになるので、送る文字の置きかえで直す
SCENE_FIX[0:0] = [("", [("一日で", "いちにちで"), ("家庭", "かてい"), ("260キロカロリー", "二百六十キロカロリー"),
                        ("食べる組", "たべるくみ"), ("抜く組", "ぬくくみ"), ("食べた組", "たべたくみ"), ("抜いた組", "ぬいたくみ"),
                        ("第3位", "だいさんい"), ("第2位", "だいにい"), ("第1位", "だいいちい")])]
# 2026-12-15 指摘:「千九百九十年代」が「1910年代」と聞こえた。A/B/C(間を詰める・ひらがな・カタカナ)で C を選んでもらった
SCENE_FIX[0:0] = [("1990年代から", [("1990年代から2000年代", "センキュウヒャクキュウジュウネンダイから、ニセンネンダイ")])]
# 2026-12-15 指摘:「第3位」の「位」の言い方がおかしい。A(漢数字)・B(カタカナ)・C(第+ひらがな)で B を選んでもらった
SCENE_FIX[0:0] = [("第3位、第2位", [("第3位", "ダイサンイ"), ("第2位", "ダイニイ"), ("第1位", "ダイイチイ")])]
# 2026-12-14 指摘:「初めて」は禁物 →「は、禁物」と間があく。かぎかっこのすぐあとが助詞なら、かっこを取って続けて読む
QUOTE_PARTICLE = re.compile(r"」(?=[はとにをがでもの])")
_mm_text = narrate.mm_text


def mm_text_fixed(text):
    text = QUOTE_PARTICLE.sub("", text)
    fixes = [f for key, fs in SCENE_FIX if key in text for f in fs]
    marks = []
    for src, dst in fixes:
        if src in text:
            m = "QZ" + chr(65 + len(marks)) + "Q"
            text = text.replace(src, m)
            marks.append((m, dst))
    out = _mm_text(text)
    for m, dst in marks:
        out = out.replace(m, dst)
    return out


narrate.mm_text = mm_text_fixed


def slides():
    deck = json.load(open(os.path.join(DECK, "deck.json"), encoding="utf-8"))
    out = []
    for sid in deck["order"]:
        src = open(os.path.join(DECK, "slides", f"{sid}.html"), encoding="utf-8").read()
        note = re.search(r"<aside>(.*?)</aside>", src, re.S)
        out.append((sid, src, html.unescape(re.sub(r"<[^>]+>", "", note.group(1))).strip() if note else ""))
    return deck, out


def page(deck, section):
    links = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values() if "href" in f)
    css = open(os.path.join(DECK, "deck.css"), encoding="utf-8").read()
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'>{links}<style>"
            "html,body{margin:0;width:1920px;height:1080px;overflow:hidden}"
            "section{width:1920px;height:1080px;position:relative}aside{display:none}"
            "x-shape{display:block}x-shape[kind=ellipse]{border-radius:50%}"
            f"{css}{VIDEO_CSS}</style></head><body>{section}</body></html>")


# ---- 動画だけの見た目:動きは下の EVENTS で付ける(CSS の動きは止める)。黄色いツッコミは斜めに貼るテープ
ZIG = ",".join(f"calc(100% - {0 if i % 2 == 0 else 12}px) {i * 10}%" for i in range(11))
ZAG = ",".join(f"{12 if i % 2 == 0 else 0}px {100 - i * 10}%" for i in range(11))
VIDEO_CSS = ("*,*::before,*::after{animation:none!important;transition:none!important}"
             f".bubble{{border-radius:0;padding:22px 52px;transform:rotate(-4deg);clip-path:polygon({ZIG},{ZAG});"
             "box-shadow:none;background:linear-gradient(180deg,#F8CD55,#F2BC36)}")
LEAD = 0.5      # スライドが出てから話し始めるまで
TAIL = 0.7      # 話し終わってから次のスライドまで
EGG = {"cover": 50, "rules": 50, "r1": 10, "r2": 18, "r3": 4, "r4": 50, "r5": 68, "r6": 42, "r7": 28}   # 目玉焼きの位置(%)
TRACK = 11.6    # 1% = 11.6px(.track の幅 1160px)
DUR = {"rise": 0.45, "pop": 0.45, "show": 0.3, "tape": 0.35, "egg": 1.0, "drop": 0.7, "hop": 0.5, "wipe": 0.6}
RS = [("rise", ".rside"), ("rise", ".rtext > p:nth-child(1)"), ("rise", ".rtext > p:nth-child(2)")]
CARD = lambda i: ("pop", f".cards > .card:nth-child({i})")  # noqa: E731
# スライドごとの動き:(動き, 要素, ナレーションのきっかけの言葉)。きっかけの言葉を話すころに出る
# tape=黄色いツッコミを貼る(ペタッ)・egg=目玉焼きが転がる(コロコロ)。tape と egg はスライドの最後
EVENTS = {
    "cover": [("rise", "section > p:nth-child(3)", "食べる派と"), ("rise", "section > p:nth-child(4)", "100年の研究"),
              ("drop", ".egg", "真ん中の目玉焼き")],
    "rules": [(*CARD(1), "「食べるべき」寄り"), (*CARD(3), "「食べなくてもOK」寄り"), (*CARD(2), "真ん中は引き分け"),
              ("hop", ".egg", "試合開始"), ("show", ".call", "試合開始")],
    "r1": [(*RS[0], "始まりは"), (*RS[1], "シリアルで有名な"), (*RS[2], "そして1940年代"), ("show", ".rtext > .src", None),
           ("tape", ".bubble", "出発点は"), ("egg", ".egg", "食べる派の先制点")],
    "r2": [(*RS[0], "1970年代"), (*RS[1], "アラメダ郡"), (*RS[2], "ただしこれは"), ("show", ".rtext > .src", None),
           ("tape", ".bubble", "優等生"), ("egg", ".egg", "ここ、後半戦")],
    "r3": [(*RS[1], "1990年代"), (*RS[2], "減量に成功して"), (*RS[0], "約8割"), ("show", ".rtext > .src", None),
           ("tape", ".bubble", "目玉焼きは左端"), ("egg", ".egg", "ただ、ここまで")],
    "timeout": [(*CARD(1), "観察研究は"), (*CARD(2), "一方、ランダム化"), ("rise", ".note", "2010年代")],
    "r4": [(*RS[1], "2013年"), (*RS[0], "そして2014年"), (*RS[2], "減量中の大人"), ("show", ".rtext > .src", None),
           ("tape", ".bubble", "目玉焼きは一気に"), ("egg", ".egg", "まさかの同点")],
    "r5": [(*CARD(1), "結果は"), (*CARD(2), "体重は朝食を"), ("rise", "section > p[style]", "研究の質は"),
           ("egg", ".egg", "ここで抜いてOK派")],
    "r6": [(*RS[0], "「時間栄養学」"), (*RS[1], "体内時計の研究"), (*RS[2], "一方、2022年"), ("show", ".rtext > .src", None),
           ("tape", ".bubble", "勝負は"), ("egg", ".egg", None)],
    "r7": [(*RS[0], "では、受験生"), (*RS[1], "子どもや10代"), (*RS[2], "日本の全国学力"), ("show", ".rtext > .src", None),
           ("tape", ".bubble", "ラウンド2の"), ("egg", ".egg", None)],
    "score": [("wipe", "svg", "広告と観察研究", 640), ("wipe", "svg", "2000年代に最大", 850), ("wipe", "svg", "くじ引き実験と", 1280),
              ("wipe", "svg", "そして今は", 1664), ("show", "section > p.src", "100年かけて")],
    "verdict": [(*CARD(1), "体重管理が"), (*CARD(2), "頭のはたらき"), (*CARD(3), "体のリズム"), ("pop", ".note", "つまり受験生")],
    "action": [(*CARD(1), "1つ目"), (*CARD(2), "2つ目"), (*CARD(3), "3つ目"), ("rise", ".note", "普段朝食を")],
    "next": [("rise", "section > p:nth-child(3)", "髪の毛のために"), (*CARD(1), "第3位"), (*CARD(2), "第2位"), (*CARD(3), "そして第1位"),
             ("tape", ".bubble", "まさかの")],
    "outro": [("rise", "section > p:nth-child(3)", "今日の判定"), ("tape", "section > div", "受験生のみなさん"),
              ("rise", ".note", "チャンネル登録")],
}


def timeline(sid, narr, vlen):
    """きっかけの言葉の位置(文字の割合)から、出る時刻を決める。戻り値:[{k, sel, t, d, ...}]、スライドの長さ"""
    ev = [{"k": "rise", "sel": ".round", "t": 0.0, "d": 0.45}, {"k": "rise", "sel": "h1, h2", "t": 0.12, "d": 0.45}]
    order = [s for s in EGG]
    prev = EGG[order[order.index(sid) - 1]] if sid in EGG and order.index(sid) > 0 else EGG.get(sid)
    last_t, tape_t, wipe_x = 0.6, None, 260
    for item in EVENTS.get(sid, []):
        k, sel, cue = item[:3]
        if cue and cue in narr:
            t = LEAD + vlen * narr.index(cue) / len(narr)
        elif cue:
            raise SystemExit(f"{sid}: きっかけの言葉が台本にない: {cue}")
        else:
            t = last_t + 0.6
        e = {"k": k, "sel": sel, "t": round(t, 3), "d": DUR[k]}
        if k == "egg":
            e["t"] = round(max(t, (tape_t or 0) + 0.9), 3)
            e["from"], e["to"] = round(prev * TRACK), round(EGG[sid] * TRACK)
            ev.append({"k": "show", "sel": ".call", "t": e["t"] + 0.9, "d": 0.3})
        if k == "tape":
            tape_t = t
        if k == "wipe":
            e["from"], e["to"] = wipe_x, item[3]
            wipe_x = item[3]
        ev.append(e)
        last_t = e["t"]
    if sid == "score":
        ev.insert(2, {"k": "wipe", "sel": "svg", "t": 0.0, "d": 0.0, "from": 260, "to": 260})
    end = max(e["t"] + e["d"] for e in ev) + 0.9
    return ev, max(LEAD + vlen + TAIL, end)


NODE_SHOT = r"""
const { chromium } = require('playwright');
const jobs = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const SET = (EV) => {
  const ease = p => 1 - Math.pow(1 - p, 3);
  const back = p => 1 + 2.7 * Math.pow(p - 1, 3) + 1.7 * Math.pow(p - 1, 2);
  const bounce = p => { const n = 7.5625, d = 2.75;
    if (p < 1 / d) return n * p * p; if (p < 2 / d) return n * (p -= 1.5 / d) * p + .75;
    if (p < 2.5 / d) return n * (p -= 2.25 / d) * p + .9375; return n * (p -= 2.625 / d) * p + .984375; };
  window.setT = t => { for (const e of EV) {
    const el = document.querySelector(e.sel); if (!el) continue;
    const p = e.d ? Math.max(0, Math.min(1, (t - e.t) / e.d)) : (t >= e.t ? 1 : 0);
    if (e.k === 'rise') { el.style.opacity = p; el.style.transform = `translateY(${(1 - ease(p)) * 30}px)`; }
    else if (e.k === 'pop') { el.style.opacity = Math.min(1, p * 2); el.style.transform = `scale(${0.82 + 0.18 * back(p)})`; }
    else if (e.k === 'show') { el.style.opacity = p; }
    else if (e.k === 'tape') { el.style.opacity = t < e.t ? 0 : 1;
      el.style.transform = `rotate(${-14 + 10 * back(p)}deg) scale(${1.45 - 0.45 * ease(p)})`; }
    else if (e.k === 'egg') { const w = e.from + (e.to - e.from) * ease(p);
      el.previousElementSibling.style.width = w + 'px';
      const a = (w - e.from) / 30, y = el.querySelector('.yolk');
      y.style.transform = `translate(${Math.sin(a) * 9}px, ${(1 - Math.cos(a)) * 9}px)`;
      el.style.transform = `translateY(${-Math.abs(Math.sin(p * Math.PI * 3)) * 10 * (1 - p)}px)`; }
    else if (e.k === 'drop') { el.style.opacity = t < e.t ? 0 : 1; el.style.transform = `translateY(${-160 * (1 - bounce(p))}px)`; }
    else if (e.k === 'hop') { el.style.transform = `translateY(${-Math.sin(Math.PI * p) * 70}px)`; }
    else if (e.k === 'wipe') { const w = e.from + (e.to - e.from) * ease(p); el.style.clipPath = `inset(0 ${1664 - w}px 0 0)`; }
  } };
};
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const j of jobs) {
    await pg.goto('file://' + j.html, { waitUntil: 'networkidle' });
    await pg.evaluate(() => document.fonts.ready);
    await pg.evaluate(SET, j.ev);
    for (const f of j.frames) {
      await pg.evaluate(t => window.setT(t), f / j.fps);
      await pg.screenshot({ path: `${j.dir}/${String(f).padStart(5, '0')}.png` });
    }
    console.log('絵', j.id, j.frames.length);
  }
  await b.close();
})();
"""


def frame_list(ev, dur):
    need = {0}
    for e in ev:
        a, b = int(e["t"] * FPS), int((e["t"] + e["d"]) * FPS) + 1
        need.update(range(a, b + 1))
    return sorted(f for f in need if f < int(dur * FPS))


def frames(deck, sl, plans):
    """スライドの絵を作る。動いている間だけコマを撮り、止まっている間は同じ絵を伸ばす。"""
    jobs = []
    for (sid, src, _), (ev, dur) in zip(sl, plans):
        d = os.path.abspath(os.path.join(OUT, "frames", sid))
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        h = os.path.join(d, "slide.html")
        open(h, "w", encoding="utf-8").write(page(deck, src))
        jobs.append({"id": sid, "html": h, "dir": d, "ev": ev, "fps": FPS, "frames": frame_list(ev, dur)})
    job = os.path.abspath(os.path.join(OUT, "frames", "jobs.json"))
    json.dump(jobs, open(job, "w"))
    js = os.path.abspath(os.path.join(OUT, "frames", "shot.js"))
    open(js, "w").write(NODE_SHOT)
    subprocess.run(["node", js, job], check=True, env={**os.environ, "NODE_PATH": "/opt/node-tools/node_modules"})


# ---- 効果音(合成)
def sfx_bank(R):
    import numpy as np
    rng = np.random.default_rng(7)

    def env(n, a=0.003, r=0.1):
        t = np.arange(n) / R
        return np.minimum(1, t / a) * np.exp(-t / r)

    def tone(f, dur, r=0.1, vol=0.3, f2=None):
        n = int(dur * R)
        fr = np.linspace(f, f2 or f, n)
        return (np.sin(2 * np.pi * np.cumsum(fr) / R) * env(n, r=r) * vol).astype("float32")

    def lp_noise(dur, vol, k=6):
        n = int(dur * R)
        x = np.convolve(rng.normal(0, 1, n + k), np.ones(k) / k, "valid")[:n]
        return (x * env(n, 0.001, dur / 3) * vol).astype("float32")

    def mix(*parts):
        n = max(int(t * R) + len(a) for t, a in parts)
        out = np.zeros(n, "float32")
        for t, a in parts:
            out[int(t * R): int(t * R) + len(a)] += a
        return out

    bank = {"pon": mix((0, tone(1047, 0.16, 0.05, 0.16)), (0.03, tone(1568, 0.12, 0.03, 0.07))),   # ポン(小さく)
            "peta": mix((0, lp_noise(0.05, 0.25, 2)), (0.04, tone(190, 0.14, 0.05, 0.5, 95)),        # ペタッ(テープ)
                        (0.04, lp_noise(0.06, 0.35, 10))),
            "pin": mix((0, tone(1568, 0.5, 0.15, 0.14)), (0.0, tone(2349, 0.4, 0.1, 0.07))),            # ピン(止まった)
            "land": mix((0, tone(420, 0.16, 0.05, 0.35, 180))),                                          # トン(着地)
            "boing": tone(330, 0.35, 0.12, 0.28, 660)}                                                   # ピョン
    roll = []                                                                                           # コロコロ(転がる)
    for k in range(9):
        roll.append((k * 0.105, tone(rng.uniform(700, 950), 0.05, 0.012, 0.22 * (1 - k / 12))))
    bank["koro"] = mix(*roll)
    return bank


SFX_OF = {"rise": [("pon", 0.0)], "pop": [("pon", 0.0)], "tape": [("peta", 0.12)], "egg": [("koro", 0.0), ("pin", 0.95)],
          "drop": [("land", 0.2), ("land", 0.5)], "hop": [("boing", 0.0)], "wipe": [("pon", 0.0)]}


def voice(narr, fresh=False, tag=""):
    import numpy as np
    import soundfile as sf
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(narr)}".encode()).hexdigest()[:12]
    path = os.path.join(OUT, "voice", f"{key}{tag}.wav")
    if fresh or not os.path.exists(path):
        sf.write(path, narrate.synth(narr), narrate.RATE)
    a, _ = sf.read(path, dtype="float32")
    return np.asarray(a), path


# 2026-12-14 指摘の読みを直した場面:A/B/C を作って聞き比べてもらう。PICK に選んだものを書く(書くまでは A)
ABC = ["r1", "timeout", "r5", "r6", "action", "outro"]
PICK = {"r1": "B", "timeout": "A", "r5": "C", "r6": "A", "action": "A", "outro": "B"}   # 2026-12-15 指示


def voices(sl):
    import numpy as np
    import soundfile as sf
    import voice_check
    RATE = narrate.RATE

    def issues(v, narr):
        out = voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)   # 最後の言葉のあとの笑い声などの音
        return out + ([f"最後に余計な音({tail[0]:.1f}秒)"] if tail else [])

    def checked(narr, tag, fresh):
        v, path = voice(narr, fresh=fresh, tag=tag)
        if fresh or not os.path.exists(path + ".ok"):
            best, best_n = v, issues(v, narr)
            for _ in range(4):
                if not best_n:
                    break
                print(f"  ! 作り直し{tag}: {best_n[0]}", flush=True)
                v2, _ = voice(narr, fresh=True, tag=tag)
                n2 = issues(v2, narr)
                if len(n2) <= len(best_n):
                    best, best_n = v2, n2
            if best_n:
                print(f"  !! まだ問題あり{tag}: {best_n}", flush=True)
            sf.write(path, best, RATE)
            open(path + ".ok", "w").write("\n".join(best_n))
            v = best
        return v

    out = []
    beep = np.concatenate([np.zeros(int(0.5 * RATE)), np.sin(2 * np.pi * 880 * np.arange(int(0.25 * RATE)) / RATE) * 0.2,
                           np.zeros(int(0.5 * RATE))]).astype("float32")
    for sid, _, narr in sl:
        fresh = bool(CHECK_ONLY) and sid in CHECK_ONLY
        takes = {"A": checked(narr, "", fresh)}
        if sid in ABC:
            for t in "BC":
                takes[t] = checked(narr, "_" + t, fresh)
            d = os.path.join(OUT, "abc")
            os.makedirs(d, exist_ok=True)
            wav = os.path.join(d, f"{sid}_ABC.wav")
            sf.write(wav, np.concatenate([takes["A"], beep, takes["B"], beep, takes["C"]]), RATE)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "160k", wav[:-4] + ".mp3"], check=True)
        v = takes[PICK.get(sid, "A")]
        out.append(v)
        print(f"声 {sid:8s} {len(v) / RATE:5.1f}秒 {PICK.get(sid, 'A')}", flush=True)
    return out


def main():
    deck, sl = slides()
    if "--text" in sys.argv:
        for sid, _, narr in sl:
            print(f"[{sid}] {narrate.mm_text(narr)}\n")
        return
    import numpy as np
    import soundfile as sf
    RATE = narrate.RATE
    vs = voices(sl)
    plans = [timeline(sid, narr, len(v) / RATE) for (sid, _, narr), v in zip(sl, vs)]
    if "--no-frames" not in sys.argv:
        frames(deck, sl, plans)
    # 音:声(LEAD 秒おいて)+ 効果音
    bank = sfx_bank(RATE)
    total = sum(round(d * FPS) / FPS for _, d in plans)
    mixbuf = np.zeros(int((total + 1) * RATE), dtype="float32")
    sfxbuf = np.zeros_like(mixbuf)
    t0, lines = 0.0, []
    concat = ["ffconcat version 1.0"]
    for (sid, _, narr), v, (ev, dur) in zip(sl, vs, plans):
        dur = round(dur * FPS) / FPS
        s = int((t0 + LEAD) * RATE)
        mixbuf[s:s + len(v)] += v
        for e in ev:
            for name, off in SFX_OF.get(e["k"], []):
                if e["sel"] in (".round", "h1, h2") or (e["k"] == "wipe" and e["d"] == 0):
                    continue
                a = bank[name]
                i = int((t0 + e["t"] + off) * RATE)
                sfxbuf[i:i + len(a)] += a[:len(sfxbuf) - i]
        fl = frame_list(ev, dur)
        d = os.path.abspath(os.path.join(OUT, "frames", sid))
        for i, f in enumerate(fl):
            nxt = fl[i + 1] if i + 1 < len(fl) else round(dur * FPS)
            concat += [f"file '{d}/{f:05d}.png'", f"duration {(nxt - f) / FPS:.6f}"]
        lines.append(f"{int(t0 // 60)}:{int(t0 % 60):02d} [{sid}]\n{narr}\n")
        t0 += dur
    concat.append(concat[-2])   # 最後の絵を一度書き足す(ffconcat の決まり)
    wav = os.path.join(OUT, "mix.wav")
    sf.write(wav, mixbuf + sfxbuf, RATE)
    lst = os.path.join(OUT, "frames", "concat.txt")
    open(lst, "w").write("\n".join(concat) + "\n")
    mp4 = os.path.join(OUT, "asagohan_slides.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                    "-map", "0:v", "-map", "1:a", "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{t0:.3f}", "-movflags", "+faststart", mp4], check=True)
    open(NARR_TXT, "w", encoding="utf-8").write("\n".join(lines))
    print("done:", mp4, f"{int(t0 // 60)}分{int(t0 % 60):02d}秒")


if __name__ == "__main__":
    sys.exit(main())
