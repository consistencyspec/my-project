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
ANIM = 1.2      # スライドの出てくる動きを撮る長さ(秒)
LEAD = 0.5      # スライドが出てから話し始めるまで
TAIL = 0.7      # 話し終わってから次のスライドまで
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
_mm_text = narrate.mm_text


def mm_text_fixed(text):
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
            f"{css}</style></head><body>{section}</body></html>")


NODE_SHOT = r"""
const { chromium } = require('playwright');
const [, , jobFile, fps, n] = process.argv;
(async () => {
  const jobs = JSON.parse(require('fs').readFileSync(jobFile, 'utf8'));
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const j of jobs) {
    await pg.goto('file://' + j.html, { waitUntil: 'networkidle' });
    await pg.evaluate(() => document.fonts.ready);
    await pg.evaluate(() => document.getAnimations().forEach(a => a.pause()));
    for (let i = 0; i < +n; i++) {
      await pg.evaluate(t => document.getAnimations().forEach(a => a.currentTime = t), i * 1000 / +fps);
      await pg.screenshot({ path: `${j.dir}/${String(i).padStart(3, '0')}.png` });
    }
    console.log('絵', j.id);
  }
  await b.close();
})();
"""


def frames(deck, sl):
    """スライドの絵(動きのコマ)を作る。Chromium は Node の Playwright で動かす(venv に Playwright がないため)。"""
    n = int(ANIM * FPS)
    jobs = []
    for sid, src, _ in sl:
        d = os.path.abspath(os.path.join(OUT, "frames", sid))
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        h = os.path.join(d, "slide.html")
        open(h, "w", encoding="utf-8").write(page(deck, src))
        jobs.append({"id": sid, "html": h, "dir": d})
    job = os.path.abspath(os.path.join(OUT, "frames", "jobs.json"))
    json.dump(jobs, open(job, "w"))
    js = os.path.abspath(os.path.join(OUT, "frames", "shot.js"))
    open(js, "w").write(NODE_SHOT)
    subprocess.run(["node", js, job, str(FPS), str(n)], check=True,
                   env={**os.environ, "NODE_PATH": "/opt/node-tools/node_modules"})


def voice(narr, fresh=False):
    import numpy as np
    import soundfile as sf
    os.makedirs(os.path.join(OUT, "voice"), exist_ok=True)
    key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(narr)}".encode()).hexdigest()[:12]
    path = os.path.join(OUT, "voice", f"{key}.wav")
    if fresh or not os.path.exists(path):
        sf.write(path, narrate.synth(narr), narrate.RATE)
    a, _ = sf.read(path, dtype="float32")
    return np.asarray(a), path


def voices(sl):
    import soundfile as sf
    import voice_check
    RATE = narrate.RATE

    def issues(v, narr):
        out = voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)   # 最後の言葉のあとの笑い声などの音
        return out + ([f"最後に余計な音({tail[0]:.1f}秒)"] if tail else [])

    out = []
    for sid, _, narr in sl:
        v, path = voice(narr)
        if not CHECK_ONLY or sid in CHECK_ONLY:
            if CHECK_ONLY:
                v, path = voice(narr, fresh=True)
            best, best_n = v, issues(v, narr)
            for _ in range(4):
                if not best_n:
                    break
                print(f"  ! 作り直し {sid}: {best_n[0]}", flush=True)
                v2, _ = voice(narr, fresh=True)
                n2 = issues(v2, narr)
                if len(n2) <= len(best_n):
                    best, best_n = v2, n2
            if best_n:
                print(f"  !! まだ問題あり {sid}: {best_n}", flush=True)
            sf.write(path, best, RATE)
            v = best
        out.append(v)
        print(f"声 {sid:8s} {len(v) / RATE:5.1f}秒", flush=True)
    return out


def main():
    deck, sl = slides()
    if "--text" in sys.argv:
        for sid, _, narr in sl:
            print(f"[{sid}] {narrate.mm_text(narr)}\n")
        return
    if "--frames" in sys.argv:
        frames(deck, sl)
        return
    import numpy as np
    import soundfile as sf
    RATE = narrate.RATE
    vs = voices(sl)
    if not os.path.isdir(os.path.join(OUT, "frames", sl[-1][0])):
        frames(deck, sl)
    # 声を並べる(スライドごとに LEAD 秒おいて話す)
    parts, durs = [], []
    for v in vs:
        dur = max(ANIM, LEAD + len(v) / RATE + TAIL)
        dur = round(dur * FPS) / FPS
        seg = np.zeros(int(round(dur * RATE)), dtype="float32")
        s = int(LEAD * RATE)
        seg[s:s + len(v)] = v[:len(seg) - s]
        parts.append(seg)
        durs.append(dur)
    wav = os.path.join(OUT, "narration.wav")
    sf.write(wav, np.concatenate(parts), RATE)
    # スライドごとの映像:動きのコマ → 最後のコマで止める
    segs = []
    for (sid, _, _), dur in zip(sl, durs):
        seg = os.path.join(OUT, "seg", f"{sid}.mp4")
        os.makedirs(os.path.dirname(seg), exist_ok=True)
        hold = dur - ANIM
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
                        "-i", os.path.join(OUT, "frames", sid, "%03d.png"),
                        "-vf", f"tpad=stop_mode=clone:stop_duration={hold:.3f},format=yuv420p",
                        "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18", seg], check=True)
        segs.append(seg)
    lst = os.path.join(OUT, "seg", "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(s)}'\n" for s in segs))
    mp4 = os.path.join(OUT, "asagohan_slides.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", mp4], check=True)
    mmss = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"  # noqa: E731
    t = 0.0
    with open(NARR_TXT, "w", encoding="utf-8") as f:
        for (sid, _, narr), d in zip(sl, durs):
            f.write(f"{mmss(t)} [{sid}]\n{narr}\n\n")
            t += d
    print("done:", mp4, f"{int(t // 60)}分{int(t % 60):02d}秒")


if __name__ == "__main__":
    sys.exit(main())
