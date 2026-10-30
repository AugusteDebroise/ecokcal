"""Associe un emoji à chaque aliment : mots-clés sur le nom, puis sous-groupe, puis groupe."""
import re, unicodedata

def norm(s):
    s = s.lower().replace('œ', 'oe').replace('\xa0', ' ')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

# Ordre important : expressions composées avant les mots simples.
RULES = [
    ('pomme de terre|pommes de terre|puree de pomme|igname|manioc|taro', '🥔'), ('frite', '🍟'), ('patate douce', '🍠'),
    ('noix de coco|lait de coco|coco', '🥥'), ('haricot vert|petit pois|pois gourmand|mange-tout', '🫛'),
    ('boisson (au|a base de) soja|lait de soja', '🫛'), ('boisson.{0,20}amande|lait d.amande', '🌰'),
    ('boisson.{0,20}(avoine|riz|epeautre)|lait d.avoine', '🌾'), ('boisson.{0,20}coco', '🥥'),
    ('fromage blanc|petit-suisse|petits-suisses|faisselle|skyr|yaourt|lait fermente|creme dessert|riz au lait', '🥣'),
    ('pain au chocolat|pain aux raisins|croissant|brioche|viennoiserie|chausson', '🥐'),
    ('pate a tartiner|chocolat|cacao|praline', '🍫'),
    ('pate (brisee|feuilletee|sablee|a pizza|a tarte)', '🌾'),
    ('pizza', '🍕'), ('hamburger|burger|cheeseburger', '🍔'), ('kebab|wrap|falafel', '🥙'), ('tacos?|fajita|burrito', '🌮'),
    ('sandwich|croque|panini|hot.dog', '🥪'), ('sushi|maki|sashimi', '🍣'),
    ('soupe|potage|veloute|bouillon|gaspacho', '🍲'), ('quiche|tourte|tarte salee|feuillete', '🥧'),
    ('couscous|tajine|paella|ratatouille|gratin|hachis|lasagne|moussaka|cassoulet|choucroute|chili|curry|blanquette|bourguignon|pot-au-feu|risotto|parmentier', '🥘'),
    ('sauce|ketchup|mayonnaise|moutarde|vinaigrette|vinaigre|pesto|tapenade|bechamel|condiment', '🥫'),
    ('salade (composee|nicoise|cesar|de)', '🥗'),
    ('crepe|pancake|blini', '🥞'), ('gaufre', '🧇'),
    ('biscuit|cookie|sable|galette|petit beurre|speculoos|madeleine|financier|boudoir|gaufrette', '🍪'),
    ('gateau|cake|tarte|patisserie|eclair|muffin|brownie|beignet|flan|clafoutis|cheesecake|tiramisu|mousse|entremets|choux|macaron|meringue|far', '🍰'),
    ('glace|creme glacee|cone', '🍨'), ('sorbet', '🍧'),
    ('cereales|muesli|flocons|porridge|petales', '🥣'),
    ('pain|baguette|biscotte|toast|pita', '🥖'),
    ('riz', '🍚'), ('nouilles|vermicelle|ramen', '🍜'),
    ('pates|spaghetti|tagliatelle|macaroni|ravioli|gnocchi|penne|coquillette|tortellini', '🍝'),
    ('mais|polenta', '🌽'), ('pop.corn', '🍿'),
    ('quinoa|boulgour|semoule|ble|orge|sarrasin|millet|epeautre|avoine|seigle|farine|son', '🌾'),
    ('tofu|tempeh|seitan|soja|edamame', '🫛'),
    ('lentille|haricot|pois chiche|pois casse|flageolet|feve|lupin|houmous|hoummous', '🫘'),
    ('cacahuete|arachide', '🥜'),
    ('amande|noix|noisette|cajou|pistache|chataigne|marron|pecan|macadamia', '🌰'),
    ('graine|sesame|tournesol|lin|chia|courge, graine|cucurbitacees', '🌻'),
    ('tomate', '🍅'),
    ('salade|laitue|mache|roquette|chicoree|epinard|endive|cresson|blette|scarole|frisee|batavia|oseille', '🥬'),
    ('brocoli|chou', '🥦'), ('carotte', '🥕'), ('courgette|concombre|cornichon', '🥒'), ('aubergine', '🍆'),
    ('piment', '🌶️'), ('poivron', '🫑'), ('oignon|echalote|poireau', '🧅'), ('ail', '🧄'), ('champignon|cepe|girolle|truffe', '🍄'),
    ('avocat', '🥑'), ('olive', '🫒'), ('gingembre', '🫚'),
    ('pomme|compote', '🍎'), ('poire', '🍐'), ('banane', '🍌'), ('orange|clementine|mandarine|pamplemousse|pomelo', '🍊'),
    ('citron', '🍋'), ('fraise|framboise', '🍓'), ('cerise', '🍒'), ('raisin', '🍇'), ('peche|abricot|nectarine|brugnon|prune|mirabelle|pruneau', '🍑'),
    ('ananas', '🍍'), ('mangue', '🥭'), ('kiwi', '🥝'), ('melon', '🍈'), ('pasteque', '🍉'), ('myrtille|cassis|mure|groseille|airelle|canneberge', '🫐'),
    ('crevette|gambas|langoustine|ecrevisse', '🦐'), ('homard|langouste', '🦞'), ('crabe|tourteau|araignee', '🦀'),
    ('calmar|encornet|seiche|poulpe|chipiron', '🦑'), ('moule|huitre|coquille|palourde|bulot|bigorneau|saint-jacques', '🦪'),
    ('saumon|thon|cabillaud|colin|merlu|sardine|maquereau|truite|poisson|lieu|sole|bar|dorade|daurade|hareng|anchois|eglefin|haddock|lotte|limande|merlan|tilapia|pangasius|surimi|carpe|brochet|perche|raie|rouget|flétan|fletan|turbot|espadon|sprat|esturgeon|caviar|oeufs de', '🐟'),
    ('oeuf|omelette', '🥚'),
    ('fromage|emmental|comte|camembert|brie|roquefort|mozzarella|feta|chevre|gruyere|raclette|parmesan|cantal|abondance|reblochon|munster|tomme|beaufort|mimolette|gouda|edam|ricotta|mascarpone|bleu|coulommiers|saint|morbier|maroilles|pont-l|livarot|ossau|halloumi|cheddar|burrata', '🧀'),
    ('saucisse|saucisson|chipolata|merguez|knack|chorizo|cervelas|boudin|andouille|francfort|strasbourg|diots|toulouse', '🌭'),
    ('bacon|lard|lardon|poitrine', '🥓'),
    ('poulet|dinde|canard|volaille|pintade|caille|oie|chapon|coquelet|nugget|cordon bleu|pigeon|lapin', '🍗'),
    ('boeuf|steak|bavette|entrecote|rumsteck|veau|faux-filet|tournedos|basse cote|onglet|hampe|paleron|jarret|carpaccio|tartare|hache|cheval|gibier|chevreuil|sanglier|cerf', '🥩'),
    ('agneau|mouton|porc|jambon|rillettes|pate|terrine|foie|cotelette|roti|travers|filet mignon|echine|rognon|langue|tripe', '🍖'),
    ('cafe|expresso|espresso|cappuccino', '☕'), ('the|infusion|tisane|matcha', '🍵'),
    ('jus|nectar|smoothie', '🧃'), ('soda|cola|limonade|boisson gazeuse|tonic|boisson energisante|sirop', '🥤'),
    ('biere|cidre|panache', '🍺'), ('champagne|mousseux|cremant|prosecco', '🥂'), ('vin', '🍷'),
    ('whisky|rhum|vodka|gin|liqueur|pastis|cognac|armagnac|calvados|eau-de-vie|eau de vie|aperitif|spiritueux|cocktail|alcool', '🥃'),
    ('eau', '💧'),
    ('beurre|margarine|matiere grasse', '🧈'), ('huile|graisse|saindoux', '🫗'),
    ('lait|creme|chantilly', '🥛'),
    ('miel', '🍯'), ('confiture|gelee|marmelade', '🍯'), ('sucre|sirop|edulcorant', '🍬'), ('bonbon|confiserie|guimauve|nougat|caramel|reglisse|pate de fruit|chewing', '🍬'),
    ('sel', '🧂'), ('poivre|epice|cannelle|curcuma|cumin|paprika|muscade|vanille|safran|clou', '🧂'),
    ('persil|basilic|ciboulette|coriandre|menthe|thym|romarin|estragon|aneth|laurier|herbe|algue|spiruline|wakame|nori|varech', '🌿'),
    ('asperge|artichaut|celeri|fenouil|navet|radis|betterave|panais|topinambour|courge|potiron|potimarron|butternut|cardon|salsifis|rutabaga|legume', '🥬'),
    ('figue|datte|grenade|litchi|papaye|goyave|fruit de la passion|kaki|coing|rhubarbe|fruit', '🍑'),
]
COMPILED = [(re.compile(r'(^|[^a-z])(' + kw + r')(s|x)?([^a-z]|$)'), e) for kw, e in RULES]

SUBGROUP = {
    'viandes crues': '🥩', 'viandes cuites': '🍖', 'charcuteries': '🍖', 'autres produits à base de viande': '🍖',
    'substituts de viande': '🫛', 'substituts de charcuterie': '🫛', 'poissons crus': '🐟', 'poissons cuits': '🐟',
    'produits à base de poissons et produits de la mer': '🐟', 'mollusques et crustacés crus': '🦐', 'mollusques et crustacés cuits': '🦐',
    'œufs': '🥚', 'fromages': '🧀', 'laits': '🥛', 'produits laitiers frais et assimilés': '🥣', 'crèmes et spécialités à base de crème': '🥛',
    'fruits': '🍑', 'légumes': '🥬', 'légumineuses': '🫘', 'fruits à coque et graines oléagineuses': '🌰',
    'pommes de terre et autres tubercules': '🥔', 'pains et viennoiseries': '🥖', 'pâtes, riz et céréales': '🌾',
    'céréales de petit-déjeuner et biscuits': '🥣', 'gâteaux et pâtisseries': '🍰', 'farines et pâtes à tarte': '🌾',
    'chocolats et produits à base de chocolat': '🍫', 'confiseries non chocolatées': '🍬', 'confitures et assimilés': '🍯',
    'sucres, miels et assimilés': '🍬', 'huiles et graisses végétales': '🫗', 'huiles de poissons': '🫗', 'beurres': '🧈',
    'margarines': '🧈', 'autres matières grasses': '🫗', 'glaces': '🍨', 'sorbets': '🍧', 'desserts glacés': '🍨',
    'boisson alcoolisées': '🍷', 'boissons sans alcool': '🧃', 'eaux': '💧', 'soupes': '🍲', 'sandwichs': '🥪',
    'pizzas, tartes et crêpes salées': '🥧', 'salades composées et crudités': '🥗', 'plats végétariens': '🥘', 'plats composés': '🥘',
    'feuilletées et autres entrées': '🥧', 'sauces': '🥫', 'condiments': '🥫', 'épices': '🧂', 'sels': '🧂', 'herbes': '🌿', 'algues': '🌿',
    'laits et boissons infantiles': '🍼', 'petits pots salés et plats infantiles': '🍼', 'desserts infantiles': '🍼', 'céréales et biscuits infantiles': '🍼',
}

def emoji_for(name, subgroup):
    n = re.sub(r"\(.*?\)|a l'eau", ' ', norm(name))
    head = n.split(',')[0]
    for text in (head, n):
        for rx, e in COMPILED:
            if rx.search(text):
                return e
    return SUBGROUP.get(subgroup, '🍽️')
