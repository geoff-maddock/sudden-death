# The treasure chest: opening it pays its gold and its trophy, once (a second render doesn't pay again), with the
# opening animation drawn on the way. Screenshots: /tmp/ch0.png to /tmp/ch5.png. Asserts; exits nonzero on failure.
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1200,'height':900})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof renderPanel === 'function'")
        g0 = await pg.evaluate("newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.panel = { t: 'chest', relic: 'foam', gold: 38 }; renderPanel(); [RUN.gold, RUN.relics.slice()]")
        await pg.wait_for_selector('#bOpen'); await pg.screenshot(path='/tmp/ch0.png')
        await pg.click('#bOpen')
        for i,ms in enumerate([300, 400, 400, 900]): await pg.wait_for_timeout(ms); await pg.screenshot(path=f'/tmp/ch{i+1}.png')
        try: await pg.wait_for_function("RUN.relics.includes('foam')", timeout=10000)
        except Exception: pass
        r = await pg.evaluate("[RUN.gold, RUN.relics]")
        print(g0, r)
        gold = await pg.evaluate("(g) => Math.round(g * (1 + mod('goldMult')))", 38)
        check(r[0] == g0[0] + gold and r[1] == g0[1] + ['foam'], f'opening the chest pays its {gold} gold and the Foam Finger', {'before': g0, 'after': r})
        await pg.evaluate("renderPanel()"); await pg.wait_for_timeout(300); await pg.screenshot(path='/tmp/ch5.png')
        r2 = await pg.evaluate("[RUN.gold, RUN.relics]")
        check(r2 == r, 'drawing the panel again pays nothing more', {'then': r, 'now': r2})
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
