# Abandoning a run (forfeit), from the map and from a fight resumed mid-fight: the in-game confirm (never the browser's
# confirm(), which claude.ai frames block; a blocked dialog here is dismissed, so one would show as a failure) ends the
# run as quit, on the end screen. Asserts; exits nonzero on failure.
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
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width':1300,'height':950})
        for where in ['map', 'fight']:
            pg = await ctx.new_page(); errs=[]; dialogs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append('console ' + m.text[:300]) if m.type == 'error' and 'resource' not in m.text else None)
            pg.on('dialog', lambda d: (dialogs.append(d.message), asyncio.ensure_future(d.dismiss())))  # a blocked dialog behaves like a dismissed one
            await pg.goto(GAME_URL); await pg.wait_for_selector('#bNew')
            await pg.evaluate("localStorage.clear()")
            await pg.goto(GAME_URL); await pg.wait_for_selector('#bNew')
            await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('ironmaw',[0,1,2]); RUN.path=[]; saveRun();" + (" const enc = rollEncounter('normal'); RUN.pending = enc; beginFight(enc);" if where == 'fight' else " showView('map'); renderMap();"))
            if where == 'fight':
                await pg.wait_for_function("UI.view === 'fight' && safeToSnap()")
                check(await pg.evaluate("snapBattle()"), 'fight: the fight is saved mid-fight')
            else: await pg.wait_for_selector('.mnode')
            await pg.goto(GAME_URL); await pg.wait_for_selector('#bResume')
            await pg.click('#bResume')
            await pg.wait_for_function(f"UI.view === '{where}'" + (" && !!B && B.phase === 'player'" if where == 'fight' else ''))
            await pg.click('#bAbandon'); await pg.wait_for_selector('#cfYes'); await pg.click('#cfYes')
            try: await pg.wait_for_function("UI.screen === 'end'", timeout=5000)
            except Exception: pass
            r = await pg.evaluate("[UI.screen, UI.view, !!RUN && RUN.over]")
            print(where, r, errs[:4])
            check(r == ['end', None, 'quit'], f'{where}: abandoning, through the in-game confirm, ends the run as quit on the end screen', r)
            check(not dialogs, f"{where}: no browser dialog (confirm() is blocked in claude.ai frames)", dialogs)
            check(not errs, f'{where}: no page errors', errs[:4])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
