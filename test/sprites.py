import asyncio, json, math, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright
# 1) parity: every kind drawn through the sprite cache matches a live draw at the same moment (asserted)
# 2) speed: frame cost with and without sprites. Printed, not asserted: a timing moves with whatever else the machine is
#    doing, and the suite runs five checks at once. Asserted only that both frames draw and give a time.
# Asserts; exits nonzero on failure.

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof SPR !== 'undefined' && typeof drawWho === 'function'")
        r = await pg.evaluate("""(() => { const out = []; let n = 0; const team = CLUBS.ironmaw;
          const mk = () => { const cv = document.createElement('canvas'); cv.width = 600; cv.height = 500; return cv; };
          const kinds = Object.keys(KIND).filter(k => !BESPOKE.has(k));
          for (const kind of kinds) for (const hpx of [108, 150]) for (const flip of [false, true]) {
            n++; const a = mk(), b2 = mk(), ca = a.getContext('2d'), cb = b2.getContext('2d');
            G.time = 3.0; const o = { num: 7, wpn: KIND_WPN[kind], wang: -1.15, flip };
            drawAny(ca, kind, 300, 420, hpx, team, Object.assign({}, o));
            SPR.clear(); drawWho(cb, kind, 300, 420, hpx, team, Object.assign({}, o, { sid: 'x', idle: true }));
            const da = ca.getImageData(0, 0, 600, 500).data, db = cb.getImageData(0, 0, 600, 500).data; let diff = 0, ink = 0;
            for (let i = 3; i < da.length; i += 4) { if (da[i] > 40) ink++; if (Math.abs(da[i] - db[i]) > 60) diff++; }
            if (diff / Math.max(1, ink) > .02) out.push(`${kind} ${hpx} ${flip ? 'flip' : ''}: ${(100 * diff / ink).toFixed(1)}% differs`);
          }
          return { out, n, kinds: kinds.length }; })()""")
        check(r['kinds'] >= 18 and r['n'] == r['kinds'] * 4, f"every kind ({r['kinds']}) is drawn both ways, at two sizes, each way round ({r['n']} pairs)", r)
        check(r['out'] == [], 'every cached sprite matches a live draw (under 2% of the ink differs)', r['out'])
        for on in [False, True]:
            t = await pg.evaluate(f"""(() => {{ SPR_ON = {str(on).lower()}; newRun('ironmaw',[0,1,2]); RUN.path=[]; beginFight({{ids:['skelss','lb','thief'], type:'normal', sport:'hockey'}}); A.banner = null; for (const k in A.ent) A.ent[k].enter = null;
              const c = cv.getContext('2d'); const T = []; for (let i = 0; i < 40; i++) {{ const t0 = performance.now(); c.setTransform(cv._d,0,0,cv._d,0,0); drawFight(c, 1/60); A.t += 1/60; G.time += 1/60; T.push(performance.now() - t0); }} T.sort((a,b)=>a-b); return T[20].toFixed(2); }})()""")
            print('sprites', 'on ' if on else 'off', 'median frame ms', t)
            check(isinstance(t, str) and math.isfinite(float(t)) and float(t) >= 0, f"a fight's frame draws with sprites {'on' if on else 'off'}", t)
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
