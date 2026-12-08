# Sudden Death's text points the right way (issue #129, phase 4). Asserts:
#   - the win screen names the Act 3 boss this run drew and beat (the Ash Baron, Vharokk or the Mirror Coach), not
#     always the Commissioner of the Pit, by a short name: the exact sentence for each of the three (review 4);
#   - the title screen's blurb, the page's meta description and the README name no one Act 3 boss (review 4), nor do
#     How to play's line about the bottom of the Pit or the title art's label (review 5);
#   - a forfeited daily reads "Forfeited" in the Daily tab, as it does on the board (not "Abandoned"); an abandoned one
#     (started, then the save replaced) still reads "Abandoned";
#   - the map's legend doesn't promise a rival in every act (about 3% of Act 1 maps have none).
# Exits nonzero on failure.
import asyncio, json, os, subprocess, sys
from paths import ROOT, GAME_URL, GAME_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

async def main():
    subprocess.run(GAME_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1200, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof showEnd === 'function' && UI.screen === 'title'")

        # the win screen, for each of Act 3's bosses
        w = await pg.evaluate("""(() => ENCOUNTERS[2].boss.map(id => { newRun('ironmaw', [0, 1, 2]); RUN.act = 2; RUN.bossIds = [null, null, id]; B = null;
          showEnd('win'); const lede = (document.querySelector('#scr-end .lede') || {}).textContent || ''; return { id, name: ENEMIES[id].n, lede }; }))()""")
        bad = [x for x in w if x['name'].replace('The ', '', 1).split(',')[0] not in x['lede']]
        check(len(w) == 3 and not bad, 'the win screen names the Act 3 boss you beat, for each of the three', bad or w)
        check(all('Commissioner' not in x['lede'] for x in w), 'no win says Commissioner of the Pit', [x['lede'] for x in w])
        want = {'baron': 'beat the Ash Baron at the bottom of the Pit.', 'wyrm': 'beat Vharokk at the bottom of the Pit.', 'mirror': 'beat the Mirror Coach at the bottom of the Pit.'}
        club = await pg.evaluate("CLUBS.ironmaw.name")
        off = [x['lede'] for x in w if not x['lede'].startswith(f"{club} {want.get(x['id'], '?')} ")]
        check(len(w) == 3 and not off, 'the win sentence for each Act 3 boss reads cleanly ("beat the Ash Baron at the bottom of the Pit.")', off)

        # the title blurb, the meta description and the README: no one boss
        t = await pg.evaluate("""(() => { const names = ENCOUNTERS[2].boss.flatMap(id => ENEMIES[id].n.split(',').map(s => s.trim().replace(/^The /, '')));
          const blurb = [...document.querySelectorAll('#scr-title p, .title p')].map(p => p.textContent).join(' '), meta = (document.querySelector('meta[name=description]') || {}).content || '';
          renderHelp(); const help = (document.getElementById('pg-help') || {}).textContent || '';
          const bottom = help.split(/(?<=\\.)\\s+/).filter(x => /bottom of/.test(x)).join(' ');
          const aria = (document.getElementById('tcv') || { getAttribute: () => '' }).getAttribute('aria-label') || '';
          return { names, blurb, meta, bottom, aria }; })()""")
        readme = open(os.path.join(ROOT, 'README.md')).read()
        named = [f'{where}: {n}' for where, txt in (('title', t['blurb']), ('meta', t['meta']), ('README', readme)) for n in t['names'] if n in txt]
        check(t['blurb'] and 'bottom of the Pit' in t['blurb'] and not named, 'the title blurb, meta description and README name no one Act 3 boss', named or t)
        named = [f'{where}: {n}' for where, txt in (('How to play', t['bottom']), ('title art', t['aria'])) for n in t['names'] if n in txt]
        check(t['bottom'] and t['aria'] and not named, 'How to play\'s line about the bottom of the Pit and the title art\'s label name no one Act 3 boss', named or {'bottom': t['bottom'], 'aria': t['aria']})

        # the daily: forfeited, abandoned
        d = await pg.evaluate("""(() => ({ quit: dailyResult('2026-11-01', { st: 'quit', act: 1, floor: 4 }, null),
          gone: dailyResult('2026-11-01', { st: 'on' }, null), lose: dailyResult('2026-11-01', { st: 'lose', act: 0, floor: 2 }, null),
          board: BOARD.fmt.sd({ st: 'quit', act: 1, floor: 4, score: 10 }) }))()""")
        check(d['quit'].startswith('Forfeited in act 2, floor 5') and d['board'].startswith('Forfeited in act 2, floor 5'), 'a forfeited daily reads "Forfeited" in the Daily tab, as on the board', d)
        check(d['gone'] == 'Abandoned' and d['lose'].startswith('Lost in act 1'), 'an abandoned daily still reads "Abandoned", a lost one "Lost"', d)

        # the map legend
        lg = await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2]); RUN.path = []; showScreen('run'); renderMap(); const el = [...document.querySelectorAll('#v-map .legend div')].find(x => /Rival/.test(x.textContent)); return el ? el.textContent : ''; })()""")
        check(lg and not lg.startswith('Rival. One per act') and 'One per act' not in lg, 'the map legend doesn\'t promise a rival in every act', lg)

        check(not errs, 'no page errors', errs[:5])
        await b.close()
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
