"""Télécharge une fois les polices de Google Fonts dans fonts/, pour les héberger sur le site.

Ainsi les visiteurs ne contactent plus Google (RGPD) et la page se charge sans connexion
supplémentaire. Relancer ce script si la liste des emojis change (data/foods.json),
puis `python3 build_site.py`, qui copie fonts/ dans site/fonts/.
"""
import json, re, shutil, urllib.parse, urllib.request
from pathlib import Path

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
OUT = Path('fonts')
KEEP = {'latin', 'latin-ext'}  # sous-ensembles utiles pour du français

foods = json.load(open('data/foods.json', encoding='utf-8'))
emojis = ''.join(sorted({f['e'] for f in foods} | {'🍽️'}))
SHEETS = [
    'https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800'
    '&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&display=swap',
    'https://fonts.googleapis.com/css2?family=Noto+Color+Emoji&display=swap&text=' + urllib.parse.quote(emojis),
]

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=30).read()

if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
css_out, n = [], 0
for i, sheet in enumerate(SHEETS):
    css = get(sheet).decode()
    # Blocs « /* subset */ @font-face {...} » ; la feuille emoji (text=) n'a pas de commentaire.
    for m in re.finditer(r'(?:/\*\s*([\w-]+)\s*\*/\s*)?(@font-face\s*{[^}]*})', css):
        subset, block = m.group(1), m.group(2)
        if subset and subset not in KEEP: continue
        fam = re.search(r"font-family:\s*'([^']+)'", block).group(1)
        wght = re.search(r'font-weight:\s*([\d ]+);', block).group(1).replace(' ', '-')
        src = re.search(r'url\((https://[^)]+)\)', block).group(1)
        name = f"{fam.lower().replace(' ', '-')}-{wght}-{subset or 'subset'}.woff2"
        if not (OUT / name).exists():
            (OUT / name).write_bytes(get(src)); n += 1
        css_out.append((f'/* {subset} */\n' if subset else '') + block.replace(src, name))
(OUT / 'fonts.css').write_text('\n'.join(css_out) + '\n', encoding='utf-8')
size = sum(p.stat().st_size for p in OUT.glob('*.woff2')) // 1024
print(f'{n} fichiers de police, {size} Ko, dans {OUT}/')
