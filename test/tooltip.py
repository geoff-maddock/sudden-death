# Tooltips on hover: a map room's tooltip shows when the pointer is over it, with the room's words in it.
# Screenshot: /tmp/tt.png. Asserts; exits nonzero on failure.
import asyncio, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

SHOWN = "(() => { const t = document.querySelector('.tip, #tip'); return !!t && !t.hidden && getComputedStyle(t).display !== 'none' && t.textContent.length > 10; })()"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof newRun === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('cragspire',[0,1,2]); RUN.path=[]; showView('map'); renderMap();")
        await pg.wait_for_selector('.mnode[data-tip] circle.ring')
        g = pg.locator('.mnode[data-tip]:has(circle.ring) circle.ring').first
        await g.scroll_into_view_if_needed(); await g.hover(force=True)
        try: await pg.wait_for_function(SHOWN, timeout=5000); shown = True
        except Exception: shown = False
        check(shown, 'hovering a map room shows its tooltip')
        r = await pg.evaluate("""(() => { const t = document.querySelector('.tip, #tip'), n = document.querySelector('.mnode[data-tip]:has(circle.ring)'), d = document.createElement('div');
          d.innerHTML = n.dataset.tip; const want = d.textContent.trim().slice(0, 20); return { want, has: !!t && t.textContent.includes(want) }; })()""")
        check(r['has'], "the tooltip shows that room's words", r)
        await pg.screenshot(path='/tmp/tt.png')
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
