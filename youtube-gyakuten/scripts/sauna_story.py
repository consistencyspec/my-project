"""サウナと妊活の関係 物語版：主な研究を物語にして、研究カードと議席でつなぐ(新常識クロニクル)。

  .venv/bin/python scripts/sauna_story.py           -> output/sauna_story/sauna_story_draft.mp4(ナレーションつき)
  .venv/bin/python scripts/sauna_story.py --script  -> content/sauna_ninkatsu_story.md(台本)だけ作り直す
  .venv/bin/python scripts/sauna_story.py --voice   -> 声と台本だけ(映像は作らない)

一日1万歩の回(steps_story.py)と同じ型。味方派(オレンジ)=サウナは妊活の味方/入っても問題ない、敵派(青)=妊活中・妊娠中は避けるべき。
読み方:年号の年=ネン(4で終わる年はヨネン)、数字のあとの人=漢数字+にん、「約」のあとに少しの間、派=「は」(辞書)。
声は voice_check で読み間違い・余計な音(笑い声など)・極端に遅い声を調べ、あれば作り直す。
"""
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frames import BAD, GOOD, INK, SUB, TRIM, W, WHITE, arrow, font, panel, stage, text  # noqa: E402
from motion import Card, blank, out_back, parliament_frame, seg  # noqa: E402
import coffee_war as cw  # noqa: E402
import coffee_story as cs  # noqa: E402
from coffee_story import WithAudio, chapter_start_frame, chip, magnifier, story_frames, words, year_tag  # noqa: E402
import sauna_war as sw  # noqa: E402
from sauna_war import (flag_au, flag_fi, flag_it, flag_us, gikkuri, papers, pregnant, sauna, sperm, sperm_group,  # noqa: E402
                       thermo, tub, PINK)
from thumbnail import EPISODES, series_card  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "sauna_story")
SCRIPT_MD = os.path.join(HERE, "..", "content", "sauna_ninkatsu_story.md")
EVENTS = sw.EVENTS
EPISODE = "sauna_ninkatsu"
import narrate  # noqa: E402
import motion  # noqa: E402
import voice_check  # noqa: E402

motion.LABELS[:] = ["味方派", "敵派"]
narrate.MM_DICT += ["味方派/みかたは", "敵派/てきは", "妊活/にんかつ", "妊婦/にんぷ", "神経管/しんけいかん", "精巣/せいそう",
                    "精子/せいし", "流産/りゅうざん", "湯船/ゆぶね", "背骨/せぼね", "脱水/だっすい", "国民保健サービス/こくみんほけんサービス",
                    "トゥルク大学/トゥルクだいがく", "パドヴァ大学/パドヴァだいがく", "安心材料/あんしんざいりょう", "心拍/しんぱく",
                    "不妊/ふにん", "生まれつき/うまれつき", "出産間近/しゅっさんまぢか", "ぎっくり腰/ぎっくりごし", "処置/しょち",
                    "安静/あんせい", "観察研究/かんさつけんきゅう", "発熱/はつねつ", "当選確実/とうせんかくじつ", "決着/けっちゃく"]
narrate.NUM_STYLE = "dict"           # 数字・議席は数字のまま送る(1万歩の回と同じ)
narrate.ICHINICHI_PAUSE = 0.03
narrate.PAUSE_SHORT = 0
narrate.PAUSE_QUOTE_HA = 0
# 数字+単位の読み方(小数・度・分・回など)。長いものから先に置く
narrate.TEXT_READ += [("98.5%", "きゅうじゅうはってんごパーセント"), ("2.8倍", "にてんはちばい"), ("1.8倍", "いってんはちばい"),
                      ("1.9倍", "いってんきゅうばい"), ("2倍", "にばい"), ("5倍", "ごばい"),
                      ("80度から90度", "はちじゅうどから、きゅうじゅうど"), ("2〜3度", "にさんど"), ("39度", "さんじゅうくど"),
                      ("85度", "はちじゅうごど"), ("70度", "ななじゅうど"), ("40度", "よんじゅうど"), ("3度", "さんど"),
                      ("20分", "にじゅっぷん"), ("15分", "じゅうごふん"), ("週2回", "しゅうにかい"), ("1回", "いっかい"),
                      ("3か月", "さんかげつ"), ("5週間", "ごしゅうかん"), ("2週間", "にしゅうかん"), ("1週間", "いっしゅうかん"),
                      ("8割", "はちわり"), ("1年", "いちねん"), ("40年分", "よんじゅうねんぶん"), ("2年後", "にねんご"),
                      ("3千組", "さんぜんくみ"), ("15の研究", "じゅうごのけんきゅう"), ("12の研究", "じゅうにのけんきゅう"),
                      ("下が", "さが")]

KANJI = "〇一二三四五六七八九"
YAKU_GAP = "<#0.05#>"


def kata(t):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in t)


def year_voice(y):
    """1982 → センキュウヒャク、ハチジュウニネン/2013 → ニセンジュウサンネン(4で終わる年はヨネン)。"""
    y = int(y)
    head = "にせん" if y // 1000 == 2 else "せんきゅうひゃく"
    rest = y % 1000 if y // 1000 == 2 else y % 100
    r = narrate.kana(rest)
    r = (r[:-2] + "よ") if rest % 10 == 4 else r
    sep = "" if y // 1000 == 2 else "、"
    return kata(head) + (sep + kata(r) if rest else "") + "ネン"


def kanji_big(n):
    man, rest = divmod(n, 10000)
    return ((narrate.kanji_num(man) or "") + "万" if man else "") + (narrate.kanji_num(rest) if rest else "")


def voice_text(narr):
    t = re.sub(r"(\d{4})年", lambda m: year_voice(m.group(1)), narr)
    t = re.sub(r"([\d,]+万?(?:\d+千)?)人", lambda m: kanji_big(narrate.jp_number(m.group(1))) + "にん", t)
    t = re.sub(r"約(?=[\dァ-ヶ一二三四五六七八九十百千万])", "約" + YAKU_GAP, t)
    return t


_voice_for = cs.voice_for


def _sauna_voice_for(i, narr, cache, emotion=None, fresh=False):
    # 「逆転です」の場面は落ち着いた声。笑い・はしゃいだ声は使わない
    return _voice_for(i, voice_text(narr), cache, emotion=emotion or ("calm" if "逆転" in narr else None), fresh=fresh)


cs.voice_for = _sauna_voice_for
cs.STEP_COLORS.update({"どうやって？": BAD, "なぜ調べた？": INK, "結果": GOOD})


def E(f):
    return f


# ---------- 場面 ----------
SCENES = [
    ("hook", "妊活中の男性の8割が、この1年でサウナに行っていた。そんな調査があります。ととのう、と人気のサウナ。でもその熱、妊活にとって、味方なのでしょうか。それとも、敵なのでしょうか。"),
    ("title", "40年分の研究を、データで判定します。新常識クロニクル、今日のテーマは「サウナと妊活の関係」です。"),
    ("rules_intro", "見方はかんたん。研究の歴史を選挙に見立てます。議席は100。オレンジが味方派で、サウナは妊活の味方、または入っても問題ない、という考え。青が敵派で、妊活中は避けるべき、という考えです。スタートは50対50です。"),
    ("rules", "研究が出るたびに、勝った側に議席が移ります。国などの公式な案内は15議席、たくさんの研究のまとめは10議席、数千人以上の調査は6議席、人数が少ないなど条件が限られた結果は3議席です。",
     ["公式な案内", "まとめ", "数千人", "条件が限られた"]),
    ("chapter_start", "それでは、行ってみましょう！第1話。物語は、サウナの国、フィンランドから始まります。", "第1話", "サウナの国の妊婦たち"),

    # 第1話 サウナの国の妊婦たち
    ("story", 1, "なぜ調べた？", "1970年代 アメリカで「妊娠のはじめの高い体温は、赤ちゃんの病気につながるかも」という心配",
     [E(lambda d: year_tag(d, 420, 360, "1970年代")), E(lambda d: thermo(d, 470, 430, 330, level=0.9)),
      E(lambda d: arrow(d, 620, 710, 600)), E(lambda d: pregnant(d, 900, 400, 340)),
      E(lambda d: words(d, 1450, 540, "熱くなりすぎると", 64)), E(lambda d: words(d, 1450, 670, "赤ちゃんに影響？", 84, BAD))],
     "1970年代、アメリカで、ある心配が広がります。妊娠のはじめに体が熱くなりすぎると、赤ちゃんの脳や背骨のもとになる、神経管がうまく閉じない病気につながるかもしれない。では、妊娠中もサウナに入る国は、どうなっているのか。"),
    ("story", 1, "どうやって？", "1982年 フィンランド。生まれつきの病気がある赤ちゃんのお母さんと、ない赤ちゃんのお母さんに、妊娠中のサウナの習慣を聞いた",
     [E(lambda d: year_tag(d, 420, 360, "1982年")), E(lambda d: flag_fi(d, 420, 560, 220)),
      E(lambda d: pregnant(d, 760, 400, 340)), E(lambda d: sauna(d, 1080, 620, 340)),
      E(lambda d: words(d, 1580, 540, "妊娠中のサウナ", 64)), E(lambda d: words(d, 1580, 670, "習慣を聞いた", 84))],
     "1982年、フィンランドの研究者たちが調べます。生まれつきの病気がある赤ちゃんの登録を使い、お母さんたちと、病気のない赤ちゃんのお母さんたちに、妊娠中のサウナの習慣を聞きました。"),
    ("story", 1, "結果", "妊婦の98.5%がサウナに通っていた。それでも、サウナの習慣に差はなかった",
     [E(lambda d: sauna(d, 500, 620, 380)),
      E(lambda d: words(d, 1250, 470, "妊婦の", 64)), E(lambda d: words(d, 1250, 600, "98.5%がサウナ", 110, GOOD)),
      E(lambda d: words(d, 1250, 740, "それでも差なし", 80, GOOD))],
     "すると、妊婦のなんと98.5%が、ふだんからサウナに入っていました。それでも、病気のある赤ちゃんのお母さんと、ない赤ちゃんのお母さんで、サウナの習慣に差はありません。しかもフィンランドは、この神経の病気が、世界でもとても少ない国でした。"),
    ("card", 1, "サウナの国の妊婦たちは、大丈夫だった。味方派がまず3議席。"),
    ("card", 2, "ところが2年後、オーストラリアから、男性側の気になる結果が出ます。85度のサウナに1回、20分入っただけで、1週間のうちに精子の数が減り、元に戻るまで5週間かかりました。敵派が3議席を取り返します。"),
    ("card", 3, "1988年、フィンランドのトゥルク大学の研究者が、それまでの研究をまとめます。健康な妊婦と、健康な赤ちゃんは、サウナの熱にうまく耐えられる。健康な妊婦なら、妊娠中ずっとサウナに入ってよい、と。味方派が10議席。"),
    ("card", 4, "1991年には、同じグループが、出産間近の妊婦23人で確かめます。70度のサウナに20分。赤ちゃんの心拍は少し速くなりましたが、おなかの張りは起きず、害は見られませんでした。味方派が3議席。"),
    ("seats", 4, "味方派が63議席、敵派が37議席。サウナの国のデータで、味方派がリードします。"),

    # 第2話 ほかの国でも同じ？
    ("story", 2, "なぜ調べた？", "フィンランドだけの結果？ もっと大きな数で確かめたい",
     [E(lambda d: flag_fi(d, 450, 560, 240)), E(lambda d: magnifier(d, 760, 580, 120)), E(lambda d: flag_us(d, 1060, 560, 240)),
      E(lambda d: words(d, 1500, 540, "ほかの国でも", 70)), E(lambda d: words(d, 1500, 670, "同じ？", 110))],
     "第2話。フィンランドのデータは安心材料でした。でも、ほかの国でも同じなのか。アメリカの研究者たちは、もっと大きな数で調べることにします。"),
    ("story", 2, "どうやって？", "1992年 アメリカ。妊婦 約2万3千人に、妊娠のはじめの熱い湯船・サウナ・発熱を聞いた",
     [E(lambda d: year_tag(d, 420, 360, "1992年")), E(lambda d: cw.crowd(d, 280, 430, 5, 2, 120, fill=PINK)),
      E(lambda d: words(d, 1360, 520, "妊婦 約2万3千人", 90)), E(lambda d: words(d, 1360, 650, "熱い湯船・サウナ・発熱", 56))],
     "1992年、アメリカの研究チームは、妊婦約2万3千人に、妊娠のはじめに、熱い湯船、サウナ、熱を出したことがあったかを聞き、生まれた赤ちゃんを調べました。"),
    ("story", 2, "結果", "熱い湯船は神経管の病気のリスクが約2.8倍。サウナは1.8倍だったが、はっきりした差とは言えなかった",
     [E(lambda d: tub(d, 470, 600, 380)), E(lambda d: words(d, 1300, 480, "熱い湯船", 72)),
      E(lambda d: words(d, 1300, 600, "約2.8倍", 130, BAD)), E(lambda d: words(d, 1300, 740, "サウナは差がはっきりせず", 56))],
     "すると、妊娠のはじめに熱い湯船に入った人は、神経管の病気のリスクが約2.8倍。サウナは1.8倍でしたが、人数が少なく、はっきりした差とは言えませんでした。"),
    ("card", 5, "それでも、体が熱くなりすぎることへの警告として、敵派が6議席を取ります。"),
    ("card", 6, "男性側では1998年、タイの研究者が、男性にサウナに2週間通ってもらいます。精子の泳ぐ速さが落ちましたが、サウナをやめると1週間で元に戻りました。敵派が3議席。"),
    ("card", 7, "2003年には、アメリカで、妊娠したあとにジャグジーなどの熱い湯船に入った人は、流産のリスクが約2倍、という報告も出ます。ただし、この結果には、ほかの研究者から、根拠が弱いという指摘もありました。敵派が3議席。"),
    ("card", 8, "そして2005年、カナダの研究者が、15の研究をまとめます。妊娠のはじめに体温が高くなった人は、神経管の病気のリスクが約1.9倍。体が熱くなりすぎること自体が、赤ちゃんに影響するかもしれない、という結論でした。敵派が10議席。"),
    ("seats", 8, "敵派が59議席、味方派が41議席。ついに逆転です。"),
    ("card", 9, "2007年、アメリカでは、熱い湯船の習慣がある不妊の男性に、湯船をやめてもらうと、11人中5人で、動く精子の数が、平均で約5倍に増えました。敵派が3議席。"),

    # 第3話 精子と熱
    ("story", 3, "なぜ調べた？", "精巣は体温より2〜3度低くないと、精子をうまく作れない",
     [E(lambda d: thermo(d, 470, 430, 330, level=0.5, color=(62, 120, 220))), E(lambda d: arrow(d, 620, 710, 600)),
      E(lambda d: sperm_group(d, 880, 600, 200)),
      E(lambda d: words(d, 1450, 540, "体温より", 70)), E(lambda d: words(d, 1450, 670, "2〜3度低く", 100, BAD))],
     "第3話。今度は、男性側です。精子を作る精巣は、体温より2〜3度低くないと、うまく働きません。だから体の外にあるんです。では、サウナの熱は、精子にどこまで影響するのか。"),
    ("story", 3, "どうやって？", "2013年 イタリア・パドヴァ大学。健康な男性10人が、80〜90度のサウナに週2回・15分、3か月",
     [E(lambda d: year_tag(d, 420, 360, "2013年")), E(lambda d: flag_it(d, 420, 560, 220)),
      E(lambda d: sauna(d, 820, 620, 340)),
      E(lambda d: words(d, 1420, 520, "健康な男性10人", 80)), E(lambda d: words(d, 1420, 650, "週2回・15分・3か月", 64))],
     "2013年、イタリアのパドヴァ大学が、きちんと確かめます。精子に問題のない健康な男性10人に、80度から90度のフィンランド式サウナに、週2回、1回15分、3か月通ってもらいました。"),
    ("story", 3, "結果", "精子の数も動きも、はっきり減った。でも、やめて半年で元どおり",
     [E(lambda d: sperm_group(d, 520, 600, 240)),
      E(lambda d: words(d, 1300, 500, "数も動きも↓", 110, BAD)), E(lambda d: words(d, 1300, 660, "やめて半年で元どおり", 72, GOOD))],
     "結果、精巣のまわりの温度は約3度上がり、精子の数も、動きも、はっきり減っていました。ただし、サウナをやめて半年たつと、すべて元どおりに戻っていたんです。"),
    ("card", 10, "サウナは精子を減らす。でも、やめれば戻る。敵派が3議席。"),

    # 第4話 20分なら大丈夫？
    ("story", 4, "なぜ調べた？", "サウナの熱で、妊婦の体温は本当に危ない温度まで上がるの？",
     [E(lambda d: pregnant(d, 520, 400, 340)), E(lambda d: thermo(d, 760, 430, 330, level=0.7)),
      E(lambda d: words(d, 1400, 540, "体温は本当に", 70)), E(lambda d: words(d, 1400, 670, "危ない温度まで？", 90, BAD))],
     "第4話。ここで、ある疑問が出てきます。危ないのは、体温が高くなりすぎること。では、サウナに入ると、妊婦の体温は、本当に危ない温度まで上がるのか。"),
    ("story", 4, "どうやって？", "2019年 オーストラリアの研究チーム。12の研究・妊婦347人の体温を集めた",
     [E(lambda d: year_tag(d, 420, 360, "2019年")), E(lambda d: flag_au(d, 420, 560, 220)),
      E(lambda d: papers(d, 640, 450, 260, 5)),
      E(lambda d: words(d, 1400, 520, "12の研究", 100)), E(lambda d: words(d, 1400, 650, "妊婦347人の体温", 70))],
     "2019年、オーストラリアのシドニー大学の研究者たちが、12の研究、妊婦347人の体温のデータを集めました。"),
    ("story", 4, "結果", "70度のサウナに20分まで、40度のお湯に20分まで。体温が39度をこえた人はいなかった",
     [E(lambda d: thermo(d, 470, 430, 330, level=0.55, color=GOOD)),
      E(lambda d: words(d, 1200, 480, "70度のサウナ 20分まで", 64)), E(lambda d: words(d, 1200, 610, "39度をこえた人", 72)),
      E(lambda d: words(d, 1200, 740, "0人", 130, GOOD))],
     "結果、70度のサウナに20分まで、40度のお湯に20分までなら、体温が、危ないとされる39度をこえた人は、一人もいませんでした。妊娠のどの時期でも、安全な範囲だった、というんです。"),
    ("card", 11, "短い時間なら、心配しすぎなくていい。味方派が10議席を取り返します。"),
    ("card", 12, "さらに2022年、アメリカとカナダで、妊活中のカップル約3千組を追いかけた調査が出ます。男性のサウナと、妊娠のしやすさには、ほとんど関係が見られませんでした。ただし、熱いお風呂やシートヒーターなど、熱を浴びる習慣がいくつも重なる男性では、妊娠しにくい傾向がありました。味方派が6議席を取り返します。"),
    ("seats", 12, "味方派が51議席、敵派が49議席。再び逆転、ぎりぎりの接戦です。"),
    ("card", 13, "最後に、国の案内です。イギリスの国民保健サービス、NHSは、妊娠中のサウナについて、研究は少ないとしながらも、体が熱くなりすぎる、脱水、気を失うおそれがあるので、避けることも考えて、と案内しています。敵派が15議席。"),

    ("final", "最終結果は、敵派が64議席、味方派が36議席。敵派が大きくリードしました。ただ、当選確実はまだ出せません。精子の研究は10人ほどの小さなものが多く、妊娠中の研究も、聞き取りによる観察研究が中心。サウナそのものが原因と、はっきり決まったわけではないからです。"),
    ("summary", "今日のまとめです。男性は、サウナで精子が減ることがある。でも、やめれば数か月で戻る。妊活中は、回数や時間を控えめに。女性は、妊娠のはじめに、体が熱くなりすぎないことが大切。短い時間なら体温は39度をこえなかった、という研究もありますが、心配な方は、医師に相談してください。",
     ["男性は", "やめれば", "女性は", "心配な方"]),
    ("next", "次回のテーマは「そろそろ決着？ ぎっくり腰の正しい処置」。安静にして寝ているのがいいのか、それとも、動いたほうがいいのか。"),
    ("outro", "新常識クロニクルでは、これからも、健康の常識の移り変わりを、データで追いかけていきます。あなたは、妊活中にサウナ、控えますか？ ぜひコメントで教えてください。チャンネル登録と高評価も、よろしくお願いします！"),
]


# ---------- この回だけの画面 ----------
def hook_maker(narr):
    """「妊活中の男性の8割がサウナへ」→ サウナがポンと出る →「味方？ それとも敵？」。"""
    def make(alen, lead):
        at = lambda k: lead + narr.index(k) / len(narr) * alen  # noqa: E731
        t1, t2, t3 = lead, at("ととのう"), at("味方なの")

        def frame(t):
            im, d = stage()
            lay = blank()
            dd = ImageDraw.Draw(lay)
            k2 = seg(t, t2, t2 + 0.4)
            if k2 > 0:
                sauna(dd, 860, 660, 420 * (0.6 + 0.4 * out_back(k2)))
                sperm_group(dd, 1330, 620, 170 * (0.6 + 0.4 * out_back(k2)))
            im = im.convert("RGBA")
            im.alpha_composite(lay)
            d = ImageDraw.Draw(im)
            k1 = seg(t, t1, t1 + 0.4)
            if k1 > 0:
                chip(d, W / 2, 190, "妊活中の男性の8割が、この1年でサウナへ", INK, int(60 * (0.6 + 0.4 * out_back(k1))))
                text(d, (W / 2, 280), "※ある調査(56人)", 34, (200, 204, 214), heavy=False, anchor="mm")
            k3 = seg(t, t3, t3 + 0.45)
            if k3 > 0:
                sc = 1.5 - 0.5 * out_back(k3)
                for cx, s, c in ((W / 2 - 300, "味方？", GOOD), (W / 2 + 300, "敵？", BAD)):
                    bw, bh = 250 * sc, 80 * sc
                    d.rounded_rectangle([cx - bw, 920 - bh, cx + bw, 920 + bh], radius=24 * sc, fill=c, outline=WHITE,
                                        width=max(3, int(8 * sc)))
                    text(d, (cx, 920), s, int(84 * sc), WHITE, anchor="mm")
                text(d, (W / 2, 920), "or", int(56 * sc), TRIM, anchor="mm")
            return im.convert("RGB")
        return frame, t3 + 0.8
    return WithAudio(make)


def rules_frame_maker(narr, keys):
    rows = [("国などの公式な案内", "15議席"), ("たくさんの研究のまとめ", "10議席"),
            ("数千人以上の調査", "6議席"), ("条件が限られた結果", "3議席")]

    def make(alen, lead):
        times = [lead + narr.index(k) / len(narr) * alen - 0.2 for k in keys]

        def frame(t):
            im, d = stage()
            panel(d, (300, 150, 1620, 960))
            text(d, (W / 2, 230), "議席を動かすルール", 80, INK, anchor="mm")
            now = max([i for i, tt in enumerate(times) if t >= tt], default=-1)
            for i, (k, v) in enumerate(rows):
                kk = seg(t, times[i], times[i] + 0.4)
                if kk <= 0:
                    continue
                sc = 0.7 + 0.3 * out_back(kk)
                cx, cy = W / 2, 408 + i * 120
                hw, hh = 580 * sc, 48 * sc
                d.rounded_rectangle([cx - hw, cy - hh, cx + hw, cy + hh], radius=hh,
                                    fill=(255, 232, 205) if i == now else (240, 236, 228))
                text(d, (cx - hw + 50 * sc, cy), k, int(52 * sc), INK, anchor="lm")
                text(d, (cx + hw - 50 * sc, cy), v, int(60 * sc), GOOD, anchor="rm")
            text(d, (W / 2, 880), "※ 議席は演出のための目安です", 36, SUB, heavy=False, anchor="mm")
            return im
        return frame, times[-1] + 0.6
    return WithAudio(make)


def rules_intro_frame(t):
    im = parliament_frame("", "研究の歴史を選挙に見立てる", 50, 50, t, tag="見方")
    d = ImageDraw.Draw(im)
    for x, lab, c in ((W / 2 - 420, "味方派:サウナは妊活の味方", GOOD), (W / 2 + 420, "敵派:妊活中は避けるべき", BAD)):
        k = seg(t, 0.8, 1.2)
        if k > 0:
            chip(d, x, 300, lab, c, int(46 * (0.6 + 0.4 * out_back(k))))
    return im


def summary_maker(narr, keys):
    items = [("男性は", "サウナで精子が減ることがある", BAD), ("でも", "やめれば数か月で戻る", GOOD),
             ("女性は妊娠のはじめに", "体の熱くなりすぎに注意", BAD), ("心配な方は", "医師に相談", INK)]

    def make(alen, lead):
        times = [lead + narr.index(k) / len(narr) * alen - 0.3 for k in keys]

        def frame(t):
            im, d = stage()
            panel(d, (200, 150, 1720, 960))
            text(d, (960, 230), "まとめ", 76, INK, anchor="mm")
            for i, (a, b, c) in enumerate(items):
                k = seg(t, times[i], times[i] + 0.4)
                if k > 0:
                    y = 340 + i * 150
                    d.rounded_rectangle([280, y, 1640, y + 120], radius=60, fill=(240, 236, 228))
                    d.ellipse([300, y + 20, 380, y + 100], fill=c)
                    text(d, (340, y + 60), str(i + 1), 48, WHITE, anchor="mm")
                    text(d, (420, y + 60), a, 44, SUB, heavy=False, anchor="lm")
                    text(d, (1610, y + 60), b, 50, c, anchor="rm")
            return im
        return frame, times[-1] + 0.6
    return WithAudio(make)


NEXT_TITLE = "そろそろ決着？ ぎっくり腰の正しい処置"


def next_frame(t):
    im, d = stage()
    text(d, (W / 2, 220), "次回の論争", 70, TRIM, anchor="mm")
    k = out_back(seg(t, 0.3, 0.8))
    if k > 0:
        im = im.convert("RGBA")
        lay = blank()
        gikkuri(ImageDraw.Draw(lay), W / 2, 300, 420 * (0.6 + 0.4 * k))
        im.alpha_composite(lay)
        im = im.convert("RGB")
        d = ImageDraw.Draw(im)
    text(d, (W / 2, 800), "そろそろ決着？", 72, (255, 214, 60), anchor="mm")
    text(d, (W / 2, 920), "ぎっくり腰の正しい処置", 100, WHITE, anchor="mm")
    return im


TOPICS = ["ぎっくり腰の正しい処置", "サウナは長生きのもと？", "朝ごはんは食べるべき？", "塩は減らすほどいい？", "牛乳は体にいい？",
          "1日2リットルの水は必要？"]


def outro_frame(t):
    im, d = stage()
    k = out_back(seg(t, 0.2, 0.7))
    if k > 0:
        text(d, (W / 2, 230), "新常識クロニクル", int(120 * (0.5 + 0.5 * k)), WHITE, anchor="mm")
    a = seg(t, 0.6, 1.0)
    if a > 0:
        text(d, (W / 2, 350), "これからも、論争をどんどん分析します", 56, tuple(int(TRIM[j] * a + 30 * (1 - a)) for j in range(3)), anchor="mm")
    for i, tp in enumerate(TOPICS):
        kk = seg(t, 1.2 + i * 0.35, 1.55 + i * 0.35)
        if kk <= 0:
            continue
        x, y = (560 if i % 2 == 0 else 1360), 480 + (i // 2) * 110
        sc = 0.6 + 0.4 * out_back(kk)
        tw = d.textlength(tp, font=font(int(46 * sc))) + 60 * sc
        d.rounded_rectangle([x - tw / 2, y - 42 * sc, x + tw / 2, y + 42 * sc], radius=42 * sc, fill=(46, 58, 92))
        text(d, (x, y), tp, int(46 * sc), WHITE, anchor="mm")
    b = seg(t, 3.6, 4.1)
    if b > 0:
        sc = 0.6 + 0.4 * out_back(b)
        cx, cy = W / 2, 850
        bw, bh = 330 * sc, 62 * sc
        d.rounded_rectangle([cx - bw, cy - bh, cx + bw, cy + bh], radius=bh, fill=(220, 40, 40))
        text(d, (cx, cy), "チャンネル登録", int(64 * sc), WHITE, anchor="mm")
        text(d, (cx, cy + bh + 40 * sc), "高評価・コメントもよろしくお願いします", int(36 * sc), WHITE, heavy=False, anchor="mm")
    return im


# ---------- 組み立て ----------
def dur(narr):
    return max(3.0, len(narr) / 8.0 + 0.8)


def card_of(idx):
    year, country, kindx, title, facts, picto, before, after, headline, source = EVENTS[idx - 1]
    rows = [[(s, cw.color_of(c)) for s, c in row] for row in title]
    diff = after - before
    return Card(year, country, kindx, rows, facts, picto, before, after,
                f"{motion.LABELS[0] if diff > 0 else motion.LABELS[1]} +{abs(diff)}議席", source)


def build_plan():
    plan, last_chapter = [], None
    for sc in SCENES:
        kind, narr = sc[0], sc[-1] if sc[0] not in ("rules", "summary", "chapter_start") else sc[1]
        if kind == "hook":
            plan.append((hook_maker(narr), 0, dur(narr), ("つかみ", "妊活中の男性の8割がサウナへ → 味方？ 敵？", narr)))
        elif kind == "title":
            img = os.path.join(OUT, "00_title.png")
            series_card(*EPISODES[EPISODE]).save(img)
            plan.append(((lambda im: lambda t: im)(Image.open(img)), 0, dur(narr), ("タイトル", "新常識クロニクル:サウナと妊活の関係", narr)))
        elif kind == "rules_intro":
            plan.append((rules_intro_frame, 1.3, dur(narr), ("ルール説明", "100議席・味方派 vs 敵派・50対50", narr)))
        elif kind == "rules":
            plan.append((rules_frame_maker(narr, sc[2]), 0, dur(narr), ("ルール説明", "議席を動かすルール", narr)))
        elif kind == "chapter_start":
            plan.append((chapter_start_frame(sc[2], sc[3]), 1.2, dur(narr), (sc[2], sc[3], narr)))
        elif kind == "story":
            _, ch, step, tl, els, narr = sc
            fn, anim = story_frames(ch, step, tl, els, first=(ch != last_chapter))
            last_chapter = ch
            plan.append((fn, anim, dur(narr), (f"第{ch}話「{step}」", tl, narr)))
        elif kind == "card":
            last_chapter = None
            idx = sc[1]
            e = EVENTS[idx - 1]
            plan.append((card_of(idx).frame, Card.ANIM_END, max(dur(narr), Card.ANIM_END + 1.0),
                         (f"研究カード {e[0]}", f"{e[6]}→{e[7]}", narr)))
        elif kind == "seats":
            year, _, _, _, _, _, before, after, headline, _ = EVENTS[sc[1] - 1]
            plan.append(((lambda y, h, b, a: lambda t: parliament_frame(y, h, b, a, t))(year, headline, before, after),
                         2.6, max(dur(narr), 3.6), (f"開票速報 {year}", f"味方派 {after}・敵派 {100 - after}", narr)))
        elif kind == "final":
            plan.append((lambda t: cw.final_frame(EVENTS[-1][7], t, note="多くは少人数の研究や観察研究:原因とはまだ言い切れない"),
                         2.6, dur(narr), ("最終結果", f"味方派 {EVENTS[-1][7]}・敵派 {100 - EVENTS[-1][7]}", narr)))
        elif kind == "summary":
            plan.append((summary_maker(sc[1], sc[2]), 0, dur(sc[1]), ("まとめ", "", sc[1])))
        elif kind == "next":
            plan.append((next_frame, 1.0, dur(narr), ("次回予告", NEXT_TITLE, narr)))
        elif kind == "outro":
            plan.append((outro_frame, 4.2, dur(narr), ("エンディング", "チャンネル登録・今後の論争", narr)))
    return plan


CHECKS = [
    "**つかみの「8割」**:銀座リプロ外科の調査(PR TIMES)。妊活経験・予定のある男性56人中46人(82%)。人数が少ないので「そんな調査があります」と言い、画面に「※ある調査(56人)」と出している",
    "**1970年代の心配**:高体温と神経管の病気の心配が広がった時期(動物実験や症例報告)。年代を原文で確認",
    "**1982 Saxén ほか**:Teratology 25:309-313。中枢神経の病気100例・口唇口蓋裂202例。「98.5%」「フィンランドの神経管の病気は世界でも少ない」は要約からの数字なので原文で確認",
    "**1984 Brown-Woodman ほか**:Archives of Andrology 12:9-15。85度・20分・1回。「1週間で減り、5週間で戻る」は要旨より(総説では「8週目」とするものもある)",
    "**1988 Vähä-Eskeli・Erkkola**:Annals of Clinical Research 20:279-282(トゥルク大学)。著者名は引用文献からなので確認",
    "**1991 Vähä-Eskeli・Erkkola**:Eur J Obstet Gynecol Reprod Biol 1991。妊娠36〜37週の23人、70度・20分。胎児心拍146→最大157",
    "**1992 Milunsky ほか**:JAMA 1992;268:882-885。対象人数「約2万3千人」は原文で確認(未確認)。熱い湯船 相対リスク2.8(95%CI 1.2-6.5)、サウナ1.8(有意差なし)",
    "**1998 Saikhun ほか**:Int J Androl 21:358-363(タイ・マヒドン大学)。精子の数・運動率は差なし、速さの指標だけ低下",
    "**2003 Li ほか**:Am J Epidemiol 2003(カイザー・パーマネンテ、1,063人)。調整ハザード比2.0。同じ号に「根拠が弱い」という論評(Hertz-Picciotto・Howards)",
    "**2005 Moretti ほか**:Epidemiology 16:216-219。15研究、オッズ比1.92(1.61-2.29)",
    "**2007 Shefi ほか**:Int Braz J Urol 2007(カリフォルニア大学サンフランシスコ校)。11人中5人で動く精子の総数が平均491%増 →「約5倍」と言っている",
    "**2013 Garolla ほか**:Hum Reprod 28:877-885(パドヴァ大学)。10人、80〜90度・15分・週2回・3か月。陰のう温度+約3度(ナレーションは「精巣のまわりの温度」)。回復の時期(3か月後か6か月後か)を原文で確認",
    "**2019 Ravanelli ほか**:Br J Sports Med 53:799-805(2018年オンライン)。12研究・347人。ナレーションで「シドニー大学」と言っているので、所属を原文で確認",
    "**2022 McKinnon ほか**:Andrology 2022(PRESTO)。3,041組。熱を浴びる習慣が4つ以上でFR 0.77(95%CI 0.50-1.17、有意差なし)",
    "**NHS**:「Is it safe to use a sauna or Jacuzzi if I am pregnant?」の現在の文面を確認。日本の公的な指針(日本産科婦人科学会・厚生労働省)は見つからなかったので、使っていない",
    "**医療の回の注意**:まとめに「心配な方は医師に相談」を入れた。不妊治療中(採卵・移植の前後)のサウナは、ヒトの研究が見つからなかったので触れていない",
]


def write_script(plan):
    total = 0.0
    lines = ["# 台本(物語版):サウナと妊活の関係 〜「味方派」vs「敵派」論争の行方〜", "",
             "作成：2026-12-05 / `scripts/sauna_story.py` の SCENES から自動で作っています(台本を直すときは SCENES を直す)。", "",
             f"ナレーション合計：約{sum(len(p[3][2]) for p in plan):,}字。場面の長さは合成したナレーションの長さで決まる。", "",
             "味方派(オレンジ)=「サウナは妊活の味方/入っても問題ない」、敵派(青)=「妊活中・妊娠中は避けるべき」。議席は演出の目安で、科学的な点数ではない。", "",
             "| 時間 | 場面 | 画面のテロップ・内容 | ナレーション |", "|---|---|---|---|"]
    for _, _, sec, (name, tl, narr) in plan:
        m, s = divmod(int(total), 60)
        lines.append(f"| {m}:{s:02d} | {name} | {tl} | {narr} |")
        total += sec
    m, s = divmod(int(total), 60)
    lines += ["", f"合計：約{m}分{s:02d}秒", "",
              "## 議席の推移", "", "| # | 年 | 国 | 種類 | 前 → 後 | 出典 |", "|---|---|---|---|---|---|"]
    for i, e in enumerate(EVENTS, 1):
        lines.append(f"| {i} | {e[0]} | {e[1]} | {e[2]} | {e[6]} → {e[7]} | {e[9].replace('出典：', '')} |")
    lines += ["", "## 公開前に原文で確認すること"] + [f"- {c}" for c in CHECKS] + [""]
    with open(SCRIPT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    base = SCRIPT_MD.replace("_story.md", "")
    t, marked, plain = 0.0, [], []
    for i, (_, _, sec, (name, _, narr)) in enumerate(plan, 1):
        m, s_ = divmod(int(t), 60)
        marked.append(f"【{i:02d}】{m}:{s_:02d} {name}\n{narr}\n")
        plain.append(narr + "\n")
        t += sec
    with open(base + "_narration.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(marked))
    with open(base + "_narration_plain.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(plain))
    return total


def main():
    os.makedirs(OUT, exist_ok=True)
    plan = build_plan()
    if "--script" in sys.argv:
        total = write_script(plan)
        print(f"台本：{SCRIPT_MD}(約{int(total // 60)}分{int(total % 60):02d}秒、{len(plan)}場面、目安)")
        return
    import hashlib
    import statistics
    import numpy as np
    import soundfile as sf
    from narrate import RATE
    LEAD, TAIL = 0.35, 0.55
    cache = os.path.join(OUT, "voice")
    voices = []
    for i, (_, _, _, meta) in enumerate(plan):
        v = cs.voice_for(i, meta[2], cache)
        voices.append(v)
        print(f"声 {i + 1:3d}/{len(plan)} {len(v) / RATE:5.1f}秒 {meta[0]}", flush=True)

    # 声のチェック:遅すぎる声(変な声が混じる)・読み間違い・余計な音(笑い声など)があれば作り直す
    def rate(v, narr):
        return len(re.sub(r"<#[\d.]+#>", "", narrate.mm_text(voice_text(narr)))) / (len(v) / RATE)
    med = statistics.median(rate(voices[i], plan[i][3][2]) for i in range(len(plan)))

    def issues(v, narr):
        out = [f"声が遅すぎる({len(v) / RATE:.1f}秒)"] if rate(v, narr) < med * 0.75 else []
        out += voice_check.problems(narr, v, RATE)
        tail = voice_check.extra_sound(v, RATE)
        return out + ([f"最後に余計な音({tail[0]:.1f}秒)"] if tail else [])
    for i in range(len(plan)):
        narr = plan[i][3][2]
        best, best_n = voices[i], issues(voices[i], narr)
        for _ in range(5):
            if not best_n:
                break
            print(f"  ! 作り直し {plan[i][3][0]}: {best_n[0]}", flush=True)
            v = cs.voice_for(i, narr, cache, fresh=True)
            n = issues(v, narr)
            if len(n) <= len(best_n):
                best, best_n = v, n
        if best_n:
            print(f"  !! まだ問題あり {plan[i][3][0]}: {best_n}", flush=True)
        if best is not voices[i]:
            vt = voice_text(narr)
            key = hashlib.md5(f"{narrate.voice_key()}|{narrate.mm_text(vt)}|{'/'.join(narrate.mm_tone(vt))}".encode()).hexdigest()[:12]
            sf.write(os.path.join(cache, f"{key}.wav"), best, RATE)
        voices[i] = best

    new_plan = []
    for i, (fn, anim, sec, meta) in enumerate(plan):
        v = voices[i]
        sec = max(anim + 0.3 if anim else 2.0, LEAD + len(v) / RATE + TAIL)
        if "研究カード" in meta[0]:
            sec = max(sec, Card.ANIM_END + 0.8)
        if isinstance(fn, WithAudio):
            fn, anim = fn.make(len(v) / RATE, LEAD)
            sec = max(sec, anim + 0.3)
        new_plan.append((fn, anim, sec, meta))
    plan = new_plan
    total = write_script(plan)
    print(f"台本：{SCRIPT_MD}(約{int(total // 60)}分{int(total % 60):02d}秒、{len(plan)}場面)")
    if "--voice" in sys.argv:
        return

    seg_dir = os.path.join(OUT, "_seg")
    os.makedirs(seg_dir, exist_ok=True)
    parts, audio = [], []
    for i, (fn, anim, sec, (name, _, _)) in enumerate(plan):
        mp4 = os.path.join(seg_dir, f"{i:03d}.mp4")
        cw.clip(fn, min(anim, sec), sec, mp4, os.path.join(seg_dir, "_frames"))
        parts.append(mp4)
        real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                    capture_output=True, text=True).stdout)
        n = int(round(real * RATE))
        a = np.zeros(n, dtype="float32")
        v = voices[i][: max(0, n - int(LEAD * RATE))]
        a[int(LEAD * RATE): int(LEAD * RATE) + len(v)] = v
        audio.append(a)
        print(f"{i + 1:3d}/{len(plan)} {name}", flush=True)
    lst = os.path.join(seg_dir, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    silent = os.path.join(seg_dir, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    wav = os.path.join(OUT, "narration.wav")
    sf.write(wav, np.concatenate(audio), RATE)
    out = os.path.join(OUT, "sauna_story_draft.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    shutil.rmtree(seg_dir)
    print("done:", out)


if __name__ == "__main__":
    sys.exit(main())
