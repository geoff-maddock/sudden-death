# Champions of the Realm's share card: the picture link previews show (Facebook, Slack, Discord, X) for the GitHub Pages
# site. Not a check: run it when the title screen's look changes, then commit site/realm-card.png. It takes the title
# screen at 1200 x 630 (the size Open Graph asks for), with the nav, the profile row and the smaller buttons hidden and
# the header tightened, so the whole title scene fits. The scene's sport and team are the title screen's own pick, so a
# retake looks different. src/realm/head.html points at the card; test/share_meta.py checks the two agree.
#   python3 test/realm_card_shot.py
import os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL, REALM_BUILD
from playwright.sync_api import sync_playwright

OUT = os.path.join(ROOT, 'site', 'realm-card.png')
W, H = 1200, 630
TIDY = ("nav.nav, #profRow, .titlecard .row .ghost, .brand p { display: none !important }"
        ".top { padding-block: 8px !important }")

subprocess.run(REALM_BUILD, cwd=ROOT, check=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': W, 'height': H})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(REALM_URL)
    pg.wait_for_selector('#tcv', state='visible')
    pg.add_style_tag(content=TIDY)
    pg.wait_for_timeout(2500)          # the title scene draws in and the fonts settle
    bottom = pg.evaluate("document.querySelector('.titlewrap').getBoundingClientRect().bottom")
    if bottom > H:
        sys.exit(f'the title scene runs to {bottom:.0f}px, past the card\'s {H}: tighten TIDY')
    if errs:
        sys.exit('page errors: ' + ' | '.join(errs))
    pg.screenshot(path=OUT)
    b.close()
print(f'wrote {os.path.relpath(OUT, ROOT)} ({os.path.getsize(OUT) // 1024} KB)')
