# Each of the ten sports in a fight: a few cards played (an attack, a skill, a play) with runners on in baseball and
# the ball deep in football, then the field and the scoreboard drawn. Screenshots: /tmp/s_<sport>.png. Asserted: the
# fight is in that sport, the cards play, the scoreboard has its line, and nothing throws. Asserts; exits nonzero on failure.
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

SPORTS = ['baseball','football','hockey','basketball','curling','boxing','golf','jousting','bowling','soccer']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1300, 'height': 950})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        check(sorted(SPORTS) == sorted(await pg.evaluate("Object.keys(PRACTICE)")), 'every sport is here', SPORTS)
        for s in SPORTS:
            n0 = len(errs)
            await pg.evaluate(f"newRun('ironmaw',[0,3,4]); RUN.path=[]; beginFight({{ids:['skelss','lb'], type:'normal', sport:'{s}'}}); A.banner=null;")
            await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player'")
            r = await pg.evaluate("""(() => { A.banner = null; B.energy = 9; B.hand = [mkCard('dwf_axe'), mkCard('check'), mkCard('ogr_log'), mkCard('hold'), mkCard('glm_ramp')];
              const n0 = B.cardsThisTurn;
              for (let k = 0; k < 4 && B.hand.length; k++) { const i = 0; playCard(i, 1); }
              if (B.sport === 'baseball') { B.sc.bases = [1, 0, 1]; }
              if (B.sport === 'football') { B.yards = 80; }
              renderFightHUD(); return { sport: B.sport, played: B.cardsThisTurn - n0, over: B.over, line: sportLine() }; })()""")
            await pg.wait_for_timeout(900)
            await pg.screenshot(path=f'/tmp/s_{s}.png', clip={'x': 0, 'y': 150, 'width': 1300, 'height': 620})
            check(r['sport'] == s and (r['played'] == 4 or (r['played'] >= 1 and r['over'])) and bool(r['line']) and len(errs) == n0,
                  f'{s}: four cards play, the scoreboard has its line ({r["line"]}), and nothing throws', {'r': r, 'errs': errs[n0:n0 + 3]})
        sd = await pg.evaluate('window.__sdErrs')
        check(not errs and sd == [], 'no page errors', {'page': errs[:5], 'game': sd})
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
