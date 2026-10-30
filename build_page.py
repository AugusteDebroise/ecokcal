"""Génère la version artifact (une seule page, données incluses) : carbone-par-nutriment.html.

Les emojis utilisés sont listés dans l'URL Google Fonts (Noto Color Emoji),
pour ne télécharger que les glyphes nécessaires sur les systèmes sans police emoji.
Le site public est généré séparément par build_site.py.
"""
import json, urllib.parse
foods = json.load(open('data/foods.json', encoding='utf-8'))
emojis = ''.join(sorted({f['e'] for f in foods} | {'🍽️'}))
data = json.dumps(foods, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
html = open('app.html', encoding='utf-8').read()
fill = {
    '__HEAD_META__': '<title>Carbone par nutriment</title>\n<meta name="claude:viewport-fit-sides" content="cover">',
    '__EMOJI__': urllib.parse.quote(emojis),
    '__SITE_NAME__': 'Carbone par nutriment',
    '__HREF_battle__': '#battle', '__HREF_classement__': '#classement', '__HREF_methode__': '#methode',
    '__BATTLE_HERO__': open('hero_default.html', encoding='utf-8').read(),
    '__BATTLE_EXTRA__': '', '__SITE__': '{}', '__DATA_SCRIPT__': '', '__DATA__': data,
}
for k, v in fill.items():
    html = html.replace(k, v)
open('carbone-par-nutriment.html', 'w', encoding='utf-8').write(html)
print(len(emojis), 'caractères emoji,', len(html) // 1024, 'Ko')
