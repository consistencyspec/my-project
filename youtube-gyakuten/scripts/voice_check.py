"""合成した声を音声認識(Whisper)で聞き取り、読み間違い・余計な音がないか調べる(全回で使える)。

使い方(回のスクリプトから):
    import voice_check
    probs = voice_check.problems(narr, audio, rate)   # [] なら合格
faster-whisper が入っていなければ、チェックは飛ばす(.venv/bin/pip install faster-whisper scipy)。

分かっている MiniMax のくせ(2026-11-23 に確かめた):
- 「順位」は、かな(じゅんい)やカタカナ(ジュンイ)で送ると「潤い(うるおい)」と読まれる。漢字のまま、前に「ランキングの」「沖縄の」などをつけると正しく読まれやすい。それでも外れることがあるので、このチェックで作り直す
- 「たった13」が「ことわった」と聞こえることがある →「わずか13」にする
"""
import re

# 認識結果にこれが出たら読み間違い
FORBIDDEN = ["潤い", "うるおい", "ウルオイ", "断った", "ことわった"]
# 台本にこの語があるなら、認識結果にもどれかが出ていること
REQUIRED = {"順位": ["順位"], "天草": ["天草", "甘草", "甘くさ", "あまくさ", "アマクサ"]}

_model = None


def _load():
    global _model
    if _model is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            _model = False
            return False
        _model = WhisperModel("small", device="cpu", compute_type="int8")
    return _model


def transcribe(audio, rate):
    m = _load()
    if not m:
        return None
    import scipy.signal as ss
    a16 = ss.resample_poly(audio, 16000, rate) if rate != 16000 else audio
    segs, _ = m.transcribe(a16, language="ja", beam_size=5)
    return "".join(s.text for s in segs)


def problems(narr, audio, rate, sent=None):
    """問題のリスト(空なら合格)。sent=MiniMax に送った文(長さの比較に使う)。"""
    heard = transcribe(audio, rate)
    if heard is None:
        return []
    out = [f"「{w}」と聞こえる" for w in FORBIDDEN if w in heard]
    for k, alts in REQUIRED.items():
        if k in narr and not any(a in heard for a in alts):
            out.append(f"「{k}」が聞き取れない")
    # 余計な音(台本にない言葉)が入ると、聞き取った文字が台本よりずっと多くなる
    base = re.sub(r"[、。！？「」\s]", "", narr)
    got = re.sub(r"[、。！？「」\s]", "", heard)
    if len(got) > len(base) * 1.25 + 4:
        out.append(f"台本より長い(余計な音?) {len(got)}字/{len(base)}字")
    out = [f"{p}:{heard}" for p in out]
    return out + kana_problems(narr, audio, rate)


# ---- ひらがなで聞き取って、読みを音で確かめる(2026-12-03 追加)----
# 漢字で聞き取ると「順位」と出ても、実際は「うるおい」と読んでいることがある。
# ひらがなで書かせると音どおりに出るので、「じゅんい」「じゅうはち」が聞こえるかを確かめる。
# 台本の語: (聞こえるべき かな, 聞こえてはいけない かな)
KANA_RULES = {"順位": ("じゅんい", ["うるおい", "うろい"]), "18年": ("じゅうはち", ["じゅうばち"]),
              "十八年": ("じゅうはち", ["じゅうばち"]), "博多": ("はかた", ["あかた"]),
              # 2026-12-05 追加(魅力度の回で聞き取ったまちがい)
              "平清盛": ("たいらの", ["ひらの"]), "7月": ("しちがつ", ["なながつ", "いちがつ", "しちげつ"]),
              "2017年": ("じゅうななねん", ["じゅうななとし", "じゅうしちねん"]),
              "天草地方": ("ちほう", ["ちかた", "じほう"]), "下が": ("さが", ["もとが"]), "下げ": ("さげ", ["もとげ"])}
KANA_PROMPT = "ぜんぶ ひらがな で かきます。"


def transcribe_kana(audio, rate, words):
    m = _load()
    if not m:
        return None
    import scipy.signal as ss
    a16 = ss.resample_poly(audio, 16000, rate) if rate != 16000 else audio
    segs, _ = m.transcribe(a16, language="ja", beam_size=5, initial_prompt=KANA_PROMPT + "、".join(words) + "。")
    return "".join(s.text for s in segs)


def kana_problems(narr, audio, rate):
    rules = {k: v for k, v in KANA_RULES.items() if k in narr}
    if not rules:
        return []
    words = sorted({w for good, bad in rules.values() for w in [good, *bad]})
    heard = transcribe_kana(audio, rate, words)
    if heard is None:
        return []
    out = []
    for k, (good, bad) in rules.items():
        for b in bad:
            if b in heard:
                out.append(f"「{k}」が「{b}」と聞こえる(ひらがな):{heard}")
        need = narr.count(k)   # 台本に何回出てくるか。全部「good」と聞こえること(1回だけ合っていても合格にしない)
        # ひらがなで書かずに漢字(数字)で書いたところは判断できないので数える(「うるおい」なら漢字でも「潤い」と出る)
        alt = k.replace("十八", "18")
        if heard.count(good) + heard.count(k) + (heard.count(alt) if alt != k else 0) < need:
            out.append(f"「{k}」の「{good}」が{need}回聞こえない({heard.count(good)}回・ひらがな):{heard}")
    return out


# ---- 笑い声・余計な音の自動チェック(2026-11-25 追加。笑い声は今後一切入れない)----
# 1万歩の回で、最後の言葉のあとに笑い声(「フッ」など)が入ったのに気づけなかった。
# 文字起こしには出ないことが多いので、「最後の言葉が終わったあとに大きな音があるか」で見つける。
TAIL_RMS = 0.08   # 最後の言葉のあとの音の強さがこれを超えたら余計な音(ふつうの話し声は 0.15 前後、消え際は 0.05 未満)


def extra_sound(audio, rate):
    """最後の言葉のあとに笑い声などの音があれば、その秒数と強さを返す。なければ None。"""
    m = _load()
    if not m:
        return None
    import numpy as np
    import scipy.signal as ss
    a16 = ss.resample_poly(audio, 16000, rate) if rate != 16000 else audio
    segs, _ = m.transcribe(a16, language="ja", beam_size=5, word_timestamps=True)
    words = [w for s in segs for w in s.words]
    if not words:
        return None
    fr = int(0.05 * rate)
    rms = np.sqrt(np.convolve(audio ** 2, np.ones(fr) / fr, "same"))
    t = np.arange(len(audio)) / rate
    tail = rms[t > words[-1].end + 0.15]
    if len(tail) and tail.max() > TAIL_RMS:
        return float(t[t > words[-1].end + 0.15][tail.argmax()]), float(tail.max())
    return None


def reading_check(audio, rate, good, bad, start=0.0, sec=3.4):
    """読みの聞き分け(2026-12-11)。正しい読み good と間違った読み bad をひらがなで両方 Whisper に渡し、
    声の start 秒から sec 秒を書き起こす。bad と聞こえたら問題の文を返す(ないとき・調べられないときは None)。
    例:reading_check(a, RATE, "にせんななねん", "にせんななとし") → 「とし」と読んだ声を見つける。"""
    m = _load()
    if not m:
        return None
    import scipy.signal as ss
    a = audio[int(start * rate): int((start + sec) * rate)]
    a16 = ss.resample_poly(a, 16000, rate) if rate != 16000 else a
    segs, _ = m.transcribe(a16, language="ja", beam_size=5, temperature=0,
                           initial_prompt=f"ひらがなでかきます。{good}。{bad}。")
    heard = "".join(s.text for s in segs)
    if good in heard:
        return None
    return f"「{good}」ではなく「{bad}」と聞こえる:{heard}" if bad in heard else None


def silences(audio, rate, t0, t1, thr_db=-38, min_ms=15):
    """t0〜t1 秒の中の無音を [(開始秒, 長さms)] で返す(5ms ごと・最大音量から thr_db 以下)。"""
    import numpy as np
    hop = int(rate * 0.005)
    x = audio[int(t0 * rate):int(t1 * rate)]
    e = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2) + 1e-12) for i in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(e / (np.max(np.abs(audio)) + 1e-9))
    out, i = [], 0
    while i < len(db):
        if db[i] < thr_db:
            j = i
            while j < len(db) and db[j] < thr_db:
                j += 1
            if (j - i) * 5 >= min_ms:
                out.append((round(t0 + i * 0.005, 3), (j - i) * 5))
            i = j
        else:
            i += 1
    return out


def close_gap(audio, rate, start, ms, keep=0.01):
    """start 秒から ms ミリ秒の無音を keep 秒に詰める(2026-12-12)。MiniMax の <#0.01#> は 0.3秒ほどの間になるので、
    「ニセンナナ<#0.01#>ネン」の間などは、作ったあとで声そのものを詰める。詰めたら reading_check で読みを確かめ直す。"""
    import numpy as np
    s, e = int(start * rate), int((start + ms / 1000) * rate)
    k, fade = int(keep * rate), int(0.004 * rate)
    head, tail = audio[:s + k // 2].copy(), audio[e - k // 2:].copy()
    tail[:fade] *= np.linspace(0, 1, fade)
    head[-fade:] *= np.linspace(1, 0, fade)
    return np.concatenate([head, tail])
