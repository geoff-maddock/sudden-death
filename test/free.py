# Free agents (the open draft): pick three players from the draft class and a trophy, and the run starts with those
# players, that trophy and each player's signature card, and a room's fight starts; then bot runs as free agents play
# through to a result and go into the record book as free agents. (Issue #131) A won bot run ends on the last act
# with the score the game would record, as a won game does, so the fight screen it leaves behind still draws (it
# used to end past the last act, and the next frame threw in arenaBG). Screenshots: /tmp/free_*.png.
# Asserts; exits nonzero on failure.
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':1000})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_selector('#bNew')
        await pg.click('#bNew'); await pg.click('[data-mode=free]'); await pg.wait_for_selector('[data-relic=lantern]')
        await pg.click('[data-relic=lantern]')
        for i in [3, 10, 17]: await pg.click(f'[data-pi="{i}"]')
        want = await pg.evaluate("[3, 10, 17].map(i => DR.cls[i][0] + ':' + DR.cls[i][1])")
        await pg.screenshot(path='/tmp/free_draft.png', full_page=True)
        await pg.click('#bGo'); await pg.wait_for_function("UI.view === 'map' && !!document.querySelector('.mnode.can')")
        r = await pg.evaluate("[RUN.club, RUN.party.map(p=>p.n+':'+p.kind), RUN.relics, RUN.deck.map(c=>c.id).slice(-3), RUN.party.map(p => SIG[p.kind])]")
        print(r)
        check(r[0] == 'free' and r[1] == want, 'the run is a free-agent team of the three picked from the draft class', {'got': r[1], 'want': want})
        check(r[2] == ['lantern'], 'with the trophy picked', r[2])
        check(sorted(r[3]) == sorted(r[4]), "and each player's signature card", {'deck': r[3], 'sig': r[4]})
        await pg.locator('.mnode.can').first.dispatch_event('click')
        await pg.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player'", timeout=15000)
        check(True, "a free-agent team's first room starts a fight")
        await pg.screenshot(path='/tmp/free_fight.png')
        # bot runs as free agents, start to finish, then the record book
        await pg.add_script_tag(path=ROOT + '/test/lab.js')
        r = await pg.evaluate("""(() => { const out = []; for (let i = 0; i < 3; i++) { const l = LABRUN({ free: true }); LAB = false;
            out.push({ result: l.result, club: RUN.club, party: RUN.party.length, cls: RUN.party.every(p => !!KIND_NAME[p.kind]) }); recordRun(l.result === 'win' ? 'win' : 'lose'); }
          return { out, rec: loadRecords().runs.slice(0, 3).map(x => x.club) }; })()""")
        print(r)
        check(all(x['result'] in ('win', 'lose') and x['club'] == 'free' and x['party'] == 3 and x['cls'] for x in r['out']), 'three bot runs as free agents play through to a result', r['out'])
        check(r['rec'] == ['free'] * 3, 'and go into the record book as free agents', r['rec'])
        # a won bot run (the first seed that wins on Rookie) ends where a won game does, and the screen still draws
        r = await pg.evaluate("""(() => { for (let s = 1; s <= 60; s++) { const l = LABRUN({ seed: s, free: true, diff: 0 });
            if (l.result !== 'win') { LAB = false; continue; }
            const out = { seed: s, act: RUN.act, floor: RUN.floor, last: ACTS.length - 1, floors: FLOORS, score: l.score, view: UI.view, B: !!B };
            recordRun('win'); out.game = runScore(RUN); LAB = false; return out; } return null; })()""")
        await pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        sd = await pg.evaluate('window.__sdErrs')
        if check(r is not None, 'a free-agent bot run wins on Rookie within 60 seeds', r):
            check(r['act'] == r['last'] and r['floor'] == r['floors'], 'a won bot run ends on the last act, at the boss, as a won game does', r)
            check(r['score'] == r['game'], 'and its score is the one the game records for that win', r)
            check(r['view'] == 'fight' and r['B'] and sd == [], 'the fight screen it leaves behind draws its next frames without error', {'r': r, 'game': sd})
        check(not errs and sd == [], 'no page errors', {'page': errs[:5], 'game': sd})
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
