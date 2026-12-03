# The blur bug: the arena canvas's backing store stays matched to its on-screen size (at device pixel ratio 2) when the
# window is resized and when the layout shifts without a resize event, and a draw that throws mid-save doesn't leave a
# blur or a filter on the context (the frame loop resets it). Asserts; exits nonzero on failure.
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

STATE = "[cv.clientWidth, cv.width, cv._d]"
# the backing store for what's on screen: d = devicePixelRatio × the shown width over the stage's (1 to 3), width = SW × d
FITS = "(() => { const d = Math.min(3, Math.max(1, devicePixelRatio * cv.clientWidth / SW)); return Math.abs(cv._d - d) < .01 && cv.width === Math.round(SW * d); })()"

async def fits(pg):
    try: await pg.wait_for_function(FITS, timeout=5000); return True
    except Exception: return False

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950}, device_scale_factor=2)
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("newRun('ironmaw',[0,1,2]); RUN.path=[]; beginFight({ids:['kqueen'], type:'boss', sport:'hockey'})")
        await pg.wait_for_function("UI.view === 'fight' && cv.clientWidth > 0")
        ok = await fits(pg); a = await pg.evaluate(STATE)
        check(ok and a[2] > 1, 'in a fight, the canvas is drawn at the screen\'s pixel ratio for its shown size', a)
        await pg.set_viewport_size({'width': 1000, 'height': 950})
        await pg.wait_for_function(f"cv.clientWidth !== {a[0]}")
        ok = await fits(pg); b2 = await pg.evaluate(STATE)
        check(ok and b2[0] < a[0], 'after the window is resized, it matches the new size', {'before': a, 'after': b2})
        # a layout shift without a resize event: the page gets wider-scrolling
        await pg.evaluate("document.body.style.paddingRight = '40px'")
        await pg.wait_for_function(f"cv.clientWidth !== {b2[0]}")
        ok = await fits(pg); c2 = await pg.evaluate(STATE)
        check(ok and c2[0] < b2[0], 'after the layout shifts with no resize event, it matches again', {'before': b2, 'after': c2})
        # a draw that throws mid-save, with a blur on
        await pg.evaluate("window.__threw = 0; const _d = drawFight; drawFight = function (c, dt) { if (!window.__threw) { window.__threw = 1; c.save(); c.shadowBlur = 30; c.shadowColor = '#f00'; throw new Error('test'); } return _d(c, dt); }; 0")
        await pg.wait_for_function("window.__threw === 1")
        try: await pg.wait_for_function("(() => { const c = cv.getContext('2d'); return c.shadowBlur === 0 && c.filter === 'none'; })()", timeout=5000)
        except Exception: pass
        d = await pg.evaluate("(() => { const c = cv.getContext('2d'); return [c.shadowBlur, c.filter]; })()")
        check(d == [0, 'none'], 'a draw that throws mid-save leaves no blur or filter behind', d)
        print(a, b2, c2, d)
        check(all('test' in e for e in errs), 'no page errors but the one thrown on purpose', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
