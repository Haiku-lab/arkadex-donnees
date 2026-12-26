"""Robot quotidien d'Arkadex, sans Claude : complète sorties.json.

Sources : calendrier ICv2 (États-Unis), robot KKS (France).
Garde-fou : une série déjà présente dans le catalogue CardCorpus est déjà sortie, elle n'est jamais ajoutée.
Tout ajout est marqué "date non officielle" (o = 0) ; la vérification du lundi le confirme ou le corrige.
robot.json garde ce qui a déjà été traité : une sortie corrigée ou retirée à la main ne revient pas.
"""
import datetime as dt
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import urlsplit

AGENT = 'ArkadexSorties/1.0 (+https://github.com/Haiku-lab/arkadex-donnees)'
ICV2 = 'https://icv2.com/articles/news/view/64116/pokemon-tcg-2027-product-release-calendar'
KKS = 'https://raw.githubusercontent.com/Haiku-lab/kks-pokemon-news./main/pokemon_news.json'
CC = 'https://pokemon.cardcorpus.com/v1/sets/%s.json'
MOIS = {m: i + 1 for i, m in enumerate('january february march april may june july august september october november december'.split())}


def lire(u):
    p = urlsplit(u)
    if p.netloc != 'raw.githubusercontent.com':
        r = urllib.robotparser.RobotFileParser()
        try:
            q = urllib.request.Request(f'{p.scheme}://{p.netloc}/robots.txt', headers={'User-Agent': AGENT})
            r.parse(urllib.request.urlopen(q, timeout=20).read().decode('utf-8', 'replace').splitlines())
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise RuntimeError(f'robots.txt refusé ({e.code})')
            r.parse([])
        if not r.can_fetch(AGENT, u):
            raise RuntimeError('lecture interdite par robots.txt')
    q = urllib.request.Request(u, headers={'User-Agent': AGENT})
    for essai in (1, 2, 3, 4):
        try:
            return urllib.request.urlopen(q, timeout=40).read().decode('utf-8', 'replace')
        except urllib.error.URLError as e:
            # panne passagère du site : nouvel essai ; un refus (403, 404) reste un refus
            if essai == 4 or getattr(e, 'code', 500) < 500:
                raise
            time.sleep(15 * essai)


def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


VIDES = set('mega evolution pokemon tcg jcc collection coffret box premium set the and des les ex extension'.split())
mots = lambda s: {w[:6] for w in norm(s).split() if len(w) > 2 and w not in VIDES}


def pareil(a, b):
    A, B = mots(a), mots(b)
    return bool(A and B) and len(A & B) >= max(1, min(len(A), len(B)) * .6)


def icv2(page):
    page = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', page)
    page = re.sub(r'(?is)</?(p|br|div|li|h\d|strong|b)\b[^>]*>', '\n', page)
    L = [re.sub(r'\s+', ' ', x).strip() for x in html.unescape(re.sub(r'<[^>]+>', '', page)).split('\n')]
    L = [x for x in L if x]
    for i, x in enumerate(L):
        m = re.search(r'Release Date:?\s*([A-Z][a-z]+) (\d{1,2}), (20\d\d)', x) or (re.search(r'Release Date:?$', x) and i + 1 < len(L) and re.match(r'([A-Z][a-z]+) (\d{1,2}), (20\d\d)', L[i + 1]))
        if not m or m[1].lower() not in MOIS:
            continue
        nom = (x[:x.find('Release Date')].strip(' :-*') or (L[i - 1] if i else '')).strip(' :-*')
        if 3 < len(nom) <= 90 and not re.search(r'[.!?]$|^Q\d|Calendar', nom):
            yield nom, dt.date(int(m[3]), MOIS[m[1].lower()], int(m[2])).isoformat()


def kks(texte):
    for x in json.loads(texte).get('items', []):
        t = x.get('title', '')
        if x.get('country') != 'FR' or re.search(r"disponible (aujourd|maintenant|dès maintenant)|est disponible", t, re.I):
            continue
        m = re.search(r'M[ée]ga.?[ÉE]volution\s*[–—-]\s*([^:()]{3,40}?)(?=\s+(?:du|arrive|sera|disponible|le|est)\b|$)', t)
        if m and re.match(r'https://', x.get('url', '')):
            yield f'Méga-Évolution : {m[1].strip()}', x['release_date'], x['url']


def fusion(S, E, trouves, sortis, jour):
    """S : sorties.json, E : robot.json, trouves : [(clé, nom, date, pays, lien)]."""
    ajouts = []
    for cle, nom, date, pays, lien in trouves:
        if not re.match(r'\d{4}-\d\d-\d\d$', date) or date < jour or date > (dt.date.fromisoformat(jour) + dt.timedelta(400)).isoformat():
            continue
        if any(pareil(nom, z) for z in sortis):
            continue
        vu = E['vus'].get(cle)
        if vu:
            if vu != date:
                meme = [x for x in S['l'] if x['n'] == nom and x['d'] == vu and not x['o']]
                if meme:
                    meme[0]['d'] = date
                    ajouts.append(f'{nom} : {vu} -> {date}')
                else:
                    E['a_verifier'].append({'nom': nom, 'avant': vu, 'maintenant': date, 'lien': lien})
                E['vus'][cle] = date
            continue
        E['vus'][cle] = date
        if any(pays in x['r'] and pareil(x['n'], nom) for x in S['l']):
            continue
        S['l'].append({'d': date, 'n': nom, 'r': [pays], 'o': 0, 'u': lien})
        ajouts.append(f'{nom} : {date}')
    limite = (dt.date.fromisoformat(jour) - dt.timedelta(60)).isoformat()
    n = len(S['l'])
    S['l'] = sorted((x for x in S['l'] if x['d'] >= limite), key=lambda x: (x['d'], x['n']))
    if n != len(S['l']):
        ajouts.append(f"{n - len(S['l'])} ancienne(s) retirée(s)")
    E['a_verifier'] = E['a_verifier'][-30:]
    return ajouts


def ecrire(S):
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
    open('sorties.json', 'w', encoding='utf-8').write('{"v":%s,"l":[\n%s\n]}\n' % (j(S['v']), ',\n'.join(map(j, S['l']))))


def main():
    jour = dt.datetime.now(dt.timezone.utc).date().isoformat()
    S = json.load(open('sorties.json', encoding='utf-8'))
    try:
        E = json.load(open('robot.json', encoding='utf-8'))
    except FileNotFoundError:
        E = {'passage': '', 'sources': {}, 'vus': {}, 'a_verifier': []}
    avant = json.dumps(E, sort_keys=True)
    sources, trouves, sortis = {}, [], None
    try:
        sortis = [x for c in ('french', 'english') for s in json.loads(lire(CC % c))['sets'] if s.get('released', {}).get('date', '') >= '2025' for x in (s['name'], s['englishName'])]
        sources['CardCorpus'] = 'ok'
    except Exception as e:
        sources['CardCorpus'] = f'{type(e).__name__} {e}'[:120]
    for nom, u, f in (('ICv2', ICV2, lambda t: [(f'icv2|{norm(n)}', n, d, 'EN', ICV2) for n, d in icv2(t)]), ('KKS', KKS, lambda t: [(f'kks|{norm(n)}', n, d, 'FR', l) for n, d, l in kks(t)])):
        try:
            r = f(lire(u))
            trouves += r
            sources[nom] = f'ok, {len(r)} date(s)'
        except Exception as e:
            sources[nom] = f'{type(e).__name__} {e}'[:120]
    # sans le catalogue, le garde-fou manque : on n'ajoute rien ce jour-là
    A = fusion(S, E, trouves if sortis else [], sortis or [], jour)
    if A:
        S['v'] = max(S['v'], jour)
        ecrire(S)
    E['sources'] = sources
    # un passage noté au moins tous les 20 jours : GitHub coupe les robots d'un dépôt sans activité
    if json.dumps(E, sort_keys=True) != avant or not E['passage'] or (dt.date.fromisoformat(jour) - dt.date.fromisoformat(E['passage'])).days >= 20:
        E['passage'] = jour
        json.dump(E, open('robot.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(sources)
    print('\n'.join(A) or 'Rien de nouveau')


if __name__ == '__main__':
    main()
