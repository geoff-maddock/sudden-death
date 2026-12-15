# Season goals, the play of the game and the fan stand: a 4-0 baseball win with a grand slam by a practiced card
# finishes the first tier of 'clean' (a shutout) and pays it, names the play of the game, brings fans, and climbs the
# ladder; the fan stand's Fan favourite takes its fans and gives its max HP; and soccer counts for the goals like any
# scored sport. Screenshots: /tmp/goal_*.png. Asserts; exits nonzero on failure.
import asyncio, json, sys, os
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
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof GOALS !== 'undefined'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.goals = { 0: [{ id: 'clean', done: false }, { id: 'home', done: false }] };")
        # win a baseball game 4-0 with a homer by a practiced card: completes 'clean', counts toward 'home'
        # (no enemy sport perk: a Hot start would put them on the board, and it wouldn't be a shutout)
        fans0 = await pg.evaluate("RUN.fans || 0")
        await pg.evaluate("""(() => { beginFight({ ids: ['lb'], type: 'normal', sport: 'baseball' }); A.banner = null; B.enemies.forEach(e => { delete e.sp; }); B.sp = null; B.sc.them = 0; B.energy = 9; B.sc.bases = [1,1,1];
          const c = mkCard('dwf_axe'); c.sk = 1; B.hand.unshift(c); B.P.st.str = 8; playCard(0, B.enemies[0].uid);
          B.enemies.forEach(e => { e.hp = 0; e.dead = true; }); B.over = 'win'; sportFinal(); finishFight(); })()""")
        await pg.wait_for_function("!!RUN.panel && !!RUN.panel.goals")
        r = await pg.evaluate("[RUN.panel && RUN.panel.goals, RUN.panel && RUN.panel.potg, RUN.fans, RUN.goals[0].map(g => g.id + ':' + (g.tier || 0) + ':' + g.done), B.sc.us, B.sc.them, GOALS.clean.pay[0]]")
        print('goals hit:', r[0], '| play of the game:', r[1], '| fans:', r[2], '| goals:', r[3])
        pay = r[6]
        check(r[4] == 4 and r[5] == 0, 'the game is won 4-0', r[4:6])
        check(r[0] == [{'id': 'clean', 'tier': 0, 'need': 1, 'pay': pay['n'], 't': pay['t']}], f"the shutout finishes the first tier of 'clean', and the reward screen names its pay ({pay['n']})", r[0])
        check(r[3] == ['clean:1:false', 'home:0:false'], "'clean' climbs to its second tier; 'home' isn't met yet", r[3])
        p = r[1] or {}
        check(p.get('card') == await pg.evaluate("CARDS.dwf_axe.n") and p.get('what') == 'a grand slam' and p.get('sport') == 'baseball', 'the play of the game is the grand slam, with its card', p)
        check(r[2] - fans0 > pay['v'], f"fans come from the win and the goal's {pay['v']} on top ({r[2] - fans0} in all)", [fans0, r[2]])
        # (the win's replay plays first: the screenshot waits for the reward panel itself)
        await pg.wait_for_function("!RPLAY && UI.view === 'panel'", timeout=10000)
        check(await pg.evaluate("!document.getElementById('v-panel').hidden && !!document.querySelector('#v-panel .potg')"), 'the reward panel is on screen for its screenshot, not the replay')
        await pg.screenshot(path='/tmp/goal_reward.png', clip={'x':0,'y':180,'width':1300,'height':420})
        await pg.evaluate("RUN.panel = null; showView('map'); renderMap();"); await pg.wait_for_selector('.mnode')
        await pg.screenshot(path='/tmp/goal_map.png')
        h0 = await pg.evaluate("RUN.fans = 300; RUN.panel = { t: 'shop', shop: makeShop() }; renderPanel(); RUN.maxhp")
        await pg.wait_for_selector('[data-fan=hp]'); await pg.click('[data-fan=hp]')
        s = await pg.evaluate("[RUN.fans, RUN.maxhp, FAN_STAND.find(f => f.id === 'hp').cost]")
        print('after fan stand:', s)
        check(s[0] == 300 - s[2] and s[1] == h0 + 3, f'the fan stand\'s Fan favourite costs {s[2]} fans and gives 3 max HP', {'fans': s[0], 'maxhp': [h0, s[1]]})
        # soccer counts for the goals like any scored sport: a clean-sheet win is 'clean', and it is a new sport for 'variety'
        sg = await pg.evaluate("[GOALS.clean.count({ won: true, them: 0, sport: 'soccer' }), GOALS.clean.count({ won: true, them: 1, sport: 'soccer' })]")
        check(sg == [1, 0], "soccer counts for 'clean': a clean-sheet win does, a goal against doesn't", sg)
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
