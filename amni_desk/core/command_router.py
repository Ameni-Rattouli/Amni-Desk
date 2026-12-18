"""Interprétation multilingue des commandes.

Principe de sécurité : le texte de l'utilisateur n'est JAMAIS exécuté. Il sert
uniquement à choisir parmi des actions prévues à l'avance (sites web et
applications Windows de la liste blanche ci-dessous).

Langues comprises : français, anglais, arabe (dont dialecte tunisien courant),
espagnol, allemand, italien, portugais. Pour en ajouter une, il suffit
d'ajouter des mots dans les tables VERBS, STOPWORDS et GREETINGS.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from urllib.parse import quote, quote_plus


# --------------------------------------------------------------------------
# Résultat
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class ProposedAction:
    kind: str            # 'url' | 'app' | 'reply'
    label: str           # texte affiché à l'utilisateur
    target: str = ''     # URL (kind='url') ou clé d'application (kind='app')
    reply: str = ''      # réponse parlée/écrite (kind='reply')


# --------------------------------------------------------------------------
# Normalisation : minuscules, sans accents, sans diacritiques arabes
# --------------------------------------------------------------------------
_AR_DIACRITICS = re.compile('[\u064b-\u065f\u0670\u0640]')
_AR_MAP = str.maketrans({'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ى': 'ي', 'ة': 'ه'})


def normalize(text: str) -> str:
    text = text.replace('’', "'").replace('`', "'").lower()
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    text = _AR_DIACRITICS.sub('', text).translate(_AR_MAP)
    text = re.sub(r'[^\w\s]', ' ', text)
    return ' '.join(text.split())


def _phrases(*items: str) -> list[tuple[str, ...]]:
    return [tuple(normalize(i).split()) for i in items]


# --------------------------------------------------------------------------
# Sites autorisés
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Site:
    key: str
    name: str
    url: str
    search: str | None
    aliases: tuple[str, ...]


SITES: tuple[Site, ...] = (
    Site('youtube', 'YouTube', 'https://www.youtube.com',
         'https://www.youtube.com/results?search_query={q}',
         ('youtube', 'you tube', 'youtub', 'يوتيوب', 'يوتوب', 'ютуб')),
    Site('gmail', 'Gmail', 'https://mail.google.com',
         'https://mail.google.com/mail/u/0/#search/{q}',
         ('gmail', 'g mail', 'جيميل', 'جي ميل', 'mail', 'mails', 'email', 'emails',
          'e mail', 'courriel', 'courriels', 'messagerie', 'correo', 'posta',
          'بريد', 'البريد', 'ايميل', 'الايميل')),
    Site('google', 'Google', 'https://www.google.com',
         'https://www.google.com/search?q={q}',
         ('google', 'gogle', 'جوجل', 'قوقل', 'غوغل')),
    Site('maps', 'Google Maps', 'https://www.google.com/maps',
         'https://www.google.com/maps/search/{q}',
         ('google maps', 'maps', 'gps', 'خرائط', 'الخرائط', 'خريطه')),
    Site('drive', 'Google Drive', 'https://drive.google.com',
         'https://drive.google.com/drive/search?q={q}',
         ('google drive', 'drive', 'درايف')),
    Site('translate', 'Google Traduction', 'https://translate.google.com',
         'https://translate.google.com/?text={q}',
         ('google translate', 'translate', 'traducteur', 'google traduction',
          'traduction', 'ترجمه', 'الترجمه')),
    Site('facebook', 'Facebook', 'https://www.facebook.com',
         'https://www.facebook.com/search/top?q={q}',
         ('facebook', 'فيسبوك', 'فايسبوك')),
    Site('instagram', 'Instagram', 'https://www.instagram.com', None,
         ('instagram', 'insta', 'انستغرام', 'انستاجرام')),
    Site('whatsapp', 'WhatsApp Web', 'https://web.whatsapp.com', None,
         ('whatsapp', 'whats app', 'واتساب', 'واتس اب')),
    Site('linkedin', 'LinkedIn', 'https://www.linkedin.com',
         'https://www.linkedin.com/search/results/all/?keywords={q}',
         ('linkedin', 'لينكدإن', 'لينكدين')),
    Site('wikipedia', 'Wikipédia', 'https://www.wikipedia.org',
         'https://www.wikipedia.org/w/index.php?search={q}',
         ('wikipedia', 'wikipedia', 'wiki', 'ويكيبيديا')),
    Site('netflix', 'Netflix', 'https://www.netflix.com',
         'https://www.netflix.com/search?q={q}', ('netflix', 'نتفليكس')),
    Site('spotify', 'Spotify', 'https://open.spotify.com',
         'https://open.spotify.com/search/{q}', ('spotify', 'سبوتيفاي')),
)


# --------------------------------------------------------------------------
# Applications Windows autorisées (la commande réelle est dans actions.py)
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class App:
    key: str
    name: str
    aliases: tuple[str, ...]


APPS: tuple[App, ...] = (
    App('notepad', 'Bloc-notes',
        ('notepad', 'bloc notes', 'bloc note', 'blocnotes', 'المفكره', 'دفتر الملاحظات')),
    App('calculator', 'Calculatrice',
        ('calculatrice', 'calculette', 'calculator', 'calc', 'calculadora',
         'rechner', 'calcolatrice', 'الحاسبه', 'اله حاسبه', 'حاسبه')),
    App('paint', 'Paint', ('paint', 'mspaint', 'الرسام')),
    App('explorer', 'Explorateur de fichiers',
        ('explorateur', 'explorateur de fichiers', 'file explorer', 'explorer',
         'gestionnaire de fichiers', 'مستكشف الملفات')),
    App('settings', 'Paramètres Windows',
        ('parametres', 'reglages', 'settings', 'configuracion', 'einstellungen',
         'الاعدادات')),
)


# --------------------------------------------------------------------------
# Vocabulaire multilingue
# --------------------------------------------------------------------------
VERBS: list[tuple[tuple[str, ...], str]] = []
for _payload, _words in {
    'open': [
        # français
        'ouvre', 'ouvres', 'ouvrez', 'ouvrir', 'lance', 'lances', 'lancez', 'lancer',
        'demarre', 'demarrer', 'affiche', 'afficher', 'montre', 'montrez',
        'va sur', 'vas sur', 'aller sur', 'allez sur',
        # anglais
        'open', 'launch', 'start', 'run', 'go to', 'show', 'take me to', 'bring up',
        # arabe / tunisien
        'افتح', 'افتحي', 'فتح', 'حل', 'حلي', 'اطلق', 'روح', 'روح ل', 'اذهب', 'اذهب الي',
        # espagnol / allemand / italien / portugais
        'abre', 'abrir', 'abra', 'lanza', 'lanzar', 'inicia', 'iniciar', 've a', 'ir a',
        'offne', 'offnen', 'starte', 'starten', 'geh zu', 'gehe zu',
        'apri', 'aprire', 'avvia', 'avviare', 'vai su', 'vai a', 'va para',
    ],
    'search': [
        'cherche', 'cherches', 'cherchez', 'chercher', 'recherche', 'recherches',
        'rechercher', 'trouve', 'trouver',
        'search', 'look up', 'look for', 'find',
        'ابحث', 'ابحث عن', 'بحث', 'دور', 'دور علي', 'دور على',
        'busca', 'buscar', 'suche', 'suchen', 'cerca', 'cercare',
        'procura', 'pesquisa', 'pesquisar',
    ],
    'play': [
        'joue', 'jouer', 'mets', 'play', 'شغل', 'شغلي', 'اسمع',
        'reproduce', 'pon', 'spiel', 'spiele', 'riproduci', 'toca',
    ],
}.items():
    for _p in _phrases(*_words):
        VERBS.append((_p, _payload))

STOPWORDS = set(normalize(' '.join([
    # français
    'sur dans a au aux le la les l un une des de du d pour moi me te s il plait svp stp et puis aussi',
    'mes mon ma ton ta tes',
    # anglais
    'on in the an for please to of and then at my',
    # arabe
    'في علي على عن لي من و الي الى ال',
    # espagnol / allemand / italien / portugais
    'el los las para por favor y auf der die das ein eine fur mir bitte und su il per favore e',
    'no na o os as um uma',
])).split())

GREETINGS: dict[str, tuple[list[str], str]] = {
    'fr': (['bonjour', 'bonsoir', 'salut', 'coucou', 'allo'],
           "Bonjour ! Que puis-je faire pour vous ? Essayez « ouvre YouTube »."),
    'en': (['hello', 'hi', 'hey', 'good morning', 'good evening'],
           'Hello! What can I do for you? Try “open YouTube”.'),
    'ar': (['سلام', 'السلام عليكم', 'مرحبا', 'اهلا', 'اهلا وسهلا', 'صباح الخير',
            'مساء الخير', 'عسلامه', 'هلا'],
           'مرحبا! كيف يمكنني مساعدتك؟ جرّب: «افتح يوتيوب».'),
    'es': (['hola', 'buenos dias', 'buenas tardes'],
           '¡Hola! ¿En qué puedo ayudarte? Prueba: «abre YouTube».'),
    'de': (['hallo', 'guten tag', 'guten morgen'],
           'Hallo! Wie kann ich helfen? Versuch: „Öffne YouTube“.'),
    'it': (['ciao', 'buongiorno', 'buonasera'],
           'Ciao! Come posso aiutarti? Prova: «apri YouTube».'),
}


# --------------------------------------------------------------------------
# Moteur
# --------------------------------------------------------------------------
Hit = tuple[int, int, object]


def _tokenize(text: str) -> tuple[list[str], list[str]]:
    originals, normals = [], []
    for m in re.finditer(r'\w+', text):
        n = normalize(m.group())
        if n:
            originals.append(m.group())
            normals.append(n)
    return originals, normals


def _scan(tokens: list[str], table: list[tuple[tuple[str, ...], object]]) -> list[Hit]:
    hits: list[Hit] = []
    for phrase, payload in table:
        size = len(phrase)
        if not size:
            continue
        for i in range(len(tokens) - size + 1):
            if tuple(tokens[i:i + size]) == phrase:
                hits.append((i, i + size, payload))
    return hits


def _best(hits: list[Hit]) -> Hit | None:
    """Le plus long motif trouvé (en cas d'égalité : le premier dans la phrase)."""
    return max(hits, key=lambda h: (h[1] - h[0], -h[0]), default=None)


_SITE_TABLE = [(p, s) for s in SITES for p in _phrases(*s.aliases)]
_APP_TABLE = [(p, a) for a in APPS for p in _phrases(*a.aliases)]
_GREETING_TABLE = [(p, lang) for lang, (words, _) in GREETINGS.items() for p in _phrases(*words)]


def _search_url(site: Site, query: str) -> str:
    assert site.search
    encoded = quote_plus(query) if '?' in site.search else quote(query)
    return site.search.format(q=encoded)


def interpret(text: str) -> ProposedAction | None:
    originals, tokens = _tokenize(text or '')
    if not tokens:
        return None

    verb_hits = _scan(tokens, VERBS)
    verbs = {h[2] for h in verb_hits}
    used: set[int] = set()
    for start, end, _ in verb_hits:
        used.update(range(start, end))

    site_hit = _best(_scan(tokens, _SITE_TABLE))
    app_hit = _best(_scan(tokens, _APP_TABLE)) if not site_hit else None

    def query_from(hit: Hit | None) -> str:
        skip = set(used)
        if hit:
            skip.update(range(hit[0], hit[1]))
        words = [originals[i] for i, t in enumerate(tokens)
                 if i not in skip and t not in STOPWORDS]
        return ' '.join(words)[:200].strip()

    # 1) Site web
    if site_hit and verbs:
        site: Site = site_hit[2]
        query = query_from(site_hit)
        if query and (verbs & {'search', 'play'}) and site.search:
            return ProposedAction('url', f'Chercher « {query} » sur {site.name}',
                                  _search_url(site, query))
        return ProposedAction('url', f'Ouvrir {site.name}', site.url)

    # 2) Application Windows
    if app_hit and (verbs & {'open', 'play'}):
        app: App = app_hit[2]
        return ProposedAction('app', f'Ouvrir {app.name}', app.key)

    # 3) Recherche / lecture sans site précisé
    if not site_hit:
        query = query_from(None)
        if query and 'search' in verbs:
            google = next(s for s in SITES if s.key == 'google')
            return ProposedAction('url', f'Chercher « {query} » sur Google',
                                  _search_url(google, query))
        if query and 'play' in verbs:
            youtube = next(s for s in SITES if s.key == 'youtube')
            return ProposedAction('url', f'Chercher « {query} » sur YouTube',
                                  _search_url(youtube, query))

    # 4) Salutation
    greet = _best(_scan(tokens, _GREETING_TABLE))
    if greet:
        return ProposedAction('reply', 'Salutation', reply=GREETINGS[greet[2]][1])

    return None
