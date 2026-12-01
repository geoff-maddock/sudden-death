# Coach's notes: the map's note shows on a first run; a boss fight queues its notes (the first fight, then the boss)
# and shows them one at a time; "No more tips" turns them off. Screenshot: /tmp/tip_map.png.
# Asserts; exits nonzero on failure.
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

COACH = "[(document.getElementById('coach') || { hidden: true }).hidden, (document.querySelector('#coach b') || {}).textContent || '', tipQ.slice()]"
SHOWING = "(() => { const c = document.getElementById('coach'); return !!c && !c.hidden && !!document.getElementById('cOk'); })()"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof tipQ !== 'undefined'")
        await pg.evaluate("newRun('frostfang',[0,1,2]); RUN.path=[]; showView('map'); renderMap();")
        await pg.wait_for_function(SHOWING)
        r = await pg.evaluate(COACH)
        check(r[0] is False and r[1] == 'Coach’s note: The map', "a first run's map shows the map's note", r)
        await pg.screenshot(path='/tmp/tip_map.png')
        await pg.click('#cOk'); await pg.wait_for_function("document.getElementById('coach').hidden && !tipQ.length")
        await pg.evaluate("beginFight({ids:['skelss'], type:'boss', sport:'hockey'})")
        await pg.wait_for_function(SHOWING)
        r = await pg.evaluate(COACH)
        print(r)
        check(r[0] is False and r[1] == 'Coach’s note: Your first fight' and r[2] == ['fight', 'boss'], 'a first boss fight shows the first fight\'s note, with the boss\'s next in line', r)
        await pg.click('#cOk')
        await pg.wait_for_function("!document.getElementById('coach').hidden && tipQ[0] === 'boss'")
        r = await pg.evaluate(COACH)
        print(r)
        check(r[0] is False and r[1] == 'Coach’s note: A boss' and r[2] == ['boss'], '"Got it" brings on the next note, the boss\'s', r)
        await pg.click('#cOff')
        r = await pg.evaluate("[document.getElementById('coach').hidden, SET.tips, tipQ.length]")
        print(r)
        check(r == [True, False, 0], '"No more tips" closes the note and turns the notes off', r)
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
