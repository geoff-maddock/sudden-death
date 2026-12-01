# Every enemy's every move, with and without a planned move: its intent, its intent's words and its tooltip all
# render without throwing (issue: a tooltip name collision once broke them), and every op of every move is said in
# words on the tooltip ("It will ..."; the bosses' own moves once said nothing). Asserts; exits nonzero on failure.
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

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof ENEMIES !== 'undefined' && typeof intentInfo === 'function'")
        r = await pg.evaluate('''(() => { const bad = [], unsaid = []; let n = 0, foes = 0; newRun('mirewood',[0,1,4]); RUN.path=[];
          for (const id of Object.keys(ENEMIES)) { foes++; RUN.act = 0; startCombat([id], ENEMIES[id].boss ? 'boss' : 'normal', 'hockey'); B.lt = { atk: 3, skl: 2, pow: 1, blk: 20, top: 25, dmg: 40 };
            const e = B.enemies.find(x => x.id === id) || B.enemies[0];
            for (const k of Object.keys(ENEMIES[id].moves)) { e.intent = k; for (const plan of [null, 1]) { e.plan = plan ? planOps(e) : undefined; n++;
              try { const info = intentInfo(e), desc = intentDesc(e), tip = enemyTip(e); if (!info || !desc || !tip) bad.push(id + '.' + k + ': empty ' + JSON.stringify([!!info, !!desc, !!tip])); } catch (x) { bad.push(id + '.' + k + ': ' + x.message); } }
              // each op on its own has words (a move's ops are joined with ', then ')
              for (const op of planOps(e)) { e.plan = [op]; try { if (!intentDesc(e)) unsaid.push(id + '.' + k + ': ' + op[0]); } catch (x) { unsaid.push(id + '.' + k + ': ' + op[0] + ' ' + x.message); } }
              e.plan = undefined; } }
          // a cleanse names what it shakes off by the statuses' own names (it once said Poison for Plague)
          const z = B.enemies[0]; z.plan = [['cleanse']]; const cl = intentDesc(z); z.plan = undefined;
          return { bad, unsaid: [...new Set(unsaid)], n, foes, all: Object.keys(ENEMIES).length, cleanse: cl, names: BOSS_CLEANSE.map(k => ST[k].n) }; })()''')
        check(r['foes'] == r['all'] and r['n'] >= 2 * r['all'], f"every enemy ({r['all']}) and each of its moves is checked ({r['n']} intents, planned and not)", r)
        check(r['bad'] == [], 'every intent, its words and its tooltip render, and none is empty', r['bad'][:20])
        check(r['unsaid'] == [], 'every op of every move is said in words on its tooltip', r['unsaid'][:20])
        check(all(n in r['cleanse'] for n in r['names']) and 'Poison' not in r['cleanse'], f"a boss's cleanse names the statuses by their own names ({r['cleanse']})", r)
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
