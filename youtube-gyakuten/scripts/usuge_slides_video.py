"""薄毛対策おもしろ列伝ランキング(新常識クロニクル):スライドデッキをナレーション付きの動画にする。

  .venv/bin/python scripts/usuge_slides_video.py --text    -> 送る文章(読み方を直したもの)だけ表示
  .venv/bin/python scripts/usuge_slides_video.py           -> 声・絵・動画を作る(保存した声は使い回す)
  CHECK_ONLY="rank7,sh1" をつけると、そのスライドだけ声を作り直す

デッキ:content/usuge_deck(claude.ai のスライド「薄毛対策おもしろ列伝ランキング」の写し。
scripts/usuge_deck_build.py で作る)。作り方は朝ごはんの回(asagohan_slides_video.py)をそのまま使い、
デッキ・動き・読み方だけをこの回のものに差しかえる。
動き:項目は1つずつ(ポン)、判定ハンコは上から押す(ドン)、黄色いツッコミは最後に斜めのテープ(ペタッ)。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asagohan_slides_video as base  # noqa: E402
import narrate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
base.DECK = os.path.join(HERE, "..", "content", "usuge_deck")
base.OUT = os.path.join(HERE, "..", "output", "usuge")
base.NARR_TXT = os.path.join(HERE, "..", "content", "usuge_narration.txt")
base.ABC, base.PICK, base.EGG = [], {}, {}

narrate.MM_DICT += ["逆立ち/さかだち", "毛根/もうこん", "頭皮/とうひ", "毛髪/もうはつ", "清浄/せいじょう", "発毛/はつもう",
                    "育毛/いくもう", "外用/がいよう", "内服/ないふく", "自毛植毛/じもうしょくもう", "皮膚科/ひふか",
                    "判定不要/はんていふよう", "本気度/ほんきど", "去勢/きょせい", "月桂冠/げっけいかん",
                    "西洋わさび/せいようわさび", "抜け毛/ぬけげ", "薬用/やくよう", "海藻/かいそう", "命がけ/いのちがけ",
                    "成績表/せいせきひょう", "科目/かもく", "本数/ほんすう", "生える/はえる", "生やす/はやす",
                    "医学書/いがくしょ", "処方/しょほう", "脂/あぶら", "勧める/すすめる", "一度に/いちどに",
                    "理屈/りくつ", "薄毛/うすげ", "隣/となり", "首や頭/くびやあたま", "行われた/おこなわれた", "上向きました/うわむきました",
                    "止まり/どまり", "効能/こうのう", "贈られた/おくられた"]
# 送る文字の置きかえ(朝ごはんの回の決まり:順位はカタカナ「ダイサンイ」、年号はカタカナ、一日=いちにち)
base.SCENE_FIX = [("", [
    ("第7位", "ダイナナイ"), ("第6位", "ダイロクイ"), ("第5位", "ダイゴイ"), ("第4位", "ダイヨンイ"),
    ("第3位", "ダイサンイ"), ("第2位", "ダイニイ"), ("第1位", "ダイイチイ"),
    ("約3500年前", "やくサンゼンゴヒャクネンまえ"), ("3500年前", "サンゼンゴヒャクネンまえ"), ("3500年かけて", "サンゼンゴヒャクネンかけて"), ("2000年以上前", "ニセンネンいじょうまえ"), ("2000年たって", "ニセンネンたって"),
    ("2017年", "ニセンジュウナナネン"), ("1998年", "センキュウヒャクキュウジュウハチネン"), ("2020年", "ニセンニジュウネン"),
    ("2026年", "ニセンニジュウロクネン"),
    ("50本から100本", "ごじゅっぽんからひゃっぽん"), ("1日4分", "いちにち、よんぷん"), ("1日に", "いちにちに"),
    ("24週間", "にじゅうよんしゅうかん"), ("1500人", "せんごひゃくにん"), ("60人", "ろくじゅうにん"),
    ("27人", "にじゅうななにん"), ("9人", "きゅうにん"), ("6種類", "ろくしゅるい"),
    ("行ってもよい", "おこなってもよい"), ("行うよう", "おこなうよう"),
    ("その1", "そのいち"), ("その2", "そのに"), ("その3", "そのさん"),
    ("上のA、", "上のエー、"), ("Bには", "ビーには"), ("C1の", "シーワンの"),
])]

# 動画だけの見た目:黄色の背景(第1位)では、ツッコミのテープを紺にする
base.VIDEO_CSS += "section.hot .bubble{background:linear-gradient(180deg,#2C3347,#1E2333)}"

# 判定ハンコ:大きく浮いた所から押す(ドン)
base.DUR["stamp"] = 0.3
base.NODE_SHOT = base.NODE_SHOT.replace(
    "else if (e.k === 'show')",
    "else if (e.k === 'stamp') { el.style.opacity = t < e.t ? 0 : 1;"
    " el.style.transform = `rotate(${e.rot === undefined ? -12 : e.rot}deg) scale(${1.9 - 0.9 * ease(p)})`; }\n"
    "    else if (e.k === 'show')", 1)
_bank = base.sfx_bank


def sfx_bank(R):
    import numpy as np
    bank = _bank(R)
    n = int(0.35 * R)
    t = np.arange(n) / R
    thud = np.sin(2 * np.pi * np.cumsum(np.linspace(150, 60, n)) / R) * np.exp(-t / 0.09) * 0.6
    rng = np.random.default_rng(3)
    k = 12
    hit = np.convolve(rng.normal(0, 1, n + k), np.ones(k) / k, "valid")[:n] * np.exp(-t / 0.02) * 0.5
    bank["don"] = (thud + hit).astype("float32")
    return bank


base.sfx_bank = sfx_bank
base.SFX_OF["stamp"] = [("don", 0.22)]

P = lambda i: ("rise", f".rtext > p:nth-of-type({i})")  # noqa: E731
CARD = base.CARD
SIDE, SRC, STAMP, TAPE = ("rise", ".rside"), ("show", ".rtext > .src"), ("stamp", ".stamp"), ("tape", ".bubble")
LAD = [("rise", ".ladder", None), ("pop", ".step.now", None)]

base.EVENTS = {
    "cover": [("rise", "section > p:nth-child(3)", "髪の毛のために"), ("rise", "section > p:nth-child(4)", "思わずツッコミ"),
              ("rise", ".ladder", "第7位から")],
    "rules": [(*CARD(1), "「ツッコミたさ」と"), (*CARD(2), "そして人類が"), (*CARD(3), "研究で否定"),
              (*STAMP, "「判定不要」のハンコ"), ("rise", "section > div[style] .note", "ただし第1位")],
    "rank7": [*LAD, (*SIDE, "第7位は"), (*P(1), "髪に栄養"), (*P(2), "理屈は"), (*STAMP, "無理は禁物"), (*TAPE, "のぼったのは")],
    "rank6": [*LAD, (*SIDE, "第6位は"), (*P(1), "頭皮に刺激"), (*P(2), "ちなみに"), (*SRC, None),
              (*STAMP, "たたく話とは"), (*TAPE, "目をさましたのは、毛根より")],
    "rank5": [*LAD, (*SIDE, "第5位は"), (*P(1), "黒くて"), (*P(2), "海藻は"), (*STAMP, "でも、食べたら"), (*TAPE, "選んだ理由")],
    "rank4": [*LAD, (*SIDE, "第4位は"), (*P(1), "「医学の父」"), (*P(2), "ただしヒポクラテス"), (*SRC, None),
              (*STAMP, "男性ホルモン"), (*TAPE, "薬はハズレ")],
    "rank3": [*LAD, (*SIDE, "第3位は"), (*P(1), "約3500年前"), ("rise", ".chips", "ライオン、カバ"), (*P(2), "同じ医学書"),
              (*SRC, None), (*STAMP, "髪が生えるより"), (*TAPE, "材料を集める")],
    "rank2": [*LAD, (*SIDE, "第2位は"), (*P(1), "歴史家"), (*P(2), "そして、贈られた"), (*P(3), "じつは2017年"), (*SRC, None),
              (*STAMP, "かつらの着用は"), (*TAPE, "2000年たって")],
    "rank1": [("stamp", "h1", "「シャンプー」です"), ("rise", "section > p:nth-child(3)", "毎日、世界中"),
              (*CARD(1), "洗うほど抜けるのか"), (*CARD(2), "育毛シャンプーで生える"), (*CARD(3), "薬入りのシャンプー"),
              (*TAPE, "ここからは")],
    "sh1": [(*SIDE, "まず、髪は"), (*P(1), "シャンプーのときに"), (*P(2), "中国で行われた"), (*P(3), "ただし、研究費"), (*SRC, None),
            (*STAMP, "それでも判定は"), (*TAPE, "シャンプーは、抜け毛の現場")],
    "sh2": [(*SIDE, "伝説その2"), (*P(1), "日本のルールでは"), (*P(2), "薬用シャンプーも"), (*P(3), "そもそも"), (*SRC, None),
            (*STAMP, "判定、"), (*TAPE, "生やす係")],
    "sh3": [(*P(1), "例外候補"), (*SIDE, "ケトコナゾール入り"), (*P(2), "1998年の"), (*P(3), "日本皮膚科学会の"), (*SRC, None),
            (*STAMP, "根拠は弱め"), (*TAPE, "いちばん効きそう")],
    "sh4": [(*CARD(1), "いちばん上のA"), (*CARD(2), "Bには"), (*CARD(3), "C1の"), ("rise", ".note", "ふつうのシャンプーは"),
            ("show", "section > p.src", None)],
    "verdict": [(*CARD(1), "毎日洗っても"), (*CARD(2), "育毛という"), (*CARD(3), "薄毛が気になったら"), ("pop", ".note", "動物の脂から")],
    "outro": [("rise", ".chips", "というわけで"), ("rise", "h1", "人類は、髪のために"), ("rise", "section > p:nth-child(4)", "今日の判定"),
              ("rise", ".note", "チャンネル登録")],
}
# 第1位の「シャンプー」はハンコと同じ動きで、まっすぐ押す
_timeline = base.timeline


def timeline(sid, narr, vlen):
    ev, dur = _timeline(sid, narr, vlen)
    for e in ev:
        if e["k"] == "stamp" and e["sel"] == "h1":
            e["rot"], e["d"] = 0, 0.35
    return ev, dur


base.timeline = timeline


def main():
    os.makedirs(base.OUT, exist_ok=True)
    base.main()
    if "--text" not in sys.argv:
        src = os.path.join(base.OUT, "asagohan_slides.mp4")
        dst = os.path.join(base.OUT, "usuge_slides.mp4")
        os.replace(src, dst)
        print("→", dst)


if __name__ == "__main__":
    sys.exit(main())
