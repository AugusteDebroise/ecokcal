"""Joint Agribalyse 4 (impacts par kg) et Ciqual (nutrition pour 100 g) sur le code Ciqual.

Ciqual 2025 est prioritaire ; Ciqual 2020 sert de secours pour les codes qui ont disparu.
Usage : python3 build_data.py agribalyse4.csv ciqual2025.csv ciqual2020.csv foods.json
"""
import csv, json, re, sys
from emoji import emoji_for

def num(s):
    s = (s or '').strip().replace(',', '.')
    if s in ('', '-'): return None
    if s.startswith('<') or s.lower() == 'traces': return 0.0
    try: return float(s)
    except ValueError: return None

def load_ciqual(path, version):
    rows = list(csv.reader(open(path, encoding='utf-8'), delimiter='\t'))
    # Les en-têtes diffèrent entre versions ("kcal 100 g" vs "kcal/100 g") : on normalise.
    h = [re.sub(r'[\s/]+', ' ', c).strip() for c in rows[0]]
    col = lambda name: h.index(name)
    C = dict(kcal=col('Energie, Règlement UE N° 1169 2011 (kcal 100 g)'),
             prot=col('Protéines, N x facteur de Jones (g 100 g)'),
             gluc=col('Glucides (g 100 g)'), lip=col('Lipides (g 100 g)'),
             fib=col('Fibres alimentaires (g 100 g)'))
    code, grp = col('alim_code'), col('alim_grp_nom_fr')
    return {r[code]: dict(v=version, grp=r[grp], **{k: num(r[i]) for k, i in C.items()})
            for r in rows[1:]}

agb_path, c25_path, c20_path, out_path = sys.argv[1:5]
c25, c20 = load_ciqual(c25_path, 2025), load_ciqual(c20_path, 2020)

foods, skipped, from2020 = [], [], 0
for a in csv.DictReader(open(agb_path, encoding='utf-8')):
    code = a['Code CIQUAL']
    nut = c25.get(code) or c20.get(code)
    co2 = num(a['Changement climatique'])
    if nut is None or co2 is None or nut['kcal'] is None:
        skipped.append(a['Nom du Produit en Français']); continue
    from2020 += nut['v'] == 2020
    foods.append(dict(
        n=a['Nom du Produit en Français'].replace('\xa0', ' ').strip(),
        g=a["Groupe d'aliment"] if a["Groupe d'aliment"] != '0' else nut['grp'],
        sg=a["Sous-groupe d'aliment"],
        e=emoji_for(a['Nom du Produit en Français'], a["Sous-groupe d'aliment"]),
        co2=round(co2, 4), ef=round(num(a['Score unique EF']), 5),  # mPt/kg
        **{k: (round(nut[k], 2) if nut[k] is not None else None)
           for k in ('kcal', 'prot', 'gluc', 'lip', 'fib')}))
json.dump(foods, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(foods), 'aliments (dont', from2020, 'via Ciqual 2020),', len(skipped), 'ignorés :', skipped[:15])
