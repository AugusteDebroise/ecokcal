"""Dessine les images de partage (1200 × 630 px) des duels avec Chrome sans interface.

Lit og/cards.json (écrit par build_site.py) et écrit og/<duel>.png. Ensuite relancer
`python3 build_site.py` pour les copier dans site/og/. Usage : python3 make_og.py [slug ...]
"""
import html, json, subprocess, sys, tempfile
from pathlib import Path

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
FONTS = Path('fonts/fonts.css').resolve().as_uri()
esc = html.escape

TPL = """<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{fonts}">
<style>
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: 1200px; height: 630px; overflow: hidden; }}
body {{ background: #f2f5f3; color: #10261f; font-family: "IBM Plex Sans", sans-serif;
  padding: 44px 56px 40px; display: grid; grid-template-rows: auto auto 1fr auto; gap: 18px; }}
.brand {{ font: 700 26px "Bricolage Grotesque", sans-serif; display: flex; align-items: center; gap: 10px; }}
.brand .dot {{ width: 14px; height: 14px; border-radius: 50%; background: #0f7356; }}
h1 {{ font: 800 62px/1.05 "Bricolage Grotesque", sans-serif; letter-spacing: -0.02em; }}
h1 + .sub {{ display: none; }}
.arena {{ display: grid; grid-template-columns: 1fr 70px 1fr; align-items: center; gap: 22px; }}
.side {{ border-radius: 26px; padding: 22px 26px; display: grid; grid-template-columns: 116px 1fr; align-items: center; gap: 20px; height: 100%; }}
.a {{ background: #e2edfb; }} .b {{ background: #fde8de; }}
.plate {{ width: 116px; height: 116px; border-radius: 50%; background: #fff; display: grid; place-items: center;
  box-shadow: 0 10px 30px rgb(16 38 31 / .12), inset 0 0 0 9px rgb(16 38 31 / .035);
  font: 66px/1 "Noto Color Emoji", "Apple Color Emoji", sans-serif; }}
.label {{ font: 700 34px/1.1 "Bricolage Grotesque", sans-serif; }}
.val {{ font: 500 40px/1.1 "IBM Plex Mono", monospace; margin-top: 8px; }}
.win .val {{ color: #0f7356; }}
.lose .val {{ color: #b4402a; }}
.unit {{ font-size: 19px; color: #56655e; margin-top: 4px; }}
.vs {{ width: 70px; height: 70px; border-radius: 50%; background: #10261f; color: #fff; display: grid; place-items: center;
  font: 800 24px "Bricolage Grotesque", sans-serif; }}
.foot {{ display: flex; justify-content: space-between; align-items: end; gap: 24px; }}
.verdict {{ font: 700 32px/1.15 "Bricolage Grotesque", sans-serif; background: #0f7356; color: #fff; padding: 12px 22px; border-radius: 14px; }}
.src {{ font-size: 17px; color: #56655e; text-align: right; }}
.src b {{ display: block; font: 700 24px "Bricolage Grotesque", sans-serif; color: #10261f; }}
</style></head><body>
<div class="brand"><span class="dot"></span>EcoKcal <span style="font:500 22px 'IBM Plex Sans';color:#56655e">· l'empreinte des aliments à apport égal</span></div>
<h1 style="font-size:{size}px">{title}</h1>
<div class="arena">{a}<div class="vs">VS</div>{b}</div>
<div class="foot"><div class="verdict">{verdict}</div><div class="src"><b>ecokcal.fr</b>Données Agribalyse 4 · Ciqual</div></div>
</body></html>"""

def side(cls, f, unit):
    return (f'<div class="side {cls} {"win" if f["win"] else "lose"}"><div class="plate">{f["e"]}</div>'
            f'<div><div class="label">{esc(f["label"])}</div><div class="val">{esc(f["value"])}</div>'
            f'<div class="unit">{esc(unit)}</div></div></div>')

cards = json.load(open('og/cards.json', encoding='utf-8'))
only = set(sys.argv[1:])
with tempfile.TemporaryDirectory() as tmp:
    for c in cards:
        if only and c['slug'] not in only: continue
        page = Path(tmp) / f"{c['slug']}.html"
        page.write_text(TPL.format(fonts=FONTS, size=62 if len(c['title']) <= 26 else 52, title=esc(c['title']), verdict=esc(c['verdict']),
                                   a=side('a', c['a'], c['unit']), b=side('b', c['b'], c['unit'])), encoding='utf-8')
        out = Path('og') / f"{c['slug']}.png"
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
                        '--window-size=1200,630', '--virtual-time-budget=3000', '--allow-file-access-from-files',
                        f'--screenshot={out.resolve()}', page.as_uri()], check=True, capture_output=True)
        print(out)
