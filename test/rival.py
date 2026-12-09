# The run's rival club (issue #127, phase 1). Every run is given one rival club, one of the eight and never your own,
# drawn from the run's seed (so a daily gives everyone the same rival). Each act's rival room fields that club: the
# act's elite in the club's colours and under its name, with its captain's line in the log and its motto said once the
# banner is down. The map legend, the rival room's label and the run bar name the club. A run saved before the rival
# club (no RUN.rival) still loads, at the map and mid-fight, and is given one. The Realm, which starts Sudden Death
# matches with type 'rival' and has no acts, gives none and reads none: a trap on RUN.rival counts every read through a
# whole Realm rival match.
# Rooms are entered the ordinary way (enterNode on each act's map). Asserts; exits nonzero on failure.
# Screenshot (looked at, not asserted): /tmp/rival-map.png, the map legend and the run bar.
import asyncio, json, sys, subprocess, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import GAME_URL, REALM_URL, GAME_BUILD, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

# each act's rival room, entered from the map as a player would: who it fields and how
ACTS = """((seed, club) => {
  if (club === 'free') newRun('free', [0, 1, 2], genDraftClass(), 'icepack', seed); else newRun(club, [0, 1, 2], undefined, undefined, seed); RUN.path = []; const rv = RUN.rival && RUN.rival.club, out = { rv, acts: [] };
  for (let a = 0; a < 3; a++) {
    RUN.act = a; RUN.map = genMap(a); RUN.pos = null; B = null;
    const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival');
    if (!n) { out.acts.push(null); continue; }
    enterNode(n.k);
    const e0 = B.enemies[0], say = A.ent[e0.uid] && A.ent[e0.uid].say;
    out.acts.push({ type: B.type, ids: RUN.pending.ids, elite: ENCOUNTERS[a].elite.some(x => x.join() === RUN.pending.ids.join()),
      teams: B.enemies.map(e => e.team && e.team.short), cols: B.enemies.map(e => e.team && e.team.color), names: B.enemies.map(e => e.n),
      log: B.log.map(l => l.t), say: say ? say.text : null, plain: JSON.stringify(JSON.parse(JSON.stringify(B))) === JSON.stringify(B) });
    B.over = 'win'; RUN.pending = null; RUN.battle = null;
  }
  return out;
})"""

async def main():
    subprocess.run(GAME_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errs = []
        pg = await b.new_page(viewport={'width': 1300, 'height': 950})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        CLUB_IDS = await pg.evaluate("CLUB_IDS")

        # ---------- the club: one of the eight, never yours, from the seed ----------
        r = await pg.evaluate("""(() => {
          const own = [...CLUB_IDS, 'free'], bad = [], seen = {}, again = [];
          for (let s = 1; s <= 40; s++) for (const c of own) {
            newRun(c, [0, 1, 2], c === 'free' ? genDraftClass() : undefined, c === 'free' ? 'icepack' : undefined, s * 7919);
            const rv = RUN.rival && RUN.rival.club; seen[rv] = (seen[rv] || 0) + 1;
            if (!CLUB_IDS.includes(rv) || rv === c || !Array.isArray((RUN.rival || {}).games) || RUN.rival.games.length) bad.push([s, c, RUN.rival]);
            newRun(c, [0, 1, 2], c === 'free' ? genDraftClass() : undefined, c === 'free' ? 'icepack' : undefined, s * 7919);
            const rv2 = (RUN.rival || {}).club; if (rv2 !== rv) again.push([s, c, rv, rv2]);
          }
          newRun('ironmaw', [0, 1, 2]); const unseeded = RUN.rival && RUN.rival.club;
          return { bad, again, seen, unseeded };
        })()""")
        check(not r['bad'], 'every run has a rival club: one of the eight, never your own (40 seeds, all eight clubs and Free Agents)', r['bad'][:5])
        check(not r['again'], 'the same seed and club give the same rival', r['again'][:5])
        check(len(r['seen']) == 8, 'over 40 seeds every one of the eight clubs turns up as somebody\'s rival', r['seen'])
        check(r['unseeded'] in CLUB_IDS and r['unseeded'] != 'ironmaw', 'an unseeded run gets one too (not your own)', r['unseeded'])

        # ---------- a daily gives everyone the same rival ----------
        d = await pg.evaluate("""(() => { const out = [];
          for (const key of ['2026-03-02', '2026-07-18', '2026-11-29']) { const D = dailyOf(key); newDailyRun(key); const a = (RUN.rival || {}).club; newDailyRun(key); out.push({ key, a, b: (RUN.rival || {}).club, club: RUN.club }); }
          return out; })()""")
        check(all(x.get('a') and x['a'] == x.get('b') and x['a'] != x['club'] for x in d), 'a daily gives everyone the same rival, never the day\'s club', d)

        # ---------- each act's rival room fields that club ----------
        for seed, club in [(12345, 'ironmaw'), (777, 'frostfang'), (31337, 'free')]:
            o = await pg.evaluate(ACTS + "(%d, %s)" % (seed, json.dumps(club)))
            if not check(o.get('rv') in CLUB_IDS, f'seed {seed} ({club}): the run has a rival club', o.get('rv')): continue
            C = await pg.evaluate("(id => { const c = CLUBS[id]; return { short: c.short, color: c.color, word: c.name.split(' ')[0], name: c.name, motto: c.motto, cap: c.roster[0][0] }; })(%s)" % json.dumps(o['rv']))
            acts = o['acts']
            check(all(acts), f'seed {seed} ({club}): every act has a rival room', [a is not None for a in acts])
            acts = [a for a in acts if a]
            check(all(a['type'] == 'rival' and a['elite'] for a in acts), f'seed {seed}: each rival room is that act\'s elite pool', [a['ids'] for a in acts])
            check(all(set(a['teams']) == {C['short']} and set(a['cols']) == {C['color']} for a in acts), f'seed {seed}: the club holds across all three acts: {C["name"]} colours on every enemy', [a['teams'] for a in acts])
            check(all(all(n.startswith(C['word'] + ' ') for n in a['names']) for a in acts), f'seed {seed}: every rival enemy plays under the club\'s name ({C["word"]} ...)', [a['names'] for a in acts])
            check(all(f'{C["cap"]}, captain of the {C["name"]}: "{C["motto"]}"' in a['log'] for a in acts), f'seed {seed}: the captain\'s line is in each rival game\'s log', [a['log'][:2] for a in acts])
            check(all(a['say'] == C['motto'] for a in acts), f'seed {seed}: the rival says the club motto once the banner is down', [a['say'] for a in acts])
            check(all(a['plain'] for a in acts), f'seed {seed}: the battle state stays plain JSON', None)
        # an elite room is untouched: the act's own team, no club name
        el = await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2], undefined, undefined, 99); RUN.path = []; beginFight({ ids: ['gorlak'], type: 'elite', sport: 'baseball' });
          return { team: B.enemies[0].team.short, n: B.enemies[0].n, act: ACTS[0].team.short }; })()""")
        check(el['team'] == el['act'] and el['n'] == 'Gorlak the Fastballer', 'an elite room is as it was: the act\'s team, its own name', el)

        # ---------- the map legend, the rival room's label and the run bar name the club ----------
        m = await pg.evaluate("""(() => { B = null; newRun('ironmaw', [0, 1, 2], undefined, undefined, 12345); RUN.path = []; showView('map'); renderMap(); renderRunBar();
          const c = CLUBS[(RUN.rival || {}).club] || { name: '?', short: '?' }, n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'), g = n && document.querySelector(`[data-node="${n.k}"]`);
          const rb = document.querySelector('#runbar .stat.rival');
          return { name: c.name, short: c.short, legend: document.querySelector('#v-map .legend').textContent, label: g && g.getAttribute('aria-label'), tip: g && g.getAttribute('data-tip'),
            bar: rb && [...rb.children].map(x => x.textContent.trim()).join(' '), barTip: rb && rb.getAttribute('data-tip') }; })()""")
        check(f"your rival this run, the {m['name']}" in m['legend'], 'the map legend names the rival club', m['legend'][:300])
        check(m['label'] and f"against the {m['name']}" in m['label'] and m['tip'] and m['name'] in m['tip'], 'the rival room\'s label and tip name the club', [m['label'], (m['tip'] or '')[:120]])
        check(m['bar'] == f"Rival {m['short']}" and m['name'] in (m['barTip'] or ''), 'the run bar names the rival club', [m['bar'], m['barTip']])
        await pg.screenshot(path='/tmp/rival-map.png')
        print('screenshot: /tmp/rival-map.png (map legend and run bar)')

        # ---------- a run saved before the rival club still loads, and is given one ----------
        o1 = await pg.evaluate("""(() => { newRun('cragspire', [0, 1, 2], undefined, undefined, 4242); RUN.path = []; const want = (RUN.rival || {}).club; delete RUN.rival; saveRun();
          return { want, saved: 'rival' in JSON.parse(localStorage.getItem(pkey('sd-run'))) }; })()""")
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        r1 = await pg.evaluate("""(() => { TIPS_SEEN.push(...Object.keys(TIPS)); const s = loadRun(); const had = !!s && 'rival' in s; resumeRun(s);
          return { had, club: RUN.rival && RUN.rival.club, games: RUN.rival && RUN.rival.games, view: UI.view, legend: document.querySelector('#v-map .legend') ? document.querySelector('#v-map .legend').textContent : '' }; })()""")
        check(not o1['saved'] and not r1['had'] and r1['view'] == 'map', 'an old save (no RUN.rival) loads at the map', [o1, r1['view']])
        check(r1['club'] == o1['want'] and r1['games'] == [] and (await pg.evaluate("(CLUBS[(RUN.rival || {}).club] || {}).name") or '?') in r1['legend'], 'and is given its seed\'s rival club, named in the legend', [r1['club'], o1['want']])
        # unseeded and old: the same club every time it is resumed (from its start time), until it is saved with one
        r2 = await pg.evaluate("""(() => { newRun('mirewood', [0, 1, 2]); RUN.path = []; delete RUN.rival; delete RUN.seed; saveRun(); const raw = localStorage.getItem(pkey('sd-run'));
          const a = (resumeRun(JSON.parse(raw)), (RUN.rival || {}).club), b2 = (resumeRun(JSON.parse(raw)), (RUN.rival || {}).club); return { a, b: b2 }; })()""")
        check(r2.get('a') in CLUB_IDS and r2['a'] == r2.get('b') and r2['a'] != 'mirewood', 'an old unseeded save gets the same rival each time it is resumed', r2)
        # mid-fight: an old save in the middle of a rival game comes back as it was saved
        o3 = await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2], undefined, undefined, 5150); RUN.path = []; delete RUN.rival;
          const enc = rollEncounter('rival', 'hockey'); RUN.pending = enc; beginFight(enc); A.banner = null; const ok = snapBattle();
          return { ok, names: B.enemies.map(e => e.n), hp: B.enemies.map(e => e.hp), turn: B.turn }; })()""")
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        r3 = await pg.evaluate("""(() => { TIPS_SEEN.push(...Object.keys(TIPS)); const s = loadRun(); const had = 'rival' in s; resumeRun(s);
          return { had, view: UI.view, type: B && B.type, names: B.enemies.map(e => e.n), hp: B.enemies.map(e => e.hp), turn: B.turn, club: RUN.rival && RUN.rival.club }; })()""")
        check(o3['ok'] and not r3['had'] and r3['view'] == 'fight' and r3['type'] == 'rival' and r3['names'] == o3['names'] and r3['hp'] == o3['hp'],
              'an old save in the middle of a rival game resumes the fight as it was saved', [o3, r3])
        check(all(n.startswith('Rival ') for n in o3['names']) and r3.get('club') in CLUB_IDS, 'that game kept the old look, and the run has a rival club from the next act\'s room on', [o3['names'], r3['club']])
        check(not errs, 'no page errors in Sudden Death', errs[:5])
        await pg.close()

        # ---------- the Realm: no rival club, and none read, through a whole rival match ----------
        rerrs = []
        pg = await b.new_page(viewport={'width': 1280, 'height': 800})
        pg.on('pageerror', lambda e: rerrs.append(str(e)))
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof wStart === 'function' && typeof startMatch === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"):
            await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        st = await pg.evaluate("({ has: 'rival' in RUN, club: RUN.club })")
        check(not st['has'], 'a new Realm journey has no RUN.rival', st)
        club = await pg.evaluate("Object.values(WG.rivals || {})[0] || CLUB_IDS.find(c => c !== RUN.club)")
        await pg.evaluate("""(club) => { window.__rivReads = 0; Object.defineProperty(RUN, 'rival', { get() { window.__rivReads++; return undefined; }, set(v) { window.__rivSet = v; }, configurable: true, enumerable: false });
          WG.grace = 99; startMatch({ type: 'rival', tier: 1, card: false, name: 'Them', world: { kind: 'event', ref: { rival: club }, region: 'plains' } }); }""", club)
        await pg.wait_for_function("UI.view === 'fight' && !!B && !!RUN.pending")
        mid = await pg.evaluate("({ type: B.type, reads: window.__rivReads, set: window.__rivSet === undefined ? null : window.__rivSet, names: B.enemies.map(e => e.n), log: B.log.map(l => l.t).filter(t => /captain of the/.test(t)) })")
        check(mid['type'] == 'rival' and mid['reads'] == 0 and mid['set'] is None, 'a Realm rival match starts without reading or setting RUN.rival', mid)
        check(all(n.startswith('Rival ') or not any(n.startswith(w + ' ') for w in ['Ironmaw', 'Mirewood', 'Gallowmere', 'Cragspire', 'Frostfang', 'Duskhollow', 'Rattlebone', 'Bramblegate']) for n in mid['names']) and not mid['log'],
              'and its enemies wear no Sudden Death rival club\'s name, and no captain\'s line', mid)
        await pg.evaluate("RUN.maxhp = Math.max(RUN.maxhp, 400); RUN.hp = 300; for (const e of alive()) e.hp = Math.min(e.hp, 4)")
        over = await pg.evaluate("""(() => { let g = 0; while (B && !B.over && g++ < 60) { let k = 0; while (B.phase === 'player' && !B.over && k++ < 30) { const i = B.hand.findIndex(c => canPlay(c) && def(c).type === 'atk'); if (i < 0) break; playCard(i, B.enemies.indexOf(alive()[0])); } if (B.over) break; runSteps(endTurn()); } return B.over; })()""")
        await pg.evaluate("consumeFx(); renderFightHUD(); finishFight()")
        await pg.wait_for_function("!RPLAY && !!document.getElementById('bCont')", timeout=20000)
        await pg.click('#bCont')
        await pg.wait_for_function("UI.view === 'world' && !RUN.pending")
        end = await pg.evaluate('''(() => { const n = window.__rivReads; delete RUN.rival; saveRun(); const raw = localStorage.getItem(pkey('sd-realm')) || '', sv = JSON.parse(raw || '{}');
          return { reads: n, set: window.__rivSet === undefined ? null : 1, has: 'rival' in RUN, saved: !!(sv.RUN && 'rival' in sv.RUN), savedLen: raw.length }; })()''')
        check(over == 'win' and end['reads'] == 0 and end['set'] is None, 'through the whole Realm rival match and back to the world, RUN.rival is never read or set', [over, end])
        check(not end['has'] and not end['saved'] and end['savedLen'] > 0, 'and the Realm save has no Sudden Death rival club', end)
        check(not rerrs, 'no page errors in the Realm', rerrs[:5])
        await b.close()
    print('FAILS:', len(FAILS))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
