"""Génère le site public statique dans site/ à partir de app.html, site.json et data/foods.json.

Pages : accueil (Battle), /classement/, /methode/, /duels/ et une page par duel de site.json,
plus sitemap.xml, robots.txt, 404.html et favicon. Changer le nom ou le domaine : modifier
site.json puis relancer `python3 build_site.py`.
"""
import html, json, re, shutil, unicodedata, urllib.parse
from pathlib import Path

OUT = Path('site')
cfg = json.load(open('site.json', encoding='utf-8'))
foods = json.load(open('data/foods.json', encoding='utf-8'))
F = {f['n']: f for f in foods}
NAME, BASE = cfg['name'], cfg['base_url'].rstrip('/') + '/'
template = open('app.html', encoding='utf-8').read()
hero_default = open('hero_default.html', encoding='utf-8').read()
emojis = ''.join(sorted({f['e'] for f in foods} | {'🍽️'}))
esc = lambda s: html.escape(s, quote=True)

def slugify(s):
    s = unicodedata.normalize('NFD', s.lower().replace('œ', 'oe').replace("'", '-'))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')

# ---------- Calculs (mêmes règles que la page) ----------
UNITS = [
    ('kg', "1 kg d'aliment", 'au kilo', lambda f: 1, lambda f: True),
    ('kcal', '1 000 kcal', 'à calories égales', lambda f: 100 / f['kcal'], lambda f: f['kcal'] >= 5),
    ('prot', '100 g de protéines', 'à protéines égales', lambda f: 10 / f['prot'], lambda f: f['prot'] >= 1),
    ('gluc', '100 g de glucides', 'à glucides égaux', lambda f: 10 / f['gluc'], lambda f: (f['gluc'] or 0) >= 1),
    ('lip', '100 g de lipides', 'à lipides égaux', lambda f: 10 / f['lip'], lambda f: f['lip'] >= 1),
]
U = {u[0]: u for u in UNITS}

def suggested(a, b):
    ok = lambda k: U[k][4](a) and U[k][4](b)
    share = lambda f: f['prot'] * 4 / f['kcal'] if f['kcal'] > 0 else 0
    if share(a) >= 0.2 and share(b) >= 0.2 and ok('prot'): return 'prot'
    best = max((('prot', 4), ('gluc', 4), ('lip', 9)), key=lambda kv: ((a[kv[0]] or 0) + (b[kv[0]] or 0)) * kv[1])
    if ok(best[0]): return best[0]
    return 'kcal' if ok('kcal') else 'kg'

def num(v):
    s = f'{v:.3g}' if abs(v) < 1000 else f'{round(v):,}'.replace(',', ' ')
    if 'e' in s: s = f'{v:.0f}'
    return s.replace('.', ',')

def ratio(r):
    s = f'{r:.1f}' if r < 10 else f'{r:.0f}'
    return s.removesuffix('.0').replace('.', ',')

def mass(kg):
    return f'{num(kg)} kg' if kg >= 1 else f'{round(kg * 1000)} g'

def a_(phrase):
    """« à » + article : au, aux, à la, à l'."""
    for art, out in (('le ', 'au '), ('les ', 'aux ')):
        if phrase.startswith(art): return out + phrase[len(art):]
    return 'à ' + phrase

def compare(d, ind='co2'):
    a, b = F[d['a']], F[d['b']]
    res = {}
    for k, label, phrase, per, ok in UNITS:
        if ok(a) and ok(b):
            res[k] = dict(va=a[ind] * per(a), vb=b[ind] * per(b), ma=per(a), mb=per(b))
    return a, b, res

def sentence(d, k, r, ind='co2'):
    """Phrase « À protéines égales, l'avantage va au tofu : … »."""
    unit = 'kg CO₂e' if ind == 'co2' else 'mPt'
    va, vb = r['va'], r['vb']
    if va <= 0 or vb <= 0:
        return f"{U[k][2].capitalize()}, le rapport n'est pas calculable (valeur nulle ou négative dans Agribalyse)."
    lo_first = va <= vb
    lo, hi = (d['pa'], d['pb']) if lo_first else (d['pb'], d['pa'])
    vlo, vhi = (va, vb) if lo_first else (vb, va)
    x = vhi / vlo
    per = '' if k == 'kg' else f' pour {U[k][1]}'
    if x < 1.05:
        return f"{U[k][2].capitalize()}, {d['pa']} et {d['pb']} font jeu égal : {num(va)} contre {num(vb)} {unit}{per}."
    return (f"{U[k][2].capitalize()}, l'avantage va {a_(lo)} : {num(vlo)} {unit}{per}, "
            f"contre {num(vhi)} pour {hi}, soit {ratio(x)} fois moins.")

# ---------- Gabarit ----------
head_tpl, body_tpl = template.split('</style>', 1)
head_tpl += '</style>'
head_tpl = head_tpl.replace('__HEAD_META__\n', '')
# Polices hébergées sur le site (fetch_fonts.py) au lieu de Google Fonts.
head_tpl = re.sub(r'<link rel="preconnect"[^>]*>\n|<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\n', '', head_tpl)
assert 'googleapis' not in head_tpl and Path('fonts/fonts.css').exists(), 'lancer python3 fetch_fonts.py'
head_tpl = '<link rel="stylesheet" href="__ROOT__fonts/fonts.css">\n' + head_tpl

RESET = """<style>
:root { padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; }
img { max-width: 100%; }
[hidden] { display: none !important; }
.seo { display: grid; gap: 14px; }
.seo h2 { font-size: 1.3rem; }
.faq { display: grid; gap: 10px; }
.faq details { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 12px 16px; }
.faq summary { cursor: pointer; font-weight: 600; }
.faq p { margin-top: 8px; color: var(--muted); max-width: 70ch; }
.answer { font-size: 1.08rem; max-width: 70ch; border-left: 3px solid var(--accent); padding-left: 14px; }
.duel-links { display: flex; flex-wrap: wrap; gap: 8px; }
.crumbs { font-size: 0.84rem; color: var(--muted); }
.crumbs a { color: var(--muted); }
.credits { font-size: 0.8rem; color: var(--muted); }
.tbl-wrap { overflow-x: auto; background: var(--surface); border: 1px solid var(--line); border-radius: 12px; }
.tbl { width: 100%; border-collapse: collapse; font-size: 0.92rem; font-variant-numeric: tabular-nums; }
.tbl caption { text-align: left; font-weight: 600; padding: 12px 16px 4px; }
.tbl th, .tbl td { padding: 8px 16px; text-align: right; border-top: 1px solid var(--line); white-space: nowrap; }
.tbl th:first-child, .tbl td:first-child { text-align: left; white-space: normal; }
.tbl thead th { color: var(--muted); font-weight: 600; }
.tbl-e { margin-right: 6px; }
.tbl-note { font-size: 0.8rem; color: var(--muted); }
</style>"""

OG_DEFAULT = 'tofu-vs-poulet'  # image de partage des pages qui ne sont pas des duels
OG_CARDS = []  # cartes à dessiner par make_og.py

def page(path, *, title, description, view='battle', hero=None, extra='', a=None, b=None, jsonld=None, noindex=False, og=None):
    depth = path.count('/')
    root = '../' * depth
    url = BASE + path
    hrefs = {'battle': root or './', 'classement': root + 'classement/', 'methode': root + 'methode/'}
    site_cfg = dict(root=root or './', view=view, a=a, b=b, chips=10,
                    duels=[dict(slug=dd['slug'], a=dd['a'], b=dd['b'], la=dd['la'], lb=dd['lb']) for dd in DUELS])
    body = body_tpl
    for v, h in hrefs.items():
        body = body.replace(f'__HREF_{v}__', h)
    body = (body.replace('__SITE_NAME__', esc(NAME))
                .replace('__BATTLE_HERO__', hero or hero_default)
                .replace('__BATTLE_EXTRA__', extra)
                .replace('__SITE__', json.dumps(site_cfg, ensure_ascii=False).replace('</', '<\\/'))
                .replace('__DATA__', '')
                .replace('__DATA_SCRIPT__', f'<script src="{root}data/foods.js"></script>'))
    body = body.replace('<div class="tip" id="tip" hidden></div>',
        f'<div class="tip" id="tip" hidden></div>\n<p class="credits wrap" style="padding-top:24px">Données : AGRIBALYSE® 4 (ADEME, INRAE) et table Ciqual (ANSES), '
        f'sous Licence Ouverte Etalab 2.0. {esc(NAME)} n\'est pas affilié à ces organismes.</p>', 1)
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    head = f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
{'<meta name="robots" content="noindex">' if noindex else ''}
<meta property="og:type" content="website">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}og/{og or OG_DEFAULT}.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt.get(og or OG_DEFAULT, ''))}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0f7356">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
{RESET}
{ld}
{head_tpl.replace('__ROOT__', root)}
</head>
<body>"""
    out = OUT / path / 'index.html' if not path.endswith('.html') else OUT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(head + body + '\n</body>\n</html>\n', encoding='utf-8')
    return url

# ---------- Duels ----------
DUELS = []
for d in cfg['duels']:
    missing = [n for n in (d['a'], d['b']) if n not in F]
    if missing:
        print('Duel ignoré, aliment introuvable :', missing); continue
    d['slug'] = f"{slugify(d['la'])}-vs-{slugify(d['lb'])}"
    DUELS.append(d)

def tables(d, a, b, res, res_ef):
    """Tableaux écrits en dur dans le HTML : lisibles par les moteurs sans JavaScript."""
    la, lb = esc(d['la']), esc(d['lb'])
    head = lambda first: (f'<thead><tr><th scope="col">{first}</th><th scope="col"><span class="tbl-e" aria-hidden="true">{a["e"]}</span>{la}</th>'
                          f'<th scope="col"><span class="tbl-e" aria-hidden="true">{b["e"]}</span>{lb}</th></tr></thead>')
    rows = []
    for k, label, *_ in UNITS:
        if k not in res: continue
        r, e = res[k], res_ef.get(k)
        qty = '' if k == 'kg' else f'<br><small>soit {mass(r["ma"])} / {mass(r["mb"])} d\'aliment</small>'
        rows.append(f'<tr><th scope="row">{esc(label)}{qty}</th>'
                    f'<td>{num(r["va"])} kg CO₂e' + (f'<br><small>{num(e["va"])} mPt</small>' if e else '') + '</td>'
                    f'<td>{num(r["vb"])} kg CO₂e' + (f'<br><small>{num(e["vb"])} mPt</small>' if e else '') + '</td></tr>')
    em = (f'<div class="tbl-wrap"><table class="tbl"><caption>Émissions et score environnemental, à apport égal</caption>'
          f'{head("Pour…")}<tbody>{"".join(rows)}</tbody></table></div>')
    comp = [('kcal', 'Énergie', 'kcal'), ('prot', 'Protéines', 'g'), ('gluc', 'Glucides', 'g'), ('lip', 'Lipides', 'g'), ('fib', 'Fibres', 'g')]
    fmt = lambda v, u: '–' if v is None else f'{num(v) if v else "0"} {u}'
    crow = ''.join(f'<tr><th scope="row">{n}</th><td>{fmt(a.get(k), u)}</td><td>{fmt(b.get(k), u)}</td></tr>' for k, n, u in comp)
    co = (f'<div class="tbl-wrap"><table class="tbl"><caption>Composition pour 100 g</caption>'
          f'{head("Nutriment")}<tbody>{crow}</tbody></table></div>')
    return (f'      {em}\n      {co}\n      <p class="tbl-note">Sources : Agribalyse 4 (ADEME) pour les émissions (kg CO₂e) '
            f'et le score environnemental unique (mPt), table Ciqual (ANSES) pour la composition.</p>')

def duel_links(exclude=None):
    items = [f'<a class="chip" href="{{root}}duel/{d["slug"]}/"><span class="emoji" aria-hidden="true">{F[d["a"]]["e"]}</span>'
             f'<span>{esc(d["la"])}</span><small>vs</small><span class="emoji" aria-hidden="true">{F[d["b"]]["e"]}</span>'
             f'<span>{esc(d["lb"])}</span></a>' for d in DUELS if d is not exclude]
    return '<div class="duel-links">' + ''.join(items) + '</div>'

if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
og_alt = {}
def og_card(d):
    a, b, res = compare(d)
    k = d.get('u') or suggested(a, b)
    r = res[k]
    unit = 'kg CO₂e' + (' par kg' if k == 'kg' else f' pour {U[k][1]}')
    lo_a = r['va'] <= r['vb']
    x = max(r['va'], r['vb']) / min(r['va'], r['vb']) if min(r['va'], r['vb']) > 0 else None
    win = d['pa'] if lo_a else d['pb']
    verdict = (f"{U[k][2].capitalize()}, match nul" if x and x < 1.05 else
               f"{U[k][2].capitalize()}, {win} émet {ratio(x)}× moins" if x else U[k][2].capitalize())
    OG_CARDS.append(dict(slug=d['slug'], title=f"{d['la']} ou {d['lb'].lower()} ?", verdict=verdict, unit=unit,
        a=dict(e=a['e'], label=d['la'], value=num(r['va']), win=lo_a), b=dict(e=b['e'], label=d['lb'], value=num(r['vb']), win=not lo_a)))
    og_alt[d['slug']] = f"{d['la']} ou {d['lb'].lower()} : {verdict[0].lower() + verdict[1:]}. {num(r['va'])} contre {num(r['vb'])} {unit}."
for d in DUELS: og_card(d)

urls = []

# Accueil
WEBAPP = {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': NAME, 'url': BASE, 'inLanguage': 'fr',
          'applicationCategory': 'EducationalApplication', 'operatingSystem': 'Tous', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EUR'},
          'description': cfg['tagline']}
home_extra = f"""    <section class="seo">
      <h2>Les duels les plus recherchés</h2>
      {duel_links().replace('{root}', '')}
    </section>
"""
urls.append(page('', title=f"{NAME} : empreinte carbone des aliments à apport égal",
    description="Tofu ou poulet ? Lentilles ou bœuf ? Comparez l'empreinte carbone et environnementale de 2 368 aliments, à calories ou à protéines égales, d'après Agribalyse 4 et Ciqual.",
    extra=home_extra, jsonld=[WEBAPP]))
urls.append(page('classement/', view='classement', title=f"Classement des aliments par empreinte carbone, au kilo et par nutriment | {NAME}",
    description="Classez les aliments par émissions de CO₂e au kilo, pour 1 000 kcal ou pour 100 g de protéines : l'ordre change selon ce qu'on compte. Données Agribalyse 4."))
urls.append(page('methode/', view='methode', title=f"Méthode, sources et score environnemental (mPt) | {NAME}",
    description="Comment l'empreinte des aliments est rapportée aux calories et aux nutriments, et ce que mesure le score environnemental unique (mPt) d'Agribalyse."))

# Index des duels (page simple, réutilise la vue Battle avec une liste complète)
idx_hero = f"""    <header class="hero">
      <nav class="crumbs"><a href="../">Accueil</a> › Duels</nav>
      <h1>Tous les <em>duels</em> d'aliments</h1>
      <p>{len(DUELS)} comparaisons courantes, chacune calculée à apport égal : au kilo, à calories égales et au nutriment principal.</p>
      {duel_links().replace('{root}', '../')}
    </header>"""
urls.append(page('duels/', title=f"Tous les duels d'aliments : lequel pollue le plus ? | {NAME}",
    description=f"{len(DUELS)} duels d'aliments comparés à apport égal : tofu ou poulet, riz ou pâtes, beurre ou huile d'olive… Empreinte carbone d'après Agribalyse 4.",
    hero=idx_hero))


for d in DUELS:
    a, b, res = compare(d)
    k = d.get('u') or suggested(a, b)
    main = sentence(d, k, res[k])
    path = f"duel/{d['slug']}/"
    nut = {'prot': 'protéines', 'gluc': 'glucides', 'lip': 'lipides'}.get(k)
    base = f"{d['la']} ou {d['lb'].lower()} : calories, {nut + ' ' if nut else ''}et CO₂".replace(', et', ' et')
    title = base + f" | {NAME}" if len(base) <= 50 else base
    r = res[k]
    lo_first = r['va'] <= r['vb']
    g = lambda v: num(v or 0) if v else '0'
    nutri = (f"Pour 100 g, {d['pa']} apporte {g(a['kcal'])} kcal" + (f" et {g(a[k])} g de {nut}" if nut else '') +
             f", {d['pb']} {g(b['kcal'])} kcal" + (f" et {g(b[k])} g" if nut else '') + '.')
    nutri = nutri[0].upper() + nutri[1:]
    x = max(r['va'], r['vb']) / min(r['va'], r['vb']) if min(r['va'], r['vb']) > 0 else None
    climat = (f" {U[k][2].capitalize()}, {d['pa'] if lo_first else d['pb']} émet {ratio(x)} fois moins de CO₂e." if x and x >= 1.05
              else f" {U[k][2].capitalize()}, leur empreinte carbone est proche.")
    desc = nutri + climat
    faq = [(f"{d['la']} ou {d['lb'].lower()} : lequel a le plus d'impact sur le climat ?", main)]
    more = lambda va, vb: d['pa'] if va > vb else d['pb']
    faq.append((f"{d['la']} ou {d['lb'].lower()} : lequel est le plus calorique ?",
                f"Pour 100 g, {d['pa']} apporte {g(a['kcal'])} kcal et {d['pb']} {g(b['kcal'])} kcal (table Ciqual de l'ANSES)." +
                ('' if abs(a['kcal'] - b['kcal']) < 0.05 * max(a['kcal'], b['kcal'], 1) else
                 f" C'est donc {more(a['kcal'], b['kcal'])} qui apporte le plus de calories.")))
    faq.append((f"Lequel contient le plus de protéines, de glucides et de lipides ?",
                f"Pour 100 g : protéines {g(a['prot'])} g contre {g(b['prot'])} g, glucides {g(a['gluc'])} g contre {g(b['gluc'])} g, "
                f"lipides {g(a['lip'])} g contre {g(b['lip'])} g ({d['pa']} puis {d['pb']})."))
    for kk in ('kg', 'kcal', 'prot'):
        if kk in res and kk != k:
            faq.append((f"Et {U[kk][2]} ?", sentence(d, kk, res[kk])))
    _, _, res_ef = compare(d, 'ef')
    if k in res_ef:
        faq.append(("Et pour l'ensemble de l'environnement ?",
                    "Sur le score environnemental unique d'Agribalyse (16 indicateurs : climat, eau, sols, particules…), " +
                    sentence(d, k, res_ef[k], 'ef')[0].lower() + sentence(d, k, res_ef[k], 'ef')[1:]))
    faq.append(("Pourquoi comparer à apport égal plutôt qu'au kilo ?",
                "Parce qu'on ne mange pas des kilos mais des calories et des nutriments. Deux aliments n'apportent pas la même chose pour 100 g : "
                "les comparer au kilo favorise les aliments riches en eau. Le détail du calcul est sur la page Méthode."))
    hero = f"""    <header class="hero" data-page-duel>
      <nav class="crumbs"><a href="../../">Accueil</a> › <a href="../../duels/">Duels</a> › {esc(d['la'])} ou {esc(d['lb'].lower())}</nav>
      <h1>{esc(d['la'])} ou {esc(d['lb'].lower())} : lequel pèse le plus, <em>à apport égal</em> ?</h1>
      <p class="answer">{esc(main)}</p>
    </header>
    <header class="hero" data-other-duel hidden>
      <h1>Lequel pèse le plus sur la planète, <em>à apport égal</em> ?</h1>
      <p>Vous comparez maintenant d'autres aliments. <a href="./">Revenir à {esc(d['la'].lower())} ou {esc(d['lb'].lower())}</a>.</p>
    </header>"""
    extra = f"""    <section class="seo" data-page-duel>
      <h2>Les chiffres : {esc(d['la'].lower())} et {esc(d['lb'].lower())}</h2>
{tables(d, a, b, res, res_ef)}
    </section>
    <section class="seo" data-page-duel>
      <h2>Questions fréquentes</h2>
      <div class="faq">{''.join(f'<details{" open" if i == 0 else ""}><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>' for i, (q, ans) in enumerate(faq))}</div>
    </section>
    <section class="seo">
      <h2>Autres duels</h2>
      {duel_links(exclude=d).replace('{root}', '../../')}
    </section>
"""
    ld = [{'@context': 'https://schema.org', '@type': 'FAQPage',
           'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': ans}} for q, ans in faq]},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
              {'@type': 'ListItem', 'position': 1, 'name': 'Accueil', 'item': BASE},
              {'@type': 'ListItem', 'position': 2, 'name': 'Duels', 'item': BASE + 'duels/'},
              {'@type': 'ListItem', 'position': 3, 'name': f"{d['la']} ou {d['lb'].lower()}", 'item': BASE + path}]}]
    urls.append(page(path, title=title, description=desc, hero=hero, extra=extra, a=d['a'], b=d['b'], jsonld=ld, og=d['slug']))

# 404
page('404.html', title=f'Page introuvable | {NAME}', description="Cette page n'existe pas.", noindex=True,
     hero="""    <header class="hero"><h1>Page <em>introuvable</em></h1><p>Cette adresse n'existe pas ou plus. Voici la Battle en attendant.</p></header>""")
# 404.html est servi depuis n'importe quel chemin : liens absolus vers la racine du site.
p404 = (OUT / '404.html').read_text(encoding='utf-8')
root_path = urllib.parse.urlparse(BASE).path
p404 = p404.replace('href="./"', f'href="{root_path}"').replace('href="classement/"', f'href="{root_path}classement/"') \
           .replace('href="methode/"', f'href="{root_path}methode/"').replace('src="data/', f'src="{root_path}data/') \
           .replace('href="favicon.svg"', f'href="{root_path}favicon.svg"').replace('href="fonts/', f'href="{root_path}fonts/').replace('"root": "./"', f'"root": "{root_path}"')
(OUT / '404.html').write_text(p404, encoding='utf-8')

# Données, fichiers techniques
(OUT / 'data').mkdir()
shutil.copytree('fonts', OUT / 'fonts')
# Images de partage : og/cards.json décrit les cartes, make_og.py dessine les PNG dans og/.
Path('og').mkdir(exist_ok=True)
Path('og/cards.json').write_text(json.dumps(OG_CARDS, ensure_ascii=False, indent=1), encoding='utf-8')
missing = [c['slug'] for c in OG_CARDS if not Path(f"og/{c['slug']}.png").exists()]
if missing: print('Images de partage manquantes, lancer python3 make_og.py :', len(missing))
(OUT / 'og').mkdir()
for png in Path('og').glob('*.png'): shutil.copy(png, OUT / 'og' / png.name)
(OUT / 'data' / 'foods.js').write_text('window.FOODS_DATA=' + json.dumps(foods, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
(OUT / 'favicon.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y=".9em" font-size="90">🍽️</text></svg>', encoding='utf-8')
(OUT / '.nojekyll').write_text('')
(OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n')
(OUT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'  <url><loc>{u}</loc><lastmod>{cfg["updated"]}</lastmod></url>\n' for u in urls) + '</urlset>\n')
if cfg.get('custom_domain'):
    (OUT / 'CNAME').write_text(cfg['custom_domain'] + '\n')
print(f'{len(urls)} pages indexables ({len(DUELS)} duels) dans {OUT}/')
