"""魅力度ワースト県は本当にワーストなのか(新常識クロニクル):ナレーションの声だけ作る。

  .venv/bin/python scripts/miryokudo_worst_voice.py            -> output/miryokudo_worst/narration.wav・.mp3、場面ごとの声
  .venv/bin/python scripts/miryokudo_worst_voice.py --text     -> 声は作らず、送る文章(読み方を直したもの)だけ表示
  CHECK_ONLY="語1,語2" をつけると、その語をふくむ場面だけ声を作り直す(ほかの場面は保存した声を使う)

台本は content/miryokudo_worst_story.md の表から読む(台本を直せば声も変わる)。
声:MiniMax speech-2.8-hd・Japanese_IntellectualSenior・速さ 1.2(2026-12-05 指示)。
作ったあと:content/miryokudo_worst_narration.txt(外部用の原稿)と、台本の時間を声の長さで書き直す。
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import narrate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STORY = os.path.join(HERE, "..", "content", "miryokudo_worst_story.md")
NARR_TXT = os.path.join(HERE, "..", "content", "miryokudo_worst_narration.txt")
OUT = os.path.join(HERE, "..", "output", "miryokudo_worst")
GAP = 0.6   # 場面と場面の間(秒)
CHECK_ONLY = [w for w in os.environ.get("CHECK_ONLY", "").split(",") if w]

narrate.MM_SPEED = 1.2
narrate.MM_DICT += ["魅力度/みりょくど", "幸福度/こうふくど", "茨城/いばらき", "栃木/とちぎ", "群馬/ぐんま", "埼玉/さいたま",
                    "佐賀/さが", "徳島/とくしま", "鳥取/とっとり", "滋賀/しが", "福井/ふくい", "山口/やまぐち",
                    "琵琶湖/びわこ", "上勝町/かみかつちょう", "神山町/かみやまちょう", "鳴門/なると", "渦潮/うずしお",
                    "阿波おどり/あわおどり", "翔んで埼玉/とんでさいたま", "日光/にっこう", "那須/なす",
                    "国営ひたち海浜公園/こくえいひたちかいひんこうえん", "日本総合研究所/にほんそうごうけんきゅうしょ",
                    "ブランド総合研究所/ブランドそうごうけんきゅうしょ", "高等専門学校/こうとうせんもんがっこう",
                    "国民スポーツ大会/こくみんスポーツたいかい", "異議/いぎ", "唱え/となえ", "遠のき/とおのき",
                    "大自然/だいしぜん", "一言/ひとこと", "添える/そえる", "真の/しんの", "上の方/うえのほう",
                    "中の暮らし/なかのくらし", "文句なし/もんくなし", "最下位/さいかい", "行ってみましょう/いってみましょう",
                    "生産量/せいさんりょう", "暮らし/くらし", "目安/めやす", "高評価/こうひょうか", "地方/ちほう"]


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
narrate.TEXT_READ += [("下から10の県", "下位のじゅっけん"), ("約3万人", "やくさんまんにん"), ("SNS", "エスエヌエス"),
                      ("18回", "じゅうはっかい"), ("17回", "じゅうななかい"), ("12回", "じゅうにかい"), ("6回", "ろっかい"),
                      ("3回", "さんかい"), ("1つめ", "ひとつめ"), ("2つめ", "ふたつめ"), ("3つめ", "みっつめ"),
                      ("2つ", "ふたつ"), ("1つ", "ひとつ"), ("3県", "さんけん"), ("7県", "ななけん"), ("2年ごと", "にねんごと")]
narrate.TEXT_READ += [(f"{n}点", ten(n)) for n in range(200, -1, -1)]
narrate.TEXT_READ += [(f"{n}位", narrate.kana(n) + "い") for n in range(47, 0, -1)]


# 指摘のあった場面だけ、送る文章をこの書き方にする(2026-12-05 指示)。(場面を見分ける語, [(台本の文字, 送る文字)])
# 置きかえた文字は、ほかの読み方の処理を通さず、そのまま MiniMax に送る
SCENE_FIX = [("全国の約3万人", [("約3万人", "やくサンマンニン"), ("38位", "サンジュウハチイ")]),
             ("全47都道府県", [("全47都道府県", "全ヨン重ナナ都道府県"), ("2012年", "にせんじゅうにねん")]),
             ("1つ上なら", [("1つ上なら", "一つ植えなら")]),
             ("ぎっくり腰", [("ぎっくり腰", "ぎっくりごし"), ("処置", "しょち"), ("安静", "あんせい")])]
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
    mp3 = os.path.join(OUT, "miryokudo_worst_narration.mp3")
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
