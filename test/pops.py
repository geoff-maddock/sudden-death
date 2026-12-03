# Scoring animations ("pops"): each sport's scoring moment makes its pop, drawn frozen at a chosen moment of the
# animation for a screenshot (/tmp/pop<i>.png). Asserted: each call makes a pop of its kind, live at that moment, and
# nothing throws; how the frame looks is for the screenshots. Asserts; exits nonzero on failure.
import asyncio, json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright
CASES = [('baseball', "sportPop({k:'bat', n:4})", .55), ('hockey', "sportPop({k:'score', what:'goal', n:1}); A.lamp = A.t", .75), ('football', "sportPop({k:'score', what:'touchdown', n:7})", .7),
         ('football', "sportPop({k:'score', what:'field goal', n:3})", .6), ('golf', "sportPop({k:'drive'})", .5), ('bowling', "sportPop({k:'strike'})", .3),
         ('jousting', "sportPop({k:'score', what:'lance', n:1})", .3), ('curling', "B.sc.stones = 1; sportPop({k:'score', what:'stone', n:1})", .6), ('boxing', "sportPop({k:'bell'})", .2),
         ('soccer', "sportPop({k:'score', what:'goal', n:1})", .75)]
FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof sportPop === 'function'")
        for i, (sport, js, at) in enumerate(CASES):
            n0 = len(errs)
            await pg.evaluate(f"TIPS_SEEN.push(...Object.keys(TIPS)); newRun('ironmaw',[0,1,2]); RUN.path=[]; beginFight({{ids:['lb'], type:'normal', sport:'{sport}'}}); A.banner=null;")
            await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player'")
            await pg.wait_for_timeout(700)
            # freeze time at a chosen moment of the animation so the frame is deterministic
            r = await pg.evaluate(f"(() => {{ UI.paused = false; A.banner = null; A.spops = []; {js}; A.spops.forEach(p => p.t0 = A.t - p.life * {at}); UI.paused = true; return A.spops.map(p => [p.kind, (A.t - p.t0) / p.life]); }})()")
            kind = re.search(r"k:'(\w+)'(?:, what:'([\w ]+)')?", js); kind = kind.group(2) or kind.group(1)
            check(len(r) == 1 and r[0][0] == kind and 0 <= r[0][1] < 1, f'{sport}: {kind} makes its pop, live {int(at * 100)}% of the way through', r)
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=f'/tmp/pop{i}.png', clip={'x':55,'y':200,'width':1190,'height':560})
            await pg.evaluate("UI.paused = false")
            check(len(errs) == n0, f'{sport}: {kind}: drawn with no errors', errs[n0:n0 + 3])
        sd = await pg.evaluate('window.__sdErrs')
        check(not errs and sd == [], 'no page errors', {'page': errs[:5], 'game': sd})
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
