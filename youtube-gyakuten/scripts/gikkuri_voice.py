"""ぎっくり腰のあとは冷やす?温める?(新常識クロニクル ぎっくり腰の後どうする編):ナレーションの声だけ作る。

  .venv/bin/python scripts/gikkuri_voice.py            -> output/gikkuri/narration.wav・.mp3、場面ごとの声
  .venv/bin/python scripts/gikkuri_voice.py --text     -> 声は作らず、送る文章(読み方を直したもの)だけ表示
  CHECK_ONLY="語1,語2" をつけると、その語をふくむ場面だけ声を作り直す(ほかの場面は保存した声を使う)

台本は content/gikkuri_story.md の表から読む。仕組みは scripts/miryokudo_worst_voice.py と同じ。
声:MiniMax speech-2.8-hd・Japanese_IntellectualSenior・速さ 1.2。
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STORY = os.path.join(HERE, "..", "content", "gikkuri_story.md")
NARR_TXT = os.path.join(HERE, "..", "content", "gikkuri_narration.txt")
OUT = os.path.join(HERE, "..", "output", "gikkuri")
GAP = 0.6   # 場面と場面の間(秒)
CHECK_ONLY = [w for w in os.environ.get("CHECK_ONLY", "").split(",") if w]

narrate.MM_SPEED = 1.2
narrate.MM_DICT += ["ぎっくり腰/ぎっくりごし", "急性腰痛症/きゅうせいようつうしょう", "非特異的腰痛/ひとくいてきようつう",
                    "腰痛診療ガイドライン/ようつうしんりょうガイドライン", "腰痛/ようつう", "腰/こし", "椎間板/ついかんばん",
                    "椎間関節/ついかんかんせつ", "筋膜/きんまく", "魔女の一撃/まじょのいちげき", "激痛/げきつう",
                    "何気ない/なにげない", "安静/あんせい", "炎症/えんしょう", "捻挫/ねんざ", "応急手当/おうきゅうてあて",
                    "提唱/ていしょう", "圧迫/あっぱく", "温熱/おんねつ", "米国内科学会/べいこくないかがっかい",
                    "軍配/ぐんばい", "低温やけど/ていおんやけど", "発症/はっしょう", "医療機関/いりょうきかん",
                    "血の巡り/ちのめぐり", "筋は通って/すじはとおって", "理屈/りくつ", "何週間/なんしゅうかん",
                    "普段/ふだん", "揺らぎ/ゆらぎ", "中くらい/なかくらい", "乏しい/とぼしい", "和らげ/やわらげ",
                    "身を守ろう/みをまもろう", "腫れて/はれて", "熱を持って/ねつをもって", "画像検査/がぞうけんさ",
                    "お風呂/おふろ", "朝ごはん/あさごはん", "行ってみましょう/いってみましょう", "度合い/どあい",
                    "スポーツ医/スポーツい", "日数/にっすう"]


def ten(n):
    """点数の読み(いってん・はってん・じゅってん)。"""
    k = narrate.big_kana(n) if n else "ぜろ"
    if n % 10 == 1 and n % 100 != 11:
        return k[:-2] + "いってん"
    if n % 10 == 8:
        return k[:-2] + "はってん"
    if n % 10 == 0 and n:
        return k[:-3] + "じゅってん" if k.endswith("じゅう") else k + "てん"
    return k + "てん"


# 文字を直接読み方に置きかえる語(長いものから)
narrate.TEXT_READ += [("1か所", "いっかしょ"), ("2日", "ふつか"), ("7日", "なのか"), ("3つ", "みっつ")]


# 指摘のあった場面だけ、送る文章をこの書き方にする(2026-12-05 指示)。(場面を見分ける語, [(台本の文字, 送る文字)])
# 置きかえた文字は、ほかの読み方の処理を通さず、そのまま MiniMax に送る
KAN = "〇一二三四五六七八九"


def year_kanji(y):
    """1978 -> 千九百七十八、2014 -> 二千十四。"""
    def under(n, units):
        out = ""
        for u, name in units:
            d, n = divmod(n, u)
            if d:
                out += ("" if d == 1 else KAN[d]) + name
        return out + (KAN[n] if n else "")
    th, rest = divmod(y, 1000)
    return ("千" if th == 1 else KAN[th] + "千") + under(rest, [(100, "百"), (10, "十")])


# 全場面:年号は漢数字で送る(NEW_EPISODE.md 2026-12-07 の決まり)。(場面を見分ける語, [(台本の文字, 送る文字)])
YEARS = [1970, 1978, 1986, 1995, 2002, 2003, 2006, 2007, 2012, 2014, 2017, 2020]
SCENE_FIX = [("", [(f"{y}年", year_kanji(y) + "年") for y in YEARS] + [("ぎっくり腰", "ぎっくりごし")])]
# 2026-12-10:「二千六年」は3本とも「ふちむねん」、「便」は3本とも「びん」と聞こえたので、その場面だけかなで送る
SCENE_FIX[0:0] = [("ばかりのとき", [("1日か2日", "いちにちかふつか")])]
# 2026-12-11 指示:1970年代の言い方が変 → かなで。2007年=にせんななねん、2017年=にせんじゅうななねん
# 2026-12-12:間はどちらも0.01秒に詰める(指示)。2026-12-11 再指示:ひらがなの「ななじゅう」は「なじゅう」、「にせんななねん」は「にせんななとし」と聞こえた。
# 年は NEW_EPISODE.md の決まりどおり、数字とネンの間にごく短い間。1970年代は「千九百」のあとに短い間
SCENE_FIX[0:0] = [("1970年代", [("1970年代", "千九百<#0.01#>七十年代")]),
                  ("2007年、アメリカ", [("2007年", "ニセンナナ<#0.01#>ネン")]), ("2017年、米国", [("2017年", "にせんじゅうななねん")])]
SCENE_FIX[0:0] = [("2006年、研究", [("2006年", "にせんろくねん")]), ("おしっこや便", [("便", "べん")])]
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


# 声の最初の数秒の読みを聞き分ける場面(台本の書き出し → (正しい読み, 間違った読み))。2026-12-11 指摘
READING_CHECK = {"2007年": ("にせんななねん", "にせんななとし"), "2017年": ("にせんじゅうななねん", "にせんじゅうななとし"),
                 "1970年代": ("せんきゅうひゃくななじゅうねんだい", "せんきゅうひゃくなじゅうねんだい")}


def scenes():
    out = []
    for line in open(STORY, encoding="utf-8"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"\d+:\d\d", cells[0]):
            out.append((cells[1], cells[2], cells[3]))
    return out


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


def main():
    sc = scenes()
    if "--text" in sys.argv:
        for name, _, narr in sc:
            print(f"[{name}] {narrate.mm_text(narr)}")
        return
    import numpy as np
    import soundfile as sf
    import voice_check
    RATE = narrate.RATE

    def issues(v, narr):
        out = voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)   # 最後の言葉のあとの笑い声などの音
        for key, (good, bad) in READING_CHECK.items():   # 年の「とし」読みなど、文字起こしでは見えない読み
            if narr.startswith(key):
                r = voice_check.reading_check(v, RATE, good, bad)
                if r:
                    out = out + [r]
        return out + ([f"最後に余計な音({tail[0]:.1f}秒)"] if tail else [])

    voices = []
    for i, (name, _, narr) in enumerate(sc):
        v, path = voice(narr)
        if not CHECK_ONLY or any(w in narr for w in CHECK_ONLY):
            best, best_n = v, issues(v, narr)
            for _ in range(4):
                if not best_n:
                    break
                print(f"  ! 作り直し {name}: {best_n[0]}", flush=True)
                v2, _ = voice(narr, fresh=True)
                n2 = issues(v2, narr)
                if len(n2) <= len(best_n):
                    best, best_n = v2, n2
            if best_n:
                print(f"  !! まだ問題あり {name}: {best_n}", flush=True)
            sf.write(path, best, RATE)   # いちばん良い声を保存
            v = best
        voices.append(v)
        print(f"声 {i + 1:2d}/{len(sc)} {len(v) / RATE:5.1f}秒 {name}", flush=True)

    # つなぐ・時間を書き出す
    gap = np.zeros(int(GAP * RATE), dtype="float32")
    parts, starts, t = [], [], 0.0
    for v in voices:
        starts.append(t)
        parts += [v, gap]
        t += len(v) / RATE + GAP
    wav = os.path.join(OUT, "narration.wav")
    sf.write(wav, np.concatenate(parts), RATE)
    import subprocess
    mp3 = os.path.join(OUT, "gikkuri_narration.mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "48000", "-b:a", "160k", mp3], check=True)
    mmss = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"  # noqa: E731
    with open(NARR_TXT, "w", encoding="utf-8") as f:
        for i, ((name, _, narr), s) in enumerate(zip(sc, starts), 1):
            f.write(f"【{i:02d}】{mmss(s)} {name}\n{narr}\n\n")
    # 台本の時間を、声の長さで書き直す
    md = open(STORY, encoding="utf-8").read().split("\n")
    k = 0
    for j, line in enumerate(md):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"\d+:\d\d", cells[0]):
            md[j] = f"| {mmss(starts[k])} | " + " | ".join(cells[1:]) + " |"
            k += 1
    total = f"{int(t // 60)}分{int(t % 60):02d}秒"
    s = "\n".join(md)
    s = re.sub(r"推定 約\d+分\d+秒\(.*?\)", f"声の長さで 約{total}(速さ1.2)", s)
    s = re.sub(r"合計\(推定\)：約\d+分\d+秒", f"合計：約{total}(声の長さ・速さ1.2)", s)
    s = s.replace("| 時間(推定) |", "| 時間 |").replace("状態：初稿(台本のみ。声・動画はまだ作っていない)", "状態：初稿(声あり・速さ1.2。動画はまだ作っていない)")
    open(STORY, "w", encoding="utf-8").write(s)
    print("done:", mp3, total)


if __name__ == "__main__":
    sys.exit(main())
