"""サウナと妊活の関係：研究カードのデータ(EVENTS)と、この回のピクトグラム(新常識クロニクル)。

物語版の動画は scripts/sauna_story.py で作る(このファイルはデータと絵だけ)。
  .venv/bin/python scripts/sauna_war.py   -> output/sauna_war/*.png(全13枚のカードを確認用に書き出す)

味方派(オレンジ)=「サウナは妊活の味方/入っても問題ない」/敵派(青)=「妊活中・妊娠中は避けるべき」。
画面の派の名前は motion.LABELS で「味方派」「敵派」にする(sauna_story.py で設定)。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import BAD, GOOD, INK, LW, PANEL, SUB, WHITE, arrow, heart, line, text  # noqa: E402
import coffee_war as cw  # noqa: E402
from coffee_war import big, crowd, label, papers, thermo  # noqa: E402
from wine_war import flag_it  # noqa: E402
from steps_war import flag_au, flag_h3, person  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "sauna_war")
PINK = (250, 214, 226)
WATER = (150, 200, 240)
RED = (220, 50, 50)


# ---------- 旗 ----------
def _frame(d, cx, cy, s):
    d.rounded_rectangle([cx - s * 0.6, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4], radius=8, outline=INK, width=6)


def flag_fi(d, cx, cy, s):
    """フィンランド(白地に青い十字)。"""
    x0, y0, x1, y1 = cx - s * 0.6, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4
    d.rectangle([x0, y0, x1, y1], fill=WHITE)
    blue = (20, 60, 150)
    d.rectangle([x0 + s * 0.34, y0, x0 + s * 0.52, y1], fill=blue)
    d.rectangle([x0, cy - s * 0.09, x1, cy + s * 0.09], fill=blue)
    _frame(d, cx, cy, s)


def flag_th(d, cx, cy, s):
    """タイ(赤・白・青・白・赤の横じま)。"""
    x0, y0, x1, y1 = cx - s * 0.6, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4
    h = (y1 - y0) / 6
    for i, c in enumerate([RED, WHITE, (30, 50, 120), (30, 50, 120), WHITE, RED]):
        d.rectangle([x0, y0 + h * i, x1, y0 + h * (i + 1)], fill=c)
    _frame(d, cx, cy, s)


def flag_us(d, cx, cy, s):
    """アメリカ(赤白のしま+左上の青。星は白い点)。"""
    x0, y0, x1, y1 = cx - s * 0.6, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4
    h = (y1 - y0) / 7
    for i in range(7):
        d.rectangle([x0, y0 + h * i, x1, y0 + h * (i + 1)], fill=RED if i % 2 == 0 else WHITE)
    d.rectangle([x0, y0, x0 + s * 0.5, y0 + h * 4], fill=(30, 50, 120))
    for r in range(3):
        for c in range(4):
            x, y = x0 + s * (0.08 + c * 0.11), y0 + h * (0.6 + r * 1.2)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=WHITE)
    _frame(d, cx, cy, s)


def flag_ca(d, cx, cy, s):
    """カナダ(赤・白・赤の縦+まん中に赤い葉の形)。"""
    x0, y0, x1, y1 = cx - s * 0.6, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4
    d.rectangle([x0, y0, x1, y1], fill=WHITE)
    d.rectangle([x0, y0, x0 + s * 0.3, y1], fill=RED)
    d.rectangle([x1 - s * 0.3, y0, x1, y1], fill=RED)
    r = s * 0.17
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=RED)
    d.rectangle([cx - 3, cy + r * 0.3, cx + 3, cy + r * 1.1], fill=RED)
    _frame(d, cx, cy, s)


def flag_uk(d, cx, cy, s):
    """イギリス(青地に白と赤の十字・ななめ十字)。"""
    x0, y0, x1, y1 = cx - s * 0.6, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4
    d.rectangle([x0, y0, x1, y1], fill=(20, 40, 120))
    for a, b in (((x0, y0), (x1, y1)), ((x0, y1), (x1, y0))):
        d.line([a, b], fill=WHITE, width=int(s * 0.12))
        d.line([a, b], fill=RED, width=int(s * 0.04))
    d.rectangle([cx - s * 0.1, y0, cx + s * 0.1, y1], fill=WHITE)
    d.rectangle([x0, cy - s * 0.1, x1, cy + s * 0.1], fill=WHITE)
    d.rectangle([cx - s * 0.05, y0, cx + s * 0.05, y1], fill=RED)
    d.rectangle([x0, cy - s * 0.05, x1, cy + s * 0.05], fill=RED)
    _frame(d, cx, cy, s)


# ---------- 絵 ----------
def sauna(d, cx, cy, s):
    """サウナ(木の小屋・温度計・湯気)。魅力度の回の次回予告と同じ絵。"""
    wood, dark = (196, 140, 90), (150, 100, 60)
    d.rounded_rectangle([cx - s * 0.5, cy - s * 0.25, cx + s * 0.3, cy + s * 0.35], radius=16, fill=wood, outline=INK, width=9)
    d.polygon([(cx - s * 0.6, cy - s * 0.22), (cx - s * 0.1, cy - s * 0.55), (cx + s * 0.4, cy - s * 0.22)], fill=dark, outline=INK,
              width=9)
    for k in range(1, 4):
        y = cy - s * 0.25 + k * s * 0.15
        d.line([(cx - s * 0.5, y), (cx + s * 0.3, y)], fill=dark, width=5)
    d.rounded_rectangle([cx - s * 0.14, cy - s * 0.05, cx + s * 0.02, cy + s * 0.35], radius=8, fill=dark, outline=INK, width=6)
    thermo(d, cx + s * 0.48, cy - s * 0.4, s * 0.7, level=0.85)
    for dx in (-0.35, -0.15, 0.05):
        x = cx + dx * s
        pts = [(x + math.sin(i / 6 * math.pi * 2) * s * 0.03, cy - s * 0.6 - i * s * 0.04) for i in range(7)]
        d.line(pts, fill=WHITE, width=7, joint="curve")


def sperm(d, cx, cy, s, fill=(214, 228, 250), wiggle=0.0):
    """精子(頭+波打つしっぽ)。左向きに泳ぐ。"""
    pts = [(cx + s * 0.18 + i * s * 0.05, cy + math.sin(i * 0.9 + wiggle) * s * 0.08) for i in range(14)]
    d.line(pts, fill=INK, width=max(4, int(s * 0.05)), joint="curve")
    d.ellipse([cx - s * 0.25, cy - s * 0.15, cx + s * 0.2, cy + s * 0.15], fill=fill, outline=INK, width=LW)


def sperm_group(d, cx, cy, s, n=3, fill=(214, 228, 250)):
    for i in range(n):
        sperm(d, cx + (i % 2) * s * 0.3, cy + (i - (n - 1) / 2) * s * 0.42, s * 0.8, fill=fill, wiggle=i)


def pregnant(d, cx, top, h, fill=PINK):
    """妊婦(人の形+おなかのふくらみ)。"""
    person(d, cx, top, h, fill=fill)
    r = h * 0.14
    by = top + h * 0.47
    d.ellipse([cx - r * 0.2, by - r, cx + r * 1.6, by + r], fill=fill, outline=INK, width=LW)
    d.rectangle([cx - r * 0.1, by - r + LW, cx + r * 0.5, by + r - LW], fill=fill)


def tub(d, cx, cy, s):
    """熱い湯船(浴槽+お湯+湯気)。"""
    d.rounded_rectangle([cx - s * 0.5, cy - s * 0.1, cx + s * 0.5, cy + s * 0.3], radius=s * 0.12, fill=WHITE, outline=INK, width=LW)
    d.rectangle([cx - s * 0.45, cy - s * 0.06, cx + s * 0.45, cy + s * 0.02], fill=WATER)
    for k in range(2):
        x = cx - s * 0.35 + k * s * 0.55
        line(d, [(x, cy + s * 0.3), (x - s * 0.04, cy + s * 0.4)], INK, LW)
    for dx in (-0.25, 0.0, 0.25):
        x = cx + dx * s
        pts = [(x + math.sin(i / 6 * math.pi * 2) * s * 0.03, cy - s * 0.15 - i * s * 0.05) for i in range(6)]
        d.line(pts, fill=RED, width=7, joint="curve")


def baby_heart(d, cx, cy, s):
    """おなかの赤ちゃんの心拍(ハート+波)。"""
    heart(d, cx, cy, s * 0.5, fill=PINK)
    cw.ecg(d, cx + s * 0.35, cy, s * 0.8, color=GOOD)


def gikkuri(d, cx, top, h):
    """ぎっくり腰(人+腰のあたりに赤いギザギザ)。次回予告で使う。"""
    person(d, cx, top, h, fill=(214, 228, 250))
    x, y = cx + h * 0.2, top + h * 0.55
    pts = [(x, y), (x + h * 0.08, y - h * 0.06), (x + h * 0.1, y + h * 0.02), (x + h * 0.2, y - h * 0.04)]
    line(d, pts, RED, LW + 2)
    line(d, [(x, y + h * 0.08), (x + h * 0.09, y + h * 0.03), (x + h * 0.12, y + h * 0.1), (x + h * 0.21, y + h * 0.05)], RED, LW + 2)


# ---------- 各研究のピクトグラム(カードの中、x 150〜1080 / y 580〜800) ----------
def p01(d):
    flag_fi(d, 220, 690, 130)
    pregnant(d, 420, 590, 210)
    sauna(d, 640, 720, 190)
    big(d, (790, 650), "98.5%が", INK, 48, "lm")
    big(d, (790, 735), "サウナ", GOOD, 58, "lm")


def p02(d):
    flag_au(d, 220, 690, 130)
    sauna(d, 420, 720, 180)
    arrow(d, 540, 620, 690)
    sperm_group(d, 700, 690, 110)
    big(d, (820, 650), "精子が減る", BAD, 48, "lm")
    big(d, (820, 735), "5週間で戻る", INK, 40, "lm")


def p03(d):
    flag_fi(d, 220, 690, 130)
    papers(d, 340, 600, 170)
    big(d, (560, 650), "健康な妊婦は", INK, 44, "lm")
    big(d, (560, 735), "サウナOK", GOOD, 60, "lm")


def p04(d):
    flag_fi(d, 220, 690, 130)
    pregnant(d, 400, 590, 210)
    baby_heart(d, 600, 690, 150)
    big(d, (790, 650), "70度・20分", INK, 44, "lm")
    big(d, (790, 735), "害なし", GOOD, 60, "lm")


def p05(d):
    flag_us(d, 220, 690, 130)
    tub(d, 430, 700, 220)
    big(d, (600, 650), "熱い湯船 2.8倍", BAD, 50, "lm")
    big(d, (600, 735), "サウナは差なし", INK, 44, "lm")


def p06(d):
    flag_th(d, 220, 690, 130)
    sauna(d, 420, 720, 180)
    arrow(d, 540, 620, 690)
    sperm(d, 720, 690, 130)
    big(d, (840, 650), "泳ぐ速さ↓", BAD, 46, "lm")
    big(d, (840, 735), "1週間で回復", INK, 38, "lm")


def p07(d):
    flag_us(d, 220, 690, 130)
    tub(d, 430, 700, 220)
    big(d, (600, 650), "流産 約2倍", BAD, 54, "lm")
    big(d, (600, 735), "根拠が弱いとの声も", INK, 38, "lm")


def p08(d):
    flag_ca(d, 220, 690, 130)
    papers(d, 340, 600, 170)
    thermo(d, 600, 600, 200, level=0.85)
    big(d, (700, 650), "高い体温で", INK, 44, "lm")
    big(d, (700, 735), "約1.9倍", BAD, 60, "lm")


def p09(d):
    flag_us(d, 220, 690, 130)
    tub(d, 420, 700, 200)
    cw.cross(d, 420, 690, 70)
    arrow(d, 540, 620, 690)
    sperm_group(d, 700, 690, 110, fill=PINK)
    big(d, (820, 650), "動く精子", INK, 44, "lm")
    big(d, (820, 735), "約5倍", BAD, 60, "lm")


def p10(d):
    flag_it(d, 220, 690, 130)
    sauna(d, 420, 720, 180)
    sperm_group(d, 620, 690, 110)
    big(d, (760, 650), "数も動きも↓", BAD, 46, "lm")
    big(d, (760, 735), "半年で元どおり", INK, 40, "lm")


def p11(d):
    flag_au(d, 220, 690, 130)
    pregnant(d, 400, 590, 210)
    thermo(d, 560, 600, 200, level=0.55, color=GOOD)
    big(d, (660, 650), "20分まで", INK, 44, "lm")
    big(d, (660, 735), "39度こえず", GOOD, 60, "lm")


def p12(d):
    flag_us(d, 200, 650, 100)
    flag_ca(d, 200, 750, 100)
    crowd(d, 300, 610, 3, 2, 90, fill=PINK)
    big(d, (600, 650), "男性のサウナ", INK, 44, "lm")
    big(d, (600, 735), "ほぼ関係なし", GOOD, 58, "lm")


def p13(d):
    flag_uk(d, 220, 690, 130)
    label(d, 310, 630, 200, 120, "NHS", (200, 226, 250))
    big(d, (560, 650), "熱くなりすぎに注意", INK, 44, "lm")
    big(d, (560, 735), "避けることも考えて", BAD, 50, "lm")


G, B = "g", "b"
# (年, 国, 種類, 見出し[(文字, 色)], データ, 絵, 前, 後, 速報の見出し, 出典)
EVENTS = [
    ("1982", "フィンランド", "聞き取り調査", [[("妊婦の", INK), ("98.5%", G), ("が", INK)], [("サウナ", G), ("でも差なし", G)]],
     [("対象", "生まれつきの病気の登録"), ("比べた", "病気のない子の母"), ("結果", "習慣に差なし")], p01, 50, 53,
     "フィンランド「妊婦のサウナ、病気との差なし」", "出典：Saxén et al., Teratology 1982"),
    ("1984", "オーストラリア", "少人数の実験", [[("サウナ1回", INK), ("で", INK)], [("精子の数が", INK), ("減る", B)]],
     [("条件", "85度・20分・1回"), ("減った", "1週間のうち"), ("戻るまで", "5週間")], p02, 53, 50,
     "サウナ1回で「精子が減る」", "出典：Brown-Woodman et al., Archives of Andrology 1984"),
    ("1988", "フィンランド", "研究のまとめ", [[("健康な妊婦は", INK)], [("サウナ", G), ("に入ってよい", G)]],
     [("まとめた所", "トゥルク大学"), ("妊婦", "熱にうまく耐える"), ("赤ちゃん", "健康なら大丈夫")], p03, 50, 60,
     "研究のまとめ「健康な妊婦はサウナOK」", "出典：Vähä-Eskeli & Erkkola, Annals of Clinical Research 1988"),
    ("1991", "フィンランド", "23人の観察", [[("出産間近でも", INK)], [("70度・20分", INK), ("害なし", G)]],
     [("対象", "妊娠36〜37週の23人"), ("赤ちゃんの心拍", "少し速くなる"), ("おなかの張り", "起きない")], p04, 60, 63,
     "出産間近の妊婦「70度・20分で害なし」", "出典：Vähä-Eskeli & Erkkola, Eur J Obstet Gynecol Reprod Biol 1991"),
    ("1992", "アメリカ", "約2万3千人の調査", [[("熱い湯船", B), ("で", INK)], [("神経管の病気", INK), ("2.8倍", B)]],
     [("対象", "妊婦 約2万3千人"), ("サウナ", "1.8倍・差ははっきりせず"), ("時期", "妊娠のはじめ")], p05, 63, 57,
     "妊娠のはじめの熱い湯船「リスク2.8倍」", "出典：Milunsky et al., JAMA 1992"),
    ("1998", "タイ", "少人数の実験", [[("サウナ2週間", INK), ("で", INK)], [("精子の泳ぐ速さ", INK), ("↓", B)]],
     [("期間", "2週間"), ("数・運動率", "差なし"), ("やめると", "1週間で回復")], p06, 57, 54,
     "タイ「サウナで精子の泳ぐ速さが落ちる」", "出典：Saikhun et al., International Journal of Andrology 1998"),
    ("2003", "アメリカ", "約1千人の追跡調査", [[("熱い湯船", B), ("で", INK)], [("流産リスク", INK), ("約2倍", B)]],
     [("対象", "妊婦 約1千人"), ("時期", "妊娠したあと"), ("注意", "根拠が弱いとの論評")], p07, 54, 51,
     "熱い湯船「流産リスク約2倍」", "出典：Li et al., American Journal of Epidemiology 2003"),
    ("2005", "カナダ", "研究のまとめ", [[("妊娠初期の", INK), ("高い体温", B)], [("神経管の病気", INK), ("約1.9倍", B)]],
     [("まとめた数", "15の研究"), ("リスク", "約1.9倍"), ("結論", "高体温は要注意")], p08, 51, 41,
     "15の研究「妊娠初期の高体温でリスク1.9倍」", "出典：Moretti et al., Epidemiology 2005"),
    ("2007", "アメリカ", "11人の記録", [[("熱い湯船をやめたら", INK)], [("動く精子", INK), ("約5倍", B)]],
     [("対象", "不妊の男性11人"), ("よくなった人", "5人"), ("増え方", "平均 約5倍")], p09, 41, 38,
     "湯船をやめたら「動く精子が約5倍」", "出典：Shefi et al., International Brazilian Journal of Urology 2007"),
    ("2013", "イタリア", "10人の実験", [[("精子の", INK), ("数も動きも↓", B)], [("やめれば", INK), ("半年で回復", G)]],
     [("対象", "健康な男性10人"), ("条件", "80〜90度・15分・週2回"), ("期間", "3か月")], p10, 38, 35,
     "パドヴァ大学「サウナで精子減少、半年で回復」", "出典：Garolla et al., Human Reproduction 2013"),
    ("2019", "オーストラリア", "研究のまとめ", [[("サウナ20分まで", INK)], [("体温", INK), ("39度をこえず", G)]],
     [("まとめた数", "12の研究・347人"), ("サウナ", "70度・20分まで"), ("お湯", "40度・20分まで")], p11, 35, 45,
     "12の研究「短時間なら体温は安全な範囲」", "出典：Ravanelli et al., British Journal of Sports Medicine 2019"),
    ("2022", "アメリカ・カナダ", "約3千組の追跡調査", [[("男性のサウナ", INK)], [("妊娠のしやすさと", INK), ("関係うすい", G)]],
     [("対象", "カップル 約3千組"), ("サウナ", "ほぼ関係なし"), ("熱の習慣が重なる", "妊娠しにくい傾向")], p12, 45, 51,
     "約3千組「男性のサウナと妊娠のしやすさ、ほぼ関係なし」", "出典：McKinnon et al., Andrology 2022(PRESTO)"),
    ("現在", "イギリス", "国の案内", [[("妊娠中のサウナは", INK)], [("避けることも", B), ("考えて", B)]],
     [("出した所", "NHS(国民保健サービス)"), ("理由", "熱くなりすぎ・脱水・失神"), ("研究", "少ない")], p13, 51, 36,
     "NHS「妊娠中は避けることも考えて」", "出典：NHS「Is it safe to use a sauna or Jacuzzi if I am pregnant?」"),
]


def main():
    from motion import Card, LABELS
    LABELS[:] = ["味方派", "敵派"]
    os.makedirs(OUT, exist_ok=True)
    for i, e in enumerate(EVENTS, 1):
        year, country, kind, title, facts, picto, before, after, headline, source = e
        rows = [[(s, cw.color_of(c)) for s, c in row] for row in title]
        diff = after - before
        c = Card(year, country, kind, rows, facts, picto, before, after, f"{LABELS[0] if diff > 0 else LABELS[1]} +{abs(diff)}議席", source)
        c.frame(Card.ANIM_END + 1).save(os.path.join(OUT, f"{i:02d}.png"))
    print(OUT)


if __name__ == "__main__":
    main()
