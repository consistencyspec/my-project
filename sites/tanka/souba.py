"""相場の推移(毎朝の価格の記録から)と、食品の消費税1%の表示を作る部品。

相場の推移は、「いま比べている商品」の量(商品名から読み取った量)を使い、
data/history.csv に記録した日ごとの値段から、1枚・1L・1kgあたりの値段の真ん中(中央値)を日ごとに出します。
"""
import csv
from collections import defaultdict
from datetime import date, timedelta
from html import escape

TAX_START = date(2027, 4, 1)
TAX_END = date(2029, 3, 31)
TAX_ARTICLE = "/news/2026-12-20-food-tax/"
MIN_ITEMS_PER_DAY = 3


def e(text):
    return escape(str(text), quote=True)


def load_history(path):
    """{商品コード: {日付: 値段}}"""
    prices = defaultdict(dict)
    try:
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    prices[r["item_code"]][date.fromisoformat(r["date"])] = int(float(r["price"]))
                except (KeyError, ValueError):
                    continue
    except FileNotFoundError:
        pass
    return prices


def _median(values):
    v = sorted(values)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def souba_series(ranked, div, prices, today, days=90):
    """[(日付, 相場)] を古い順に。その日に値段のある商品が3件未満の日は入れない。"""
    since = today - timedelta(days=days)
    per_day = defaultdict(list)
    for p in ranked:
        if not p.amount:
            continue
        for d, price in prices.get(p.code, {}).items():
            if since <= d <= today and price > 0:
                per_day[d].append(price / (p.amount / div))
    return [(d, _median(v)) for d, v in sorted(per_day.items()) if len(v) >= MIN_ITEMS_PER_DAY]


def _fmt(v):
    if v >= 100:
        return f"{v:,.0f}"
    if v >= 10:
        return f"{v:.1f}"
    return f"{v:.2f}"


def souba_chart(series, per_label, food=False):
    """相場の推移の折れ線グラフ(SVG)と、ひとことの説明。データが7日分に満たなければ何も出さない。"""
    if len(series) < 7:
        return ""
    w, h, pl, pr, pt, pb = 640, 220, 56, 16, 16, 34
    d0, d1 = series[0][0], series[-1][0]
    span = max((d1 - d0).days, 1)
    vals = [v for _, v in series]
    lo, hi = min(vals), max(vals)
    pad = max((hi - lo) * 0.25, hi * 0.02, 0.01)
    lo, hi = max(lo - pad, 0), hi + pad

    def x(d):
        return pl + (w - pl - pr) * (d - d0).days / span

    def y(v):
        return pt + (h - pt - pb) * (1 - (v - lo) / (hi - lo))

    pts = " ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in series)
    grid = ""
    for i in range(3):
        v = lo + (hi - lo) * i / 2
        grid += (f'<line x1="{pl}" x2="{w - pr}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="sb-grid"/>'
                 f'<text x="{pl - 8}" y="{y(v) + 4:.1f}" text-anchor="end" class="sb-ax">{_fmt(v)}</text>')
    labels = ""
    for d in (d0, d0 + (d1 - d0) / 2, d1):
        anchor = "start" if d == d0 else ("end" if d == d1 else "middle")
        labels += f'<text x="{x(d):.1f}" y="{h - 10}" text-anchor="{anchor}" class="sb-ax">{d.month}/{d.day}</text>'
    tax = ""
    if food and d0 <= TAX_START <= d1:
        tx = x(TAX_START)
        tax = (f'<line x1="{tx:.1f}" x2="{tx:.1f}" y1="{pt}" y2="{h - pb}" class="sb-tax"/>'
               f'<text x="{tx + 4:.1f}" y="{pt + 12}" class="sb-ax">4/1 消費税1%</text>')
    last_x, last_y = x(d1), y(vals[-1])
    svg = (f'<svg class="sb-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{e(per_label)}あたりの相場の推移">'
           f'{grid}{tax}<polyline points="{pts}" class="sb-line"/>'
           f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4" class="sb-dot"/>{labels}</svg>')
    first, last = vals[0], vals[-1]
    diff = (last - first) / first * 100 if first else 0
    if abs(diff) < 1:
        trend = "ほとんど変わっていません"
    else:
        trend = f"{abs(diff):.0f}%{'下がって' if diff < 0 else '上がって'}います"
    note = (f"{d0.month}月{d0.day}日の相場は{per_label}あたり<b>{_fmt(first)}円</b>、"
            f"{d1.month}月{d1.day}日は<b>{_fmt(last)}円</b>で、{trend}。")
    return f"""<section class="sb">
<h2 class="band"><span>{e(per_label)}あたりの相場の推移</span></h2>
<p class="sb-note">{note}</p>
{svg}
<p class="sb-src">いま比べている送料込みの商品の、毎朝の値段から出した{e(per_label)}あたりの値段の真ん中(中央値)です。</p>
</section>"""


def tax_note(food, today):
    """食品は消費税1%の対象、それ以外は10%のまま、という表示。期間が終わったら何も出さない。"""
    if today > TAX_END:
        return ""
    if food:
        if today < TAX_START:
            text = ("<b>2027年4月1日から、消費税1%の対象</b>(今は8%、2029年3月31日まで)。"
                    "通販は、4月1日より前に注文すると、届くのが4月以降でも8%のままです。")
        else:
            text = "<b>消費税1%の対象</b>(2029年3月31日まで)。"
        return f'<p class="tax tax-food">{text}<a href="{TAX_ARTICLE}">くわしく</a></p>'
    return (f'<p class="tax">この品目は食品ではないので、<b>消費税10%のまま</b>です'
            f'(2027年4月からの「食品の消費税1%」の対象外)。<a href="{TAX_ARTICLE}">くわしく</a></p>')


SOUBA_CSS = """
/* 相場の推移・消費税の表示 */
.tax { max-width: 720px; margin: 0 auto 18px; font-size: .8rem; line-height: 1.9; color: var(--ink-2); text-align: center; padding: 10px 14px; border: 1px solid var(--rule); }
.tax b { color: var(--ink); font-weight: 600; }
.tax-food { border-color: var(--accent); }
.tax-food b { color: var(--accent); }
.tax a { margin-left: 6px; }
.sb { max-width: 760px; margin: 0 auto 26px; }
.sb .band { margin-top: 30px; }
.sb-note { text-align: center; font-size: .9rem; margin: 0 0 8px; }
.sb-note b { font-family: var(--latin); font-size: 1.2rem; font-weight: 500; }
.sb-svg { display: block; width: 100%; height: auto; }
.sb-grid { stroke: var(--rule); stroke-width: 1; }
.sb-line { fill: none; stroke: var(--accent); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.sb-dot { fill: var(--accent); }
.sb-tax { stroke: var(--ink-3); stroke-width: 1; stroke-dasharray: 4 4; }
.sb-ax { font-size: 11px; fill: var(--ink-3); font-family: var(--latin); }
.sb-src { font-size: .7rem; color: var(--ink-3); text-align: center; margin-top: 4px; }
"""
