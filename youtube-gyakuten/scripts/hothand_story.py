"""よく当たる売り場は本当？(ホットハンド編):動画の書き出し。

声は scripts/hothand_voice.py で作ったもの(output/hothand_war/voice_scenes/NN_*.wav)をそのまま使う(作り直さない)。
研究カードは motion.Card(議席がひっくり返る)、開票速報は motion.parliament_frame、ほかはスライド(hothand_war.py)を使う。

  .venv/bin/python scripts/hothand_voice.py   # 先に声を作る(作り済みならキャッシュを使うだけ)
  .venv/bin/python scripts/hothand_story.py   # -> output/hothand_war/hothand_story_draft.mp4
"""
import glob
import os
import shutil
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hothand_war as hw  # noqa: E402  (frames.LBL を「流れ派・確率派」にする)
from coffee_war import FPS, clip  # noqa: E402
from frames import BAD, GOOD, INK, SUB, TRIM, W, panel, stage, text  # noqa: E402
from motion import Card, parliament_frame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "hothand_war")
SLIDES = os.path.join(OUT, "slides")
VOICES = os.path.join(OUT, "voice_scenes")
TELOP = os.path.join(OUT, "telops")
LEAD, TAIL = 0.35, 0.55
RATE = 24000


# ---------- スライドがない場面のテロップ画面 ----------
def telop(name, tag, title, picto=None, sub=None, tag_color=INK):
    path = os.path.join(TELOP, f"{name}.png")
    im, d = stage()
    panel(d, (140, 150, W - 140, 960))
    if tag:
        tw = d.textlength(tag, font=hw.font(48)) + 70
        d.rounded_rectangle([W / 2 - tw / 2, 200, W / 2 + tw / 2, 280], radius=40, fill=tag_color)
        text(d, (W / 2, 240), tag, 48, (255, 255, 255), anchor="mm")
    size = int(min(96, 96 * 1500 / d.textlength(title, font=hw.font(96))))
    text(d, (W / 2, 370), title, size, INK, anchor="mm")
    if sub:
        text(d, (W / 2, 470), sub, 44, SUB, heavy=False, anchor="mm")
    if picto:
        picto(d)
    im.save(path)
    return path


def tp_odds(d):   # 研究カードの絵を、テロップ画面の下に大きめに置く
    d.rectangle([0, 0, 0, 0])
    hw.ticket(d, 600, 700, 400)
    text(d, (900, 690), "＝", 110, BAD, anchor="mm")
    text(d, (1250, 650), "2,000万枚", 80, BAD, anchor="mm")
    text(d, (1250, 760), "に1本", 80, BAD, anchor="mm")


def tp_casino(d):
    hw.roulette(d, 700, 700, 190)
    hw.board(d, 1000, 540, [(32, hw.RED), (19, hw.RED), (4, (255, 255, 255))])
    text(d, (1380, 640), "赤が続いてる…", 46, hw.RED, anchor="mm")
    text(d, (1380, 740), "そろそろ黒？", 46, INK, anchor="mm")


def tp_sports(d):
    hw.basketball(d, 640, 700, 120)
    hw.volleyball(d, 960, 700, 120)
    hw.baseball(d, 1280, 700, 120)


def tp_lottery(d):
    hw.shop(d, 720, 700, 380, "1等出ました")
    hw.queue(d, 1010, 580, 5, 210)


def tp_fund(d):
    d.rounded_rectangle([480, 560, 900, 860], radius=20, fill=(255, 255, 255), outline=INK, width=9)
    text(d, (690, 640), "過去1年", 50, INK, anchor="mm")
    text(d, (690, 760), "+30%!", 96, GOOD, anchor="mm")
    text(d, (1240, 710), "好成績は続く？", 70, INK, anchor="mm")


def tp_jam(d):
    hw.basketball(d, 700, 790, 120)
    hw.fire(d, 700, 640, 60)
    for i in range(3):
        text(d, (920 + i * 110, 790), "○", 90, GOOD, anchor="mm")
    text(d, (1380, 790), "on fire!", 90, hw.RED, anchor="mm")


def tp_next(d):
    text(d, (W / 2, 640), "魅力度調査", 60, BAD, anchor="mm")
    text(d, (W / 2, 730), "×", 60, INK, anchor="mm")
    text(d, (W / 2, 820), "幸福度", 60, GOOD, anchor="mm")


def tp_outro(d):
    for i, (s, c) in enumerate((("チャンネル登録", hw.RED), ("高評価", GOOD), ("コメント", BAD))):
        x = 560 + i * 400
        d.rounded_rectangle([x - 170, 640, x + 170, 740], radius=50, fill=c)
        text(d, (x, 690), s, 44, (255, 255, 255), anchor="mm")


# ---------- 画面の種類 ----------
def still(path, fade=0.3):
    img = Image.open(path).convert("RGB")
    base = stage()[0]

    def f(t):
        return img if t >= fade else Image.blend(base, img, t / fade)
    return f, fade


def two_stills(a, b, at):
    """前半は a、at 秒から b(場面の途中でスライドを切りかえる)。"""
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    base = stage()[0]

    def f(t):
        if t < 0.3:
            return Image.blend(base, ia, t / 0.3)
        if t < at:
            return ia
        return Image.blend(ia, ib, min(1.0, (t - at) / 0.3))
    return f, at + 0.3


def card(year, t0=0.0, t1=Card.ANIM_END):
    e = next(x for x in hw.EVENTS if x[0] == year)
    year_, country, kind, title, facts, picto, before, after, _, source = e
    c = Card(year_, country, kind, title, facts, picto, before, after, hw.delta_label(before, after), source)
    return (lambda t: c.frame(min(t0 + t, t1))), max(0.0, t1 - t0)


def seats(year, headline, before, after):
    return (lambda t: parliament_frame(year, headline, before, after, min(t, 2.6))), 2.6


def _scene_len(n):
    v, _ = sf.read(glob.glob(os.path.join(VOICES, f"{n:02d}_*.wav"))[0], dtype="float32")
    return v, len(v) / RATE


_COIN = {}


def _coin_cues():
    if not _COIN:
        import hothand_coin_motion as cm
        sw = glob.glob(os.path.join(VOICES, "16_*.wav"))[0]
        ww = glob.glob(os.path.join(VOICES, "17_*.wav"))[0]
        _COIN["spain"], _COIN["why"] = cm.plan_cues(sw, ww, LEAD, _scene_len(16)[1], _scene_len(17)[1])
        _COIN["cm"] = cm
    return _COIN


def coin_spain():
    c = _coin_cues()
    return c["cm"].spain_frame_fn(c["spain"]), LEAD + _scene_len(16)[1] + TAIL


def coin_why():
    c = _coin_cues()
    return c["cm"].why_frame_fn(c["why"]), c["why"]["lines"][2] + 0.5


def plan():
    S = lambda n: os.path.join(SLIDES, n)  # noqa: E731
    os.makedirs(TELOP, exist_ok=True)
    return [
        still(S("00_hook.png")),                                                           # 1 つかみ
        still(S("01_title.png")),                                                          # 2 タイトル
        still(S("02_rules.png")),                                                          # 3 ルール
        still(S("02_rules.png"), fade=0),                                                  # 4 ルール
        still(telop("ch1", "第1話", "宝くじ売り場の行列", tp_lottery, tag_color=GOOD)),       # 5
        card("2008", 0.0, 1.8),                                                            # 6 はじまり(議席はまだ動かさない)
        still(telop("odds", None, "1枚の当たる確率は、どの売り場でも同じ", tp_odds, "年末ジャンボの1等")),  # 7
        card("2008", 1.8),                                                                 # 8 研究カード 2008
        card("2016"),                                                                      # 9
        still(telop("ch2", "第2話", "カジノの電光板", tp_casino, tag_color=GOOD)),            # 10
        card("2005"),                                                                      # 11
        seats("", "くじやカジノでは確率派が圧勝", 50, 35),                                   # 12 開票速報
        still(S("06_0_theory.png")),                                                       # 13 第3話
        card("1985", 0.0, 1.8),                                                            # 14
        card("1985", 1.8),                                                                 # 15
        coin_spain(),                                                                      # 16 スペイン(モーション)
        coin_why(),                                                                        # 17 なぜ？(モーション)
        card("2015"),                                                                      # 18
        still(telop("ch4", "第4話", "スポーツの作戦", tp_sports, "ホットハンドを使うと、試合で勝てる？", GOOD)),  # 19
        card("2012"),                                                                      # 20
        card("2014"),                                                                      # 21
        card("2018"),                                                                      # 22
        seats("", "スポーツで逆転！", 35, 55),                                               # 23 開票速報
        still(telop("ch5", "第5話", "お金の世界", tp_fund, tag_color=GOOD)),                 # 24
        card("1997"),                                                                      # 25
        card("1989"),                                                                      # 26
        seats("", "お金の世界で再逆転", 55, 42),                                             # 27 開票速報
        still(telop("jam", "番外編", "1993年のゲーム「NBAジャム」", tp_jam, "3本続けて決めると、ボールが燃える", TRIM)),  # 28
        still(S("90_verdict.png")),                                                        # 29 結果
        still(S("91_summary.png")),                                                        # 30 まとめ
        still(telop("next", "次回予告", "魅力度ワースト県の仁義なき戦い", tp_next, "2つの観点から鋭く分析", BAD)),   # 31
        still(telop("outro", "新常識クロニクル", "ご視聴ありがとうございました", tp_outro, tag_color=TRIM)),  # 32
    ]


def main():
    voices = sorted(glob.glob(os.path.join(VOICES, "*.wav")))
    scenes = plan()
    assert len(voices) == len(scenes), f"声 {len(voices)} 本と場面 {len(scenes)} 個が合わない"
    seg_dir = os.path.join(OUT, "_seg")
    shutil.rmtree(seg_dir, ignore_errors=True)
    os.makedirs(seg_dir)
    parts, audio = [], []
    for i, ((fn, anim), wav) in enumerate(zip(scenes, voices)):
        v, sr = sf.read(wav, dtype="float32")
        assert sr == RATE
        sec = LEAD + len(v) / RATE + TAIL
        mp4 = os.path.join(seg_dir, f"{i:03d}.mp4")
        clip(fn, min(anim, sec), sec, mp4, os.path.join(seg_dir, "_frames"))
        parts.append(mp4)
        real = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                                    capture_output=True, text=True).stdout)
        a = np.zeros(int(round(real * RATE)), dtype="float32")
        vv = v[: max(0, len(a) - int(LEAD * RATE))]
        a[int(LEAD * RATE): int(LEAD * RATE) + len(vv)] = vv
        audio.append(a)
        print(f"{i + 1:2d}/{len(scenes)} {real:5.1f}秒 {os.path.basename(wav)}", flush=True)
    lst = os.path.join(seg_dir, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    silent = os.path.join(seg_dir, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True)
    wav = os.path.join(seg_dir, "audio.wav")
    sf.write(wav, np.concatenate(audio), RATE)
    out = os.path.join(OUT, "hothand_story_draft.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                   check=True)
    shutil.rmtree(seg_dir)
    print("done:", out, f"(FPS {FPS})")


if __name__ == "__main__":
    sys.exit(main())
