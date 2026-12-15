"""朝ごはん100年バトル(本編)のサムネイル(1280x720)。答え(目的しだい・受験生は食べる派の判定勝ち)は出さない。

  .venv/bin/python scripts/asagohan_thumb.py  -> output/thumbnails/asagohan.png
デッキ(content/asagohan_deck)と同じフォント・色。左に「食べる？」(赤)、右に「抜く？」(青)、
まん中に VS の目玉焼き、下に黄色いテープ「100年の研究で判定！」。HTML を Node の Playwright で撮る。
"""
import os
import subprocess

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "output", "thumbnails")
ZIG = ",".join(f"calc(100% - {0 if i % 2 == 0 else 18}px) {i * 10}%" for i in range(11))
ZAG = ",".join(f"{18 if i % 2 == 0 else 0}px {100 - i * 10}%" for i in range(11))

HTML = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@800;900&display=swap">
<style>
html,body{{margin:0;width:1920px;height:1080px;overflow:hidden;font-family:'M PLUS Rounded 1c',sans-serif;font-weight:900}}
.bg{{position:absolute;inset:0;background:linear-gradient(100deg,#C8401F 0 50%,#2A64C2 50% 100%)}}
.top{{position:absolute;left:0;top:0;width:1920px;height:330px;background:#2B1E16}}
.series{{position:absolute;left:70px;top:44px;font-size:52px;color:#2B1E16;background:#F6C343;padding:6px 34px;border-radius:50px}}
.title{{position:absolute;left:0;width:1920px;top:118px;text-align:center;font-size:190px;line-height:1;color:#FFF6E6;letter-spacing:-4px}}
.side{{position:absolute;top:440px;font-size:172px;line-height:1;color:#FFF6E6;-webkit-text-stroke:16px #2B1E16;paint-order:stroke fill}}
.egg{{position:absolute;left:790px;top:400px;width:340px;height:340px;border-radius:50%;background:#FFFDF8;
     box-shadow:0 0 0 14px #2B1E16}}
.yolk{{position:absolute;left:90px;top:90px;width:160px;height:160px;border-radius:50%;background:#F6C343;
      display:flex;align-items:center;justify-content:center;font-size:96px;color:#2B1E16}}
.tape{{position:absolute;background:linear-gradient(180deg,#F8CD55,#F2BC36);clip-path:polygon({ZIG},{ZAG});color:#2B1E16}}
.t1{{left:250px;top:830px;padding:22px 90px;font-size:110px;transform:rotate(-3deg)}}
.t2{{right:50px;top:30px;padding:10px 54px;font-size:60px;transform:rotate(5deg)}}
</style></head><body>
<div class="bg"></div>
<div class="top"></div>
<div class="series">新常識クロニクル</div>
<div class="title">朝ごはん、どっち？</div>
<div class="side" style="left:50px">食べる？</div>
<div class="side" style="right:90px">抜く？</div>
<div class="egg"><div class="yolk">VS</div></div>
<div class="tape t1">100年の研究で判定！</div>
<div class="tape t2">受験生必見</div>
</body></html>"""

NODE = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await pg.goto('file://' + process.argv[2], { waitUntil: 'networkidle' });
  await pg.evaluate(() => document.fonts.ready);
  await pg.screenshot({ path: process.argv[3] });
  await b.close();
})();
"""


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    work = os.path.abspath(os.path.join(HERE, "..", "output", "asagohan"))
    os.makedirs(work, exist_ok=True)
    h, js, big = (os.path.join(work, n) for n in ("thumb.html", "thumb.js", "thumb_1920.png"))
    open(h, "w", encoding="utf-8").write(HTML)
    open(js, "w").write(NODE)
    subprocess.run(["node", js, h, big], check=True, env={**os.environ, "NODE_PATH": "/opt/node-tools/node_modules"})
    p = os.path.join(OUT, "asagohan.png")
    Image.open(big).convert("RGB").resize((1280, 720), Image.LANCZOS).save(p)
    print(p)
