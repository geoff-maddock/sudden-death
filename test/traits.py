# Elite traits (the scouting report): every elite room on the map has a trait, its tooltip shows on hover, and each
# trait does what its card says to the same elite fight and pays what it says on the same reward (a seeded run, so the
# fight and the reward's rolls are the same with or without a trait). Screenshot: /tmp/traits_map.png.
# Asserts; exits nonzero on failure.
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
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof ELITE_TRAITS !== 'undefined'")
        await pg.evaluate("localStorage.setItem('sd-tips', JSON.stringify(Object.keys(TIPS))); TIPS_SEEN.push(...Object.keys(TIPS)); newRun('cragspire',[0,1,2], undefined, undefined, 4242); RUN.path=[]; showView('map'); renderMap();")
        await pg.wait_for_selector('.mnode[data-tip]')
        # (a seeded map, so it always has elite rooms to look at)
        n = await pg.evaluate("Object.values(RUN.map.nodes).filter(n => n.t === 'elite').map(n => n.trait)")
        print('elites on map:', n)
        known = await pg.evaluate("Object.keys(ELITE_TRAITS)")
        check(len(n) > 0 and all(t in known for t in n), 'every elite room on the map has a trait', n)
        el = pg.locator('.mnode[data-tip]').first
        await el.scroll_into_view_if_needed(); await el.hover(); await pg.wait_for_timeout(400)
        await pg.screenshot(path='/tmp/traits_map.png')
        # each trait applies and pays, against the same elite fight with none (a seeded run: the same enemies, and the
        # reward drawn from the room's run stream, with the fight over, so a trait's own rolls in the fight don't move it)
        r = await pg.evaluate("""(() => { const out = {}; let enc0 = null;
          for (const t of [null].concat(Object.keys(ELITE_TRAITS))) { newRun('ironmaw', [0,1,2], undefined, undefined, 4242); RUN.path = [];
            const enc = rollEncounter('elite'); enc0 = enc0 || JSON.stringify(enc.ids); enc.trait = t; beginFight(enc); B.enemies.forEach(e => { delete e.sp; }); B.sp = null;
            const e = B.enemies[0], o = { ids: JSON.stringify(enc.ids), str: sv(e,'str'), blk: e.block, hp: e.hp, max: e.max, weak: sv(e,'weak'), vuln: sv(e,'vuln'), slimed: B.draw.concat(B.hand).filter(c => c.id === 'slimed').length };
            B.turn = 2; fire('turnStart'); o.str2 = sv(e, 'str');
            B.enemies.forEach(x => { x.hp = 0; x.dead = true; }); B.over = 'win'; B.sc.win = false; const rw = combatRewards();
            o.reward = { gold: rw.gold, cards: rw.cards.length, tonic: rw.tonic, trait: rw.trait || null }; out[t || 'none'] = o; }
          return out; })()""")
        for k, v in r.items(): print(k, v)
        z = r.pop('none'); same = all(v['ids'] == z['ids'] for v in r.values())
        check(same, 'every trait is tried on the same elite fight', {k: v['ids'] for k, v in r.items()})
        exp = {
            'enraged': lambda v: v['str'] == z['str'] + 2 and v['reward']['cards'] == z['reward']['cards'] + 1 and v['reward']['gold'] == z['reward']['gold'],
            'armored': lambda v: v['blk'] == z['blk'] + 20 and v['reward']['gold'] == z['reward']['gold'] + 30 and v['reward']['cards'] == z['reward']['cards'],
            'hulking': lambda v: v['max'] == round(z['max'] * 1.3) and v['hp'] == v['max'] and bool(v['reward']['tonic']) and v['reward']['gold'] == z['reward']['gold'],
            'dirty': lambda v: v['slimed'] == z['slimed'] + 2 and v['reward']['gold'] == z['reward']['gold'] + 35,
            'veteran': lambda v: v['str'] == z['str'] and v['str2'] == z['str2'] + 1 and v['reward']['cards'] == z['reward']['cards'] + 1 and v['reward']['gold'] == z['reward']['gold'] + 20,
            'rattled': lambda v: v['weak'] == z['weak'] + 2 and v['vuln'] == z['vuln'] + 1 and v['reward']['gold'] == z['reward']['gold'] and v['reward']['cards'] == z['reward']['cards'],
        }
        check(sorted(exp) == sorted(r), 'every trait in ELITE_TRAITS is checked here', sorted(r))
        for t, v in r.items():
            desc = await pg.evaluate("(t) => ELITE_TRAITS[t].desc + ' ' + ELITE_TRAITS[t].pay", t)
            check(t in exp and exp[t](v) and v['reward']['trait'] == t, f'{t}: {desc}', {'with': v, 'without': z})
        check(not errs, 'no page errors', errs[:10])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
