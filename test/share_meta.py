# The Pages site's share card and search details (src/realm/head.html, the description and head lines in
# src/realm/manifest.txt, build.sh's description and head directives). Reads the built pages' heads; no browser.
# Asserts:
#   - dist/realm.html has one meta description, the Realm's own (not Sudden Death's), and it matches the JSON-LD's;
#   - the Open Graph and Twitter tags are there and in the head, the card is summary_large_image, and og:image,
#     twitter:image and the JSON-LD image are the same absolute URL on the Pages site, as are og:url, the canonical
#     link and the JSON-LD url (link previews don't follow relative ones);
#   - the JSON-LD parses, is a VideoGame named as og:site_name, and its image size matches og:image's;
#   - the card is site/realm-card.png, a PNG of exactly og:image:width x og:image:height, under Facebook's 8 MB;
#   - the Pages workflow serves site/ beside the games, and republishes when site/ changes;
#   - dist/sudden-death.html keeps its own description and carries none of the Realm's tags.
# Exits nonzero on failure.
import json, os, re, struct, subprocess, sys
from html.parser import HTMLParser
from paths import ROOT, REALM, GAME, REALM_BUILD, GAME_BUILD

BASE = 'https://geoff-maddock.github.io/sudden-death/'
FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

class Head(HTMLParser):
    """The <meta>, <link> and JSON-LD of a page, up to <body> (where a link preview stops reading)."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metas, self.links, self.ld, self.in_ld, self.done = [], [], [], False, False
    def handle_starttag(self, tag, attrs):
        if self.done: return
        a = dict(attrs)
        if tag == 'body': self.done = True
        elif tag == 'meta': self.metas.append(a)
        elif tag == 'link': self.links.append(a)
        elif tag == 'script' and a.get('type') == 'application/ld+json': self.in_ld = True; self.ld.append('')
    def handle_endtag(self, tag):
        if tag == 'script': self.in_ld = False
    def handle_data(self, data):
        if self.in_ld and not self.done: self.ld[-1] += data

def head_of(path):
    with open(path, encoding='utf-8') as f: html = f.read()
    h = Head(); h.feed(html[:html.index('<body')]); return h

def metas(h, key, name):
    return [m.get('content') for m in h.metas if m.get(key) == name]

subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
subprocess.run(GAME_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
r, g = head_of(REALM), head_of(GAME)

# the description
desc = metas(r, 'name', 'description')
check(len(desc) == 1, 'the Realm has one meta description', desc)
check(bool(desc) and 'Realm' not in (metas(g, 'name', 'description') or [''])[0] and desc[0] != metas(g, 'name', 'description')[0]
      and 'monster-league RPG' in desc[0], "the Realm's meta description is its own, not Sudden Death's", desc)

# Open Graph and Twitter
og = {m['property']: m.get('content') for m in r.metas if m.get('property', '').startswith('og:')}
tw = {m['name']: m.get('content') for m in r.metas if m.get('name', '').startswith('twitter:')}
need = ['og:type', 'og:site_name', 'og:url', 'og:title', 'og:description', 'og:image', 'og:image:width', 'og:image:height', 'og:image:alt']
check(all(og.get(k) for k in need), 'the Open Graph tags are in the head', {k: og.get(k) for k in need})
check(tw.get('twitter:card') == 'summary_large_image' and all(tw.get(k) for k in ['twitter:title', 'twitter:description', 'twitter:image']),
      'the Twitter card is summary_large_image, with a title, description and image', tw)
IMG = BASE + 'realm-card.png'
check(og.get('og:image') == IMG and tw.get('twitter:image') == IMG, 'og:image and twitter:image are the card, by its absolute Pages URL',
      [og.get('og:image'), tw.get('twitter:image')])
canon = [l.get('href') for l in r.links if l.get('rel') == 'canonical']
check(og.get('og:url') == BASE and canon == [BASE], 'og:url and the canonical link are the Pages site', [og.get('og:url'), canon])

# JSON-LD
check(len(r.ld) == 1, 'the Realm has one JSON-LD block', len(r.ld))
try: ld = json.loads(r.ld[0]) if r.ld else {}
except ValueError as e: ld = {}; check(False, 'the JSON-LD parses', str(e))
types = ld.get('@type') if isinstance(ld.get('@type'), list) else [ld.get('@type')]
check('VideoGame' in types and ld.get('name') == og.get('og:site_name'), 'the JSON-LD is a VideoGame, named as og:site_name', [types, ld.get('name')])
img = ld.get('image') if isinstance(ld.get('image'), dict) else {'url': ld.get('image')}
check(img.get('url') == IMG and ld.get('url') == BASE, "the JSON-LD's image and url are the card and the site", [img, ld.get('url')])
check(str(img.get('width')) == og.get('og:image:width') and str(img.get('height')) == og.get('og:image:height'),
      "the JSON-LD's image size matches og:image's", [img.get('width'), img.get('height'), og.get('og:image:width'), og.get('og:image:height')])
check(bool(desc) and ld.get('description') == desc[0], "the JSON-LD's description is the meta description", [ld.get('description'), desc])

# the card itself
card = os.path.join(ROOT, 'site', 'realm-card.png')
size = None
if check(os.path.isfile(card), 'site/realm-card.png exists'):
    with open(card, 'rb') as f: top = f.read(24)
    if check(top[:8] == b'\x89PNG\r\n\x1a\n', 'the card is a PNG (as og:image:type says)', og.get('og:image:type')):
        size = struct.unpack('>II', top[16:24])
        check(og.get('og:image:type') == 'image/png', 'og:image:type is image/png', og.get('og:image:type'))
    check(size == (int(og.get('og:image:width') or 0), int(og.get('og:image:height') or 0)), "the card's size is og:image's", size)
    check(os.path.getsize(card) < 8 * 1024 * 1024, "the card is under Facebook's 8 MB", os.path.getsize(card))
    print(f'     (card {size}, {os.path.getsize(card) // 1024} KB)')

# the Pages workflow serves it
with open(os.path.join(ROOT, '.github', 'workflows', 'pages.yml')) as f: wf = f.read()
check(re.search(r"cp -R site/\. _site/", wf) is not None, 'the Pages workflow copies site/ into the published site')
check("- 'site/**'" in wf, 'the Pages workflow republishes when site/ changes')
check('cp dist/realm.html _site/index.html' in wf, 'the Pages workflow serves the Realm at the site root (og:url)')

# Sudden Death's own page is untouched
with open(GAME, encoding='utf-8') as f: gh = f.read()
check('realm-card.png' not in gh and not [m for m in g.metas if m.get('property', '').startswith('og:')] and not g.ld,
      "dist/sudden-death.html carries none of the Realm's share tags")

print('share_meta:', 'FAIL ' + ', '.join(FAILS) if FAILS else 'all ok')
sys.exit(1 if FAILS else 0)
