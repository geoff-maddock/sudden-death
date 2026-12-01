# Difficulty in the UI: the default set in Settings is the one picked on the draft; picking another on the draft starts
# the run at it (Hall of Fame draws one card fewer) and becomes the default; the record book tags the run with it; and
# old saves read right (hard: 1 is Hall of Fame, none is Contender). Screenshots: /tmp/diff_*.png.
# Asserts; exits nonzero on failure.
import asyncio, json, os, sys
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':1000})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_selector('#bNew')
        # default from Settings
        await pg.evaluate("showSettings()"); await pg.select_option('#sDiff', '2')
        check(await pg.evaluate("SET.diff") == 2, 'Settings sets the default difficulty')
        await pg.screenshot(path='/tmp/diff_settings.png'); await pg.click('[data-close]')
        await pg.click('#bNew'); await pg.click('[data-mode=club]'); await pg.click('[data-club=mirewood]')
        for i in [0,1,2]: await pg.click(f'[data-pi="{i}"]')
        sel = await pg.evaluate("document.querySelector('[data-diff][aria-checked=true]').textContent")
        check(sel == await pg.evaluate("DIFFS[2].n"), "the draft starts on Settings' default", sel)
        await pg.screenshot(path='/tmp/diff_draft.png', clip={'x':0,'y':860,'width':1300,'height':140})
        await pg.click('[data-diff="3"]'); await pg.click('#bGo'); await pg.wait_for_function("UI.view === 'map' && !!document.querySelector('.mnode.can')")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        await pg.locator('.mnode.can').first.dispatch_event('click')
        await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player' && B.hand.length > 0", timeout=15000)
        st = await pg.evaluate("[RUN.diff, diffOf(RUN).n, B.hand.length, SET.diff, TUNE.draw + diffOf(RUN).draw + sportDrawBonus() + mod('draw'), DIFFS[3].draw]")
        check(st[0] == 3 and st[1] == 'Hall of Fame', 'picking Hall of Fame on the draft starts the run at it', st)
        check(st[5] == -1 and st[2] == st[4], f'and the first hand is one card fewer ({st[2]})', st)
        check(st[3] == 3, 'and it becomes the default', st)
        await pg.evaluate("recordRun('quit'); showPage('rec')"); await pg.wait_for_selector('#pg-rec .hlt')
        tag = await pg.evaluate("document.querySelector('#pg-rec .hlt').textContent")
        check(tag == 'Hall of Fame', 'the record book tags the run with its difficulty', tag)
        old = await pg.evaluate("[diffOf({ hard: 1 }).n, diffOf({}).n]")
        check(old == ['Hall of Fame', 'Contender'], 'old saves read right: hard is Hall of Fame, none is Contender', old)
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
