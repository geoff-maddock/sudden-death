# Player stats: two bot runs, then their season log adds up (each player's damage totals the run's damage, one player of
# the game a game, every card's owner on the team or signed on the way), the end screen and the stats modal chart it, and the record book's
# careers open. Screenshots: /tmp/st_*.png. Asserts; exits nonzero on failure.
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
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width':1300,'height':1100})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof seasonTotals === 'function'")
        await pg.add_script_tag(path=ROOT + '/test/lab.js')
        r = await pg.evaluate("""(() => { const out = [];
          for (let i = 0; i < 2; i++) { const l = LABRUN({route:'balanced'}); LAB = false; const T = seasonTotals(RUN.games);
            const owners = [...new Set(RUN.deck.map(c => c.own || '-'))];
            out.push({ res: l.result, games: RUN.games.length, totals: T, party: RUN.party.map(p => p.kind), kinds: runKinds(), owners, dmgStat: RUN.stats.dmg, sumD: Object.values(T).reduce((s,o)=>s+o.d,0),
              mvp: Object.values(T).reduce((s, o) => s + o.mvp, 0) });
            recordRun(l.result === 'win' ? 'win' : 'lose'); }
          return out; })()""")
        for i, x in enumerate(r):
            print(json.dumps(x)[:300])
            check(x['games'] > 0 and all(k in x['totals'] for k in x['party']), f'run {i + 1}: a season log with a line for each of the three players ({x["games"]} games)', {k: x[k] for k in ('games', 'party')})
            check(x['sumD'] == x['dmgStat'], f"run {i + 1}: the players' damage adds up to the run's damage ({x['dmgStat']})", {k: x[k] for k in ('sumD', 'dmgStat')})
            check(x['mvp'] == x['games'], f'run {i + 1}: one player of the game each game', {k: x[k] for k in ('mvp', 'games')})
            check(all(o in x['kinds'] or o == '-' for o in x['owners']), f"run {i + 1}: every card's owner is on the team, signed on the way, or nobody", {k: x[k] for k in ('owners', 'kinds')})
        await pg.evaluate("showEnd(RUN.over)")
        await pg.wait_for_function("UI.screen === 'end'")
        check(await pg.evaluate("!!document.querySelector('#endStats [data-metric]')"), 'the end screen charts the player stats')
        await pg.screenshot(path='/tmp/st_end.png', full_page=True)
        await pg.evaluate("showStats(RUN.games, RUN.party, CLUBS[RUN.club].short, 'Player stats this run')")
        await pg.wait_for_selector('#modalBox [data-metric=p]')
        await pg.screenshot(path='/tmp/st_modal.png')
        await pg.click('#modalBox [data-metric=p]')
        check(await pg.evaluate("document.querySelector('#modalBox [data-metric=p]').getAttribute('aria-pressed') === 'true'"), "the stats modal switches to another stat when it's pressed")
        await pg.screenshot(path='/tmp/st_modal_p.png')
        await pg.evaluate("document.getElementById('modal').hidden = true; showPage('rec')")
        await pg.wait_for_selector('[data-career]')
        n = await pg.evaluate("document.querySelectorAll('[data-career]').length")
        check(n >= 3, f'the record book lists careers ({n} players)', n)
        await pg.screenshot(path='/tmp/st_rec.png', full_page=True)
        await pg.click('[data-career]')
        await pg.wait_for_function("!document.getElementById('modal').hidden")
        check(True, "a player's career opens")
        await pg.screenshot(path='/tmp/st_career.png')
        sd = await pg.evaluate('window.__sdErrs')
        check(not errs and sd == [], 'no page errors', {'page': errs[:5], 'game': sd})
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
