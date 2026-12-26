"""Contrôle sorties.json avant chaque envoi : python3 verifie.py"""
import datetime, json, re, sys
d = json.load(open('sorties.json', encoding='utf-8'))
E = []
jour = lambda s: datetime.date.fromisoformat(s)
if jour(d['v']) > datetime.date.today() + datetime.timedelta(1): E.append('v dans le futur')
vus = set()
for x in d['l']:
    t = x.get('n', '?')
    if set(x) != {'d', 'n', 'r', 'o', 'u'}: E.append(f'{t} : champs {sorted(x)}')
    try: jour(x['d'])
    except Exception: E.append(f'{t} : date')
    if not (isinstance(t, str) and 3 < len(t) <= 120): E.append(f'{t} : nom')
    if not x.get('r') or set(x['r']) - {'FR', 'EN', 'JP', 'KR', 'CN', 'TW'}: E.append(f'{t} : pays')
    if x.get('o') not in (0, 1): E.append(f'{t} : o')
    if not re.match(r'https://[^\s"<>]+$', x.get('u', '')): E.append(f'{t} : lien')
    k = (t.lower(), tuple(x.get('r', [])))
    if k in vus: E.append(f'{t} : doublon')
    vus.add(k)
if len(d['l']) > 400: E.append('plus de 400 sorties')
print('\n'.join(E) or f"OK : {len(d['l'])} sorties")
sys.exit(bool(E))
