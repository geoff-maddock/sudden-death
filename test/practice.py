# Practice (★) and the published schedule: every fight room on the map has its sport, and entering a room plays it; a
# practiced card plays the game better (hockey: the same 10-damage hit scores a goal practiced and is saved plain;
# baseball: the same single becomes a double); and the locker room practices a card. Screenshots: /tmp/sched_map.png,
# /tmp/practice_pick.png. Asserts; exits nonzero on failure.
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof scheduleCounts === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('ironmaw',[0,1,2]); RUN.path=[]; showView('map'); renderMap();")
        await pg.wait_for_selector('.mnode')
        sched = await pg.evaluate("[Object.values(RUN.map.nodes).filter(n => ['fight','elite','rival'].includes(n.t)).every(n => n.sport), scheduleCounts().map(x => x.join(':')).join(' ')]")
        print('every fight room has a sport:', sched[0], '|', sched[1])
        check(sched[0] is True and bool(sched[1]), 'every fight room on the map has its sport, and the schedule counts them', sched)
        await pg.screenshot(path='/tmp/sched_map.png')
        # entering a room plays its published sport
        played = await pg.evaluate("(() => { const n = Object.values(RUN.map.nodes).find(n => n.r === 0); const e = rollEncounter('normal', n.sport); return [n.sport, e.sport]; })()")
        check(played[0] and played[0] == played[1], "entering a room plays the sport it's published with", played)
        # practiced cards score better. (No enemy sport perk: a Stopper makes scoring harder, and would hide practice.)
        r = await pg.evaluate("""(() => { const out = {}; const noPerk = () => { B.enemies.forEach(e => { delete e.sp; }); B.sp = null; };
          for (const sk of [0, 1]) { newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.deck.forEach(c => c.sk = sk); startCombat(['lb'], 'normal', 'hockey'); noPerk(); B.energy = 9; B.enemies[0].block = 0; const c = mkCard('check'); c.sk = sk; B.hand.unshift(c); B.P.st.str = 4; playCard(0, B.enemies[0].uid); out['hockey sk' + sk] = B.sc.us; }
          for (const sk of [0, 1]) { newRun('ironmaw',[0,1,2]); RUN.path=[]; startCombat(['lb'], 'normal', 'baseball'); noPerk(); B.energy = 9; B.enemies[0].block = 0; const c = mkCard('check'); c.sk = sk; B.hand.unshift(c); playCard(0, B.enemies[0].uid); out['baseball sk' + sk] = B.sc.bases.join(''); }
          return out; })()""")
        print('practice effect:', r)
        check(r['hockey sk0'] == 0 and r['hockey sk1'] == 1, 'hockey: the same 10-damage hit is saved plain and scores a goal practiced (9+)', r)
        check(r['baseball sk0'] == '100' and r['baseball sk1'] == '010', 'baseball: the same single goes one base further practiced (a double)', r)
        # practice at the locker room
        await pg.evaluate("newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.panel = { t: 'rest' }; renderPanel();")
        await pg.wait_for_selector('#rPractice'); await pg.click('#rPractice'); await pg.wait_for_selector('#modalBox .card')
        await pg.screenshot(path='/tmp/practice_pick.png')
        await pg.locator('#modalBox .card').first.click()
        try: await pg.wait_for_function("RUN.deck.some(c => c.sk)", timeout=5000)
        except Exception: pass
        n = await pg.evaluate("RUN.deck.filter(c => c.sk).length")
        check(n == 1, 'the locker room practices the card you pick', n)
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
