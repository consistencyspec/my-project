"""朝ごはん100年バトル:受験生向けショート(1080x1920)。本編の答え(目的しだい・受験生は食べる派の判定勝ち)は出さない。

  .venv/bin/python scripts/asagohan_short.py --text   -> 送る文章だけ表示
  .venv/bin/python scripts/asagohan_short.py          -> output/asagohan/asagohan_short.mp4(冒頭0.5秒に表紙)
  .venv/bin/python scripts/asagohan_short.py --cover  -> output/thumbnails/asagohan_short.png(縦サムネイル)だけ

本編(scripts/asagohan_slides_video.py)と同じ声・読み方・効果音・動き(1つずつ出る・テープ・目玉焼きが転がる)。
流れ:受験生への問いかけ → 1917 → 2000年代 → 2014 → 2019 → 受験生の脳には？ → 続きは本編で。
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asagohan_slides_video as base  # noqa: E402  (声の設定・読み方・効果音を使う)
import narrate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "asagohan")
FPS = 30
LEAD, TAIL = 0.3, 0.45
THUMB = "file://" + os.path.abspath(os.path.join(OUT, "..", "thumbnails", "asagohan.png"))   # 最後に本編のサムネを出す(先に asagohan_thumb.py)
TRACK = 9.2          # 1% = 9.2px(.track の幅 920px)
# 年代はカタカナで送る(NEW_EPISODE.md 2026-12-15 の決まり)
base.SCENE_FIX[0:0] = [("2000年代には", [("2000年代", "ニセンネンダイ")])]
# 2026-12-15 指摘:ショートの「1917年」の読みが違う。A(カタカナ)・B(ひらがな)・C(漢数字+間)で A を選んでもらった
base.SCENE_FIX[0:0] = [("始まりは1917年。「朝食", [("1917年", "センキュウヒャクジュウナナネン")])]

SCORE = lambda pct: f"""<div class="score2"><div class="teams"><p class="team eat">食べる派</p><p class="team skip">抜いてOK派</p></div>
<div class="track"><div class="sp" style="width:{round(pct * TRACK)}px"></div><div class="egg"><x-shape class="white" kind="ellipse" style="background:#FFFDF8"></x-shape><x-shape class="yolk" kind="ellipse" style="background:#F6C343"></x-shape></div></div></div>"""  # noqa: E731


def era(year_label, big, h2, lead, tape, prev):
    return f"""<section><p class="round">{year_label}</p><p class="big">{big}</p><h2>{h2}</h2><p class="lead">{lead}</p>
<div class="bubble"><p class="bl">実況席</p><p class="bt">{tape}</p></div>{SCORE(prev)}</section>"""


# (場面, 画面, ナレーション, 動き[(動き, 要素, きっかけの言葉)], 目玉焼き(前の位置, 新しい位置))
SCENES = [
    ("hook", """<section class="dark"><p class="round">新常識クロニクル ｜ 受験生必見</p><h1>受験生、<br>朝ごはん<br>食べてる？</h1>
<p class="lead">この100年、研究の答えは何度もひっくり返ってきた。</p>""" + SCORE(50) + "</section>",
     "受験生のみなさん、朝ごはん、食べてますか？ じつはこの百年、朝ごはんの研究の答えは、何度もひっくり返ってきました。",
     [("rise", "h1", "朝ごはん、食べて"), ("rise", "p.lead", "じつは"), ("drop", ".egg", "ひっくり返って")], (50, 50)),
    ("e1917", era("ROUND 1 ｜ 1917", "1917", "言い出しっぺは<br>雑誌と広告", "「朝食は一日で最も重要な食事」", "それ、宣伝では？", 50),
     "始まりは1917年。「朝食は一日で最も重要な食事」。言い出しっぺは、研究ではなく、雑誌と広告でした。",
     [("pop", "p.big", "始まりは"), ("rise", "p.lead", "「朝食は"), ("rise", "h2", "言い出しっぺ"), ("tape", ".bubble", "雑誌と広告"),
      ("egg", ".egg", None)], (50, 10)),
    ("e2000", era("ROUND 2 ｜ 2000年代", "2000s", "朝食抜きは<br>太る説", "抜く人ほど太っている、というデータが次々に", "食べる派、圧勝ムード！", 10),
     "2000年代には、朝食を抜く人ほど太っている、というデータが次々に。食べる派の圧勝ムードです。",
     [("pop", "p.big", "2000年代"), ("rise", "h2", "朝食を抜く人"), ("rise", "p.lead", "データが"), ("tape", ".bubble", "食べる派の"),
      ("egg", ".egg", None)], (10, 4)),
    ("e2014", era("ROUND 3 ｜ 2014", "2014", "くじ引き実験で<br>体重に差なし", "「食べる組」と「抜く組」に分けて比べた", "まさかの同点!?", 4),
     "ところが2014年。くじ引きで「食べる組」と「抜く組」に分けた実験では、体重に差がありませんでした。",
     [("pop", "p.big", "ところが"), ("rise", "p.lead", "くじ引きで"), ("rise", "h2", "体重に差"), ("tape", ".bubble", "ありませんでした"),
      ("egg", ".egg", None)], (4, 50)),
    ("e2019", era("ROUND 4 ｜ 2019", "2019", "13試験まとめの<br>判定は……", "体重目的なら「抜いてOK」寄り", "抜いてOK派、逆転！", 50),
     "そして2019年。13の試験をまとめた研究では、体重目的なら、食べなくてもOK寄りに。",
     [("pop", "p.big", "そして"), ("rise", "h2", "13の試験"), ("rise", "p.lead", "体重目的なら"), ("tape", ".bubble", "OK寄り"),
      ("egg", ".egg", None)], (50, 68)),
    ("question", """<section class="hot"><p class="round">で、受験生は？</p><h1>受験生の<br>脳には<br>どっちが<br>正解？</h1>
<p class="big q">？？？</p>""" + SCORE(68) + "</section>",
     "じゃあ、受験生の脳にとっては、どっちが正解なのか。",
     [("rise", "h1", "じゃあ"), ("pop", "p.big", "どっちが"), ("hop", ".egg", "正解")], (68, 68)),
    ("end", """<section class="dark"><p class="round">新常識クロニクル</p><h1>答えは<br>本編で！</h1>
<img class="thumb" src="THUMB" alt="本編のサムネイル">
<div class="bubble"><p class="bl">本編</p><p class="bt">朝ごはん100年バトル</p></div></section>""",
     "答えは本編で。新常識クロニクル。",
     [("rise", "h1", "答えは"), ("pop", "img.thumb", "本編で"), ("tape", ".bubble", "新常識")], None),
]

SHORT_CSS = """
section{width:1080px;height:1920px;padding:150px 90px 170px;position:relative}
h1{font-size:132px;line-height:1.15}
h2{font-size:108px;line-height:1.15;margin-top:24px}
.round{font-size:40px;margin-bottom:36px}
.big{font-size:230px;margin-top:10px}
.big.q{margin-top:60px;color:#F6C343;-webkit-text-stroke:0}
section.hot .big.q{color:#FFF6E6}
.lead{font-size:58px;line-height:1.45;margin-top:40px;color:var(--body)}
section.dark .lead{color:#E6D6C2}
.bubble{margin-top:56px;padding:30px 70px}
.bubble .bt{font-size:62px}
.bubble .bl{font-size:34px}
.thumb{width:900px;height:506px;margin-top:70px;border-radius:24px;box-shadow:0 0 0 10px #F6C343}
.score2{margin-top:auto;display:flex;flex-direction:column;gap:56px}
.teams{display:flex;justify-content:space-between}
.team{font-size:40px;padding:10px 32px}
.track{width:920px;height:24px;border-radius:12px;display:flex;align-items:center;position:relative;
  background:linear-gradient(90deg,#C8401F,#F6C343 50%,#2A64C2)}
.sp{flex:none;height:24px}
.egg{position:relative;flex:none;width:120px;height:120px;margin-left:-60px}
.egg .white{position:absolute;left:0;top:0;width:120px;height:120px}
.egg .yolk{position:absolute;left:34px;top:34px;width:52px;height:52px}
"""


def page(section):
    deck = json.load(open(os.path.join(base.DECK, "deck.json"), encoding="utf-8"))
    links = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values() if "href" in f)
    css = open(os.path.join(base.DECK, "deck.css"), encoding="utf-8").read()
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'>{links}<style>"
            "html,body{margin:0;width:1080px;height:1920px;overflow:hidden}aside{display:none}"
            "x-shape{display:block}x-shape[kind=ellipse]{border-radius:50%}"
            f"{css}{base.VIDEO_CSS}{SHORT_CSS}</style></head><body>{section.replace('THUMB', THUMB)}</body></html>")


COVER = f"""<div class="c-top"><p class="round">新常識クロニクル</p><h1>受験生、<br>朝ごはん<br>どっち？</h1></div>
<div class="c-mid"><p class="c-side" style="top:90px">食べる？</p><div class="c-egg"><div class="c-yolk">VS</div></div>
<p class="c-side" style="top:640px;color:#FFF6E6">抜く？</p></div>
<div class="tape c-t1">100年の研究で判定！</div><div class="tape c-t2">受験生必見</div>"""
COVER_CSS = (".c-top{position:absolute;left:0;top:0;width:1080px;height:760px;background:#2B1E16;padding:140px 80px 0;box-sizing:border-box}"
             ".c-top h1{font-size:150px;color:#FFF6E6;line-height:1.12}"
             ".c-mid{position:absolute;left:0;top:760px;width:1080px;height:1160px;"
             "background:linear-gradient(170deg,#C8401F 0 50%,#2A64C2 50% 100%)}"
             ".c-side{position:absolute;left:0;width:1080px;text-align:center;font-family:'M PLUS Rounded 1c',sans-serif;"
             "font-weight:900;font-size:190px;line-height:1;color:#FFF6E6;-webkit-text-stroke:16px #2B1E16;paint-order:stroke fill;margin:0}"
             ".c-egg{position:absolute;left:390px;top:330px;width:300px;height:300px;border-radius:50%;background:#FFFDF8;box-shadow:0 0 0 14px #2B1E16}"
             ".c-yolk{position:absolute;left:80px;top:80px;width:140px;height:140px;border-radius:50%;background:#F6C343;display:flex;"
             "align-items:center;justify-content:center;font-family:'M PLUS Rounded 1c',sans-serif;font-weight:900;font-size:84px;color:#2B1E16}"
             ".tape{position:absolute;background:linear-gradient(180deg,#F8CD55,#F2BC36);clip-path:polygon(" + base.ZIG + "," + base.ZAG + ");"
             "font-family:'M PLUS Rounded 1c',sans-serif;font-weight:900;color:#2B1E16}"
             ".c-t1{left:90px;top:1690px;padding:20px 70px;font-size:84px;transform:rotate(-3deg)}"
             ".c-t2{right:40px;top:150px;padding:10px 46px;font-size:56px;transform:rotate(6deg)}")


def cover(path):
    """縦サムネイル(表紙)。本編の答えは出さない。"""
    work = os.path.abspath(os.path.join(OUT, "short_frames"))
    os.makedirs(work, exist_ok=True)
    h, js = os.path.join(work, "cover.html"), os.path.join(work, "cover.js")
    html = page(f"<section class='dark' style='padding:0'>{COVER}</section>").replace("</style>", COVER_CSS + "</style>")
    open(h, "w", encoding="utf-8").write(html)
    open(js, "w").write(base.NODE_SHOT.replace("width: 1920, height: 1080", "width: 1080, height: 1920")
                        .replace("const jobs = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));",
                                 "const jobs = [{id: 'cover', html: process.argv[2], dir: '', ev: [], fps: 30, frames: []}];")
                        .replace("console.log('絵', j.id, j.frames.length);", "await pg.screenshot({ path: process.argv[3] });"))
    subprocess.run(["node", js, h, os.path.abspath(path)], check=True, env={**os.environ, "NODE_PATH": "/opt/node-tools/node_modules"})
    return path


def timeline(narr, vlen, events, egg):
    ev = [{"k": "rise", "sel": ".round", "t": 0.0, "d": 0.4}]
    last_t, tape_t = 0.3, None
    for k, sel, cue in events:
        if cue and cue not in narr:
            raise SystemExit(f"きっかけの言葉が台本にない: {cue}")
        t = LEAD + vlen * narr.index(cue) / len(narr) if cue else last_t + 0.6
        e = {"k": k, "sel": sel, "t": round(t, 3), "d": base.DUR[k]}
        if k == "egg":
            e["t"] = round(max(t, (tape_t or 0) + 0.8), 3)
            e["from"], e["to"] = round(egg[0] * TRACK), round(egg[1] * TRACK)
        if k == "tape":
            tape_t = t
        ev.append(e)
        last_t = e["t"]
    end = max(e["t"] + e["d"] for e in ev) + 0.7
    return ev, max(LEAD + vlen + TAIL, end)


def main():
    thumbs = os.path.join(OUT, "..", "thumbnails")
    if "--cover" in sys.argv:
        print(cover(os.path.join(thumbs, "asagohan_short.png")))
        return
    if "--text" in sys.argv:
        for sid, _, narr, _, _ in SCENES:
            print(f"[{sid}] {narrate.mm_text(narr)}")
        return
    import numpy as np
    import soundfile as sf
    RATE = narrate.RATE
    sl = [(sid, html, narr) for sid, html, narr, _, _ in SCENES]
    vs = base.voices(sl)
    plans = [timeline(narr, len(v) / RATE, events, egg) for (_, _, narr, events, egg), v in zip(SCENES, vs)]
    # 絵:本編と同じ撮り方(縦の画面)
    jobs = []
    for (sid, html, _), (ev, dur) in zip(sl, plans):
        d = os.path.abspath(os.path.join(OUT, "short_frames", sid))
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        h = os.path.join(d, "slide.html")
        open(h, "w", encoding="utf-8").write(page(html))
        jobs.append({"id": sid, "html": h, "dir": d, "ev": ev, "fps": FPS, "frames": base.frame_list(ev, dur)})
    job = os.path.abspath(os.path.join(OUT, "short_frames", "jobs.json"))
    json.dump(jobs, open(job, "w"))
    js = os.path.abspath(os.path.join(OUT, "short_frames", "shot.js"))
    open(js, "w").write(base.NODE_SHOT.replace("width: 1920, height: 1080", "width: 1080, height: 1920"))
    subprocess.run(["node", js, job], check=True, env={**os.environ, "NODE_PATH": "/opt/node-tools/node_modules"})
    # 音と映像
    bank = base.sfx_bank(RATE)
    total = sum(round(d * FPS) / FPS for _, d in plans)
    buf = np.zeros(int((total + 1) * RATE), dtype="float32")
    cov = os.path.abspath(cover(os.path.join(thumbs, "asagohan_short.png")))   # 冒頭0.5秒は表紙(アプリで表紙に選ぶ)
    COV = 0.5
    buf = np.concatenate([np.zeros(int(COV * RATE), dtype="float32"), buf])
    t0, concat = COV, ["ffconcat version 1.0", f"file '{cov}'", f"duration {COV}"]
    for (sid, _, _), v, (ev, dur), j in zip(sl, vs, plans, jobs):
        dur = round(dur * FPS) / FPS
        s = int((t0 + LEAD) * RATE)
        buf[s:s + len(v)] += v
        for e in ev:
            if e["sel"] == ".round":
                continue
            for name, off in base.SFX_OF.get(e["k"], []):
                a = bank[name]
                i = int((t0 + e["t"] + off) * RATE)
                buf[i:i + len(a)] += a[:len(buf) - i]
        fl = j["frames"]
        for i, f in enumerate(fl):
            nxt = fl[i + 1] if i + 1 < len(fl) else round(dur * FPS)
            concat += [f"file '{j['dir']}/{f:05d}.png'", f"duration {(nxt - f) / FPS:.6f}"]
        print(f"{sid:9s} {t0:5.1f}秒から {dur:4.1f}秒", flush=True)
        t0 += dur
    concat.append(concat[-2])
    wav = os.path.join(OUT, "short_mix.wav")
    sf.write(wav, buf, RATE)
    lst = os.path.join(OUT, "short_frames", "concat.txt")
    open(lst, "w").write("\n".join(concat) + "\n")
    mp4 = os.path.join(OUT, "asagohan_short.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                    "-map", "0:v", "-map", "1:a", "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-t", f"{t0:.3f}", "-movflags", "+faststart", mp4], check=True)
    print("done:", mp4, f"{t0:.1f}秒")


if __name__ == "__main__":
    sys.exit(main())
