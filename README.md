# EcoKcal

Comparateur de l'empreinte environnementale des aliments **à apport égal** : pour 1 000 kcal, 100 g de protéines, de glucides ou de lipides, et non plus seulement au kilo.

## Données

- [AGRIBALYSE® 4](https://data.ademe.fr/datasets/shxqzuee9i461wn9lmdsbnvr) (ADEME, INRAE) : impacts par kg d'aliment.
- [Table Ciqual](https://ciqual.anses.fr/) (ANSES) : composition pour 100 g, versions 2025 et 2020.

Les deux sources sont sous Licence Ouverte Etalab 2.0.

## Construire

```bash
python3 build_data.py data/agribalyse4.csv data/ciqual2025.csv data/ciqual2020.csv data/foods.json
python3 build_site.py
```

- `build_data.py` relie Agribalyse et Ciqual par le code aliment et attribue une image (emoji, `emoji.py`).
- `build_site.py` génère le site statique dans `site/` à partir de `app.html` et `site.json` (nom, domaine, liste des duels).
- `fetch_fonts.py` télécharge une fois les polices dans `fonts/` (hébergées sur le site, pas de Google Fonts). À relancer si la liste des emojis change.
- `make_og.py` dessine avec Chrome les images de partage des duels (`og/*.png`, 1200 × 630) à partir de `og/cards.json`, écrit par `build_site.py`. Après un changement de données ou de duels : `build_site.py`, `make_og.py`, puis `build_site.py` à nouveau.
- `build_page.py` génère une version en une seule page, données incluses.

Pour changer le nom ou le domaine, modifier `site.json` puis relancer `build_site.py`.
