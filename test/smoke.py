# Smoke: the title, a club draft, the map and the first fight, clicked through as a player would, with no errors on
# the page. Screenshots of each step go to /tmp/s_*.png. Asserts; exits nonzero on failure.
import asyncio, json, sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width':1300,'height':900})
        errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console:'+m.text) if m.type=='error' else None)
        await pg.goto(GAME_URL)
        await pg.wait_for_selector('#bNew')
        check(await pg.evaluate("UI.screen === 'title'"), 'the game opens on the title screen')
        await pg.screenshot(path='/tmp/s_title.png')
        await pg.click('#bNew'); await pg.wait_for_selector('[data-club=mirewood]')
        await pg.click('[data-club=mirewood]'); await pg.wait_for_selector('[data-pi="0"]')
        for i in [0,3,4]: await pg.click(f'[data-pi="{i}"]')
        check(await pg.evaluate("DR.club === 'mirewood' && JSON.stringify(DR.picks) === '[0,3,4]' && !document.getElementById('bGo').disabled"),
              'the draft takes a club and three picks, and opens the way in', await pg.evaluate("[DR.club, DR.picks]"))
        await pg.screenshot(path='/tmp/s_draft.png', full_page=True)
        await pg.click('#bGo'); await pg.wait_for_function("UI.view === 'map' && !!document.querySelector('.mnode.can')")
        r = await pg.evaluate("[RUN.club, RUN.party.map(p => p.n), [0, 3, 4].map(i => CLUBS.mirewood.roster[i][0]), RUN.deck.length]")
        check(r[0] == 'mirewood' and r[1] == r[2] and r[3] > 0, 'the run starts with that club, the three picked players and a deck, on the map', r)
        await pg.screenshot(path='/tmp/s_map.png', full_page=True)
        await pg.locator('.mnode.can').first.dispatch_event('click')
        await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player' && B.hand.length > 0 && !A.banner", timeout=15000)
        r = await pg.evaluate("[B.enemies.length, B.hand.length, !!B.sport, RUN.hp > 0]")
        check(r[0] > 0 and r[1] > 0 and r[2] and r[3], 'a map room starts a fight: enemies, a hand, a sport', r)
        await pg.screenshot(path='/tmp/s_fight.png', full_page=True)
        check(not errs, 'no page errors', errs[:10])
        sd = await pg.evaluate('window.__sdErrs')
        check(sd == [], "no errors caught by the game's own handler (window.__sdErrs)", sd)
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
