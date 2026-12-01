# Trouble: enemy sport perks and high-stakes rooms. Maps carry stakes only on fight rooms, more each act; each perk does
# what it says (Ace's scores count double, a Stopper's goal line moves up 3, Clutch doubles their hits that score from
# turn 3), in soccer too; a Grudge match lost puts a Pulled Hamstring in the deck; a Side bet won pays 40. Screenshot:
# /tmp/perk.png (an Ace on the field in a Bloodsport). Asserts; exits nonzero on failure.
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':950})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof STAKES !== 'undefined'")
        r = await pg.evaluate("""(() => { TIPS_SEEN.push(...Object.keys(TIPS)); const out = {};
          // how often maps carry stakes, per act (30 seeded runs, so the same maps every time), and only on fight rooms
          const per = [0, 0, 0]; let where = new Set(), kinds = new Set();
          for (let s = 1; s <= 30; s++) { newRun('ironmaw', [0,1,2], undefined, undefined, s * 7919); [0,1,2].forEach(a => { const st = Object.values(genMap(a).nodes).filter(x => x.stakes); per[a] += st.length; st.forEach(x => { where.add(x.t); kinds.add(x.stakes); }); }); }
          out.stakesPerMap = per.map(n => +(n / 30).toFixed(1)); out.stakesOn = [...where]; out.stakeKinds = [...kinds].every(k => !!STAKES[k]);
          // each perk does what it says (clear any perk startCombat rolled at random, and its head start)
          const fight = (perk, sport) => { newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.pending = null; startCombat(['lb','skelss'], 'normal', sport); B.enemies.forEach(e => delete e.sp); B.sp = null; B.sc.them = 0; B.enemies[0].sp = perk; return B; };
          fight('ace', 'baseball'); scoreThem(1); out.ace = B.sc.them;
          fight('stopper', 'hockey'); out.stopperGoalAt = SKT(mkCard('check')).goal; B.enemies[0].sp = null; out.plainGoalAt = SKT(mkCard('check')).goal;
          fight('clutch', 'basketball'); B.turn = 3; sportEnemyHit(5); out.clutch = B.sc.them; out.unit = SPORT_UNIT.basketball;
          fight('clutch', 'basketball'); B.turn = 2; sportEnemyHit(5); out.clutchEarly = B.sc.them;
          // soccer: a Stopper moves the goal line from 10 to 13; Clutch doubles their goals from turn 3
          fight('stopper', 'soccer'); out.soccerStopper = SKT(mkCard('check')).kick;
          fight('clutch', 'soccer'); B.turn = 3; sportEnemyHit(6); out.soccerClutch = B.sc.them;
          // stakes: lose the game in a grudge match
          newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.pending = { stakes: 'grudge' }; startCombat(['lb'], 'normal', 'hockey'); B.sc.win = false; const d0 = RUN.deck.length; const gs = settleStakes();
          out.grudge = { what: gs.what, won: gs.won, added: RUN.deck.length - d0, card: RUN.deck[RUN.deck.length - 1].id };
          newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.pending = { stakes: 'wager' }; startCombat(['lb'], 'normal', 'hockey'); B.sc.win = true; const g0 = RUN.gold; settleStakes(); out.wagerWin = RUN.gold - g0; out.wagerWant = Math.round(40 * (1 + mod('goldMult')));
          return out; })()""")
        for k, v in r.items(): print(k, v)
        sp = r['stakesPerMap']
        check(all(v > 0 for v in sp) and sp[0] < sp[2] and r['stakesOn'] == ['fight'] and r['stakeKinds'], f'maps carry stakes, only on fight rooms, more by the last act ({sp} a map)', {k: r[k] for k in ('stakesPerMap', 'stakesOn', 'stakeKinds')})
        check(r['ace'] == 2, "Ace: their score counts double (1 becomes 2)", r['ace'])
        check(r['stopperGoalAt'] == r['plainGoalAt'] + 3, f"Stopper: a goal takes 3 more damage ({r['plainGoalAt']} to {r['stopperGoalAt']})", [r['plainGoalAt'], r['stopperGoalAt']])
        check(r['clutch'] == 2 * r['unit'] and r['clutchEarly'] == r['unit'], 'Clutch: from turn 3 their hits that score count double (not before)', {k: r[k] for k in ('clutch', 'clutchEarly', 'unit')})
        check(r['soccerStopper'] == 13, "soccer: a Stopper moves the goal line from 10 to 13", r['soccerStopper'])
        check(r['soccerClutch'] == 2, 'soccer: Clutch doubles their goals from turn 3', r['soccerClutch'])
        g = r['grudge']
        check(not g['won'] and g['added'] == 1 and g['card'] == 'injury' and 'Pulled Hamstring' in g['what'], 'a Grudge match lost puts a Pulled Hamstring in the deck, and says so', g)
        check(r['wagerWin'] == r['wagerWant'], f"a Side bet won pays {r['wagerWant']} gold", [r['wagerWin'], r['wagerWant']])
        # visual: an Ace on the field, and stakes on the map
        await pg.evaluate("newRun('ironmaw',[0,1,2]); RUN.path=[]; RUN.pending = { stakes: 'brutal' }; beginFight({ ids: ['lb','skelss'], type: 'elite', sport: 'hockey', stakes: 'brutal' }); B.enemies[0].sp = 'ace';")
        await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player'")
        await pg.wait_for_timeout(1500); await pg.evaluate("A.banner = null"); await pg.wait_for_timeout(200)
        check(await pg.evaluate("B.stakes === 'brutal' && B.enemies[0].sp === 'ace' && enemyTip(B.enemies[0]).includes(SPORT_PERKS.ace.n)"), "a Bloodsport fight with an Ace: the perk is on the enemy's tooltip")
        await pg.screenshot(path='/tmp/perk.png', clip={'x':55,'y':200,'width':1190,'height':560})
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
