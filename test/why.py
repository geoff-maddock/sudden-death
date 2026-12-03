# The damage breakdown ("why this number"): hovering a card shows each modifier that went into its damage, in order,
# and the total is what they make. Baseball, with Strength, the crowd up, runners on and an Exposed target.
# Screenshot: /tmp/why.png. Asserts; exits nonzero on failure.
import asyncio, json, math, sys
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.clock = 12; beginFight({ids:['skelss','lb'], type:'normal', sport:'baseball'}); A.banner=null;")
        await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player'")
        # (no enemy sport perk: a Hot start would change the score, and so the crowd)
        await pg.evaluate("B.enemies.forEach(e => { delete e.sp; }); B.sp = null; B.P.st.str = 2; B.enemies[0].st.vuln = 1; B.sc.bases=[1,1,0]; B.sc.us = 3; B.sc.them = 0; momentumCheck(); B.hand.unshift(mkCard('dwf_axe')); renderFightHUD(); UI.hoverCard = 0; updatePreview();")
        await pg.wait_for_function("!!UI.why && !!UI.why.parts")
        w = await pg.evaluate("UI.why")
        print(json.dumps(w))
        base = await pg.evaluate("(() => { const d = CARDS.dwf_axe; const op = (d.fx || []).find(o => o[0] === 'd'); return op ? op[1] : null; })()")
        parts = [[x[0], x[1], x[2]] for x in w['parts']]
        want = [['Base', '', base], ['Strength', '+', 2], ['Crowd on its feet', '+', 1], ['Runners on', '+', 2], ['Exposed', '×', 1.5]]
        check(parts == want, 'the breakdown names each modifier in order: the card, Strength, the crowd, runners on, Exposed', {'got': parts, 'want': want})
        tot = 0
        for n, k, v in parts: tot = tot * v if k == '×' else tot + v
        check(w['n'] == math.floor(tot), f"the total is what the modifiers make ({w['n']})", {'n': w['n'], 'made': tot})
        check(w['card'] == await pg.evaluate("CARDS.dwf_axe.n") and w['tgt'] == await pg.evaluate("B.enemies[0].n.split(',')[0]") and w['hits'] == 1, 'it names the card and the target', w)
        await pg.screenshot(path='/tmp/why.png', clip={'x':0,'y':500,'width':1300,'height':300})
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
