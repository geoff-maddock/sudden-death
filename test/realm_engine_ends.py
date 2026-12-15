# Realm: engine games count where the game says they do (issue #129, phase 3).
#   - Every engine (baseball, football, boxing, basketball, hockey, golf, bowling, curling, jousting, soccer) ends
#     through wEngineEnd with its sport (a source check: no engine dispatches W_ON_END itself).
#   - A real simulated win in each engine meets a notice for its sport in the region, a notice for its ground (not the
#     Ballpark, which posts none), and the personal "win <sport> matches" quests of exactly the players who played: the
#     nine in baseball, the players with time on the field in football, basketball, hockey and soccer (not the bench
#     that never came on), the side in the others. It is played twice: in the ground's town and on the ground's own
#     walk-in map. A loss meets nothing (the team is weakened until one comes; no loss in the cap fails).
#   - Review 2: a cup game counts at its sport's ground, in that ground's region, wherever it is started; night is
#     judged at the game in every engine (baseball's clock no longer moves on before it reports).
#   - Review 4: baseball's "who played" is the finished game's box, not the Nine tab: a game saved, the nine changed
#     (one of them sat out), then resumed and won counts for the nine who took the field, and pays them (review 5):
#     full XP to everyone in the box, the player of the game's bonus, the share to the rest. In hockey and soccer a
#     player in the squad held out of the game (their row taken out of the box the settle reads, as a bench player who
#     never came on) is not counted, while the rest who played are. No console error in any of it (the engine ends
#     catch and log their errors there).
#   - The Charter Plains contract "beat Apex Athletic" is met by a league fixture against Apex at the Charter Court,
#     played on the engine, and so is the court's ground contract ("your fixture there").
#   - The GAME card at each engine ground: whenever a League fixture button is enabled, the card's alert says which
#     offers it is about (the Friendly and the Challenge), at every squad size.
#   - The home-ground sale says the Ballpark gets no league fixtures (its row, the terms, its keeper and How to play).
# Engine games are simulated, so wins are not certain: each is played until a win, up to a cap (printed).
# Asserts; exits nonzero on failure.
import asyncio, json, sys, os, re, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:700]))
    if not ok: FAILS.append(what)
    return ok

# engine sport -> (its game file, its settle function, how to start a simulated game against the local side)
ENGINES = {
    'baseball': ('w20d-ballgame.js', 'wBallSettle', "wStartBall({ club: 'local', how: 'sim' })"),
    'football': ('w44-gfgame.js', 'wGridSettle', "wStartGrid({ club: 'local', how: 'sim' })"),
    'boxing': ('w53-ringgame.js', 'wRingSettle', "(() => { const t = new Set(), m = wRingSide(t), th = wRingOpp('local', 1, t); wRingGo({ club: 'local', how: 'sim', tier: 1 }, m, th, wBX.cardAuto(m.fighters, th.fighters)); return ''; })()"),
    'basketball': ('w80-courtgame.js', 'wCourtSettle', "wStartCourt({ club: 'local', how: 'sim' })"),
    'hockey': ('w91-rinkgame.js', 'wRinkSettle', "wStartRink({ club: 'local', how: 'sim' })"),
    'golf': ('w107-linksgame.js', 'wLinksSettle', "wStartLinks({ club: 'local', how: 'sim' })"),
    'bowling': ('w116-lanesgame.js', 'wLanesSettle', "wStartLanes({ club: 'local', how: 'sim' })"),
    'curling': ('w125-shedgame.js', 'wShedSettle', "wStartShed({ club: 'local', how: 'sim' })"),
    'jousting': ('w150-listsgame.js', 'wListsSettle', "wStartLists({ club: 'local', how: 'sim' })"),
    'soccer': ('w164-pitchgame.js', 'wPitchSettle', "wStartPitch({ club: 'local', how: 'sim' })"),
}
TRIES = 60

def source_checks():
    src = os.path.join(ROOT, 'src', 'realm')
    for sport, (f, fn, _) in ENGINES.items():
        s = open(os.path.join(src, f)).read()
        m = re.search(r'\nfunction ' + fn + r'\(.*?\n}\n', s, re.S)
        body = m.group(0) if m else ''
        check(f"wEngineEnd(W, r, '{sport}')" in body, f'{sport}: {fn} ends through wEngineEnd with its sport', f)
    direct = []
    for root, _, files in os.walk(src):
        for f in files:
            if not f.endswith('.js') or f == 'w5-bridge.js': continue
            for i, line in enumerate(open(os.path.join(root, f)), 1):
                if re.search(r'const f = W_ON_END\[W\.kind\]', line): direct.append(f'{f}:{i}')
    check(not direct, 'no engine dispatches W_ON_END[W.kind] itself', direct)

async def new_journey(pg):
    await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()'); await pg.goto(REALM_URL)
    await pg.wait_for_function("typeof UI !== 'undefined' && UI.screen === 'title' && !!document.getElementById('bNew')")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
    await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
    if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
    await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
    await pg.wait_for_function("UI.view === 'world' && !!WG")

FILL = """(() => { const kinds = ['goblin', 'dwarf', 'ogre', 'elf', 'zombie', 'troll', 'skeleton', 'gorgon']; let i = 0;
  while (wRoster().length < W_PARTY.max) wRecruit({ kind: kinds[i % kinds.length], n: 'Squad ' + (i++), lvl: 10 }, 'tavern');
  for (const p of wRoster()) p.lvl = W_PARTY.maxLvl; WG.wwait = []; WG.wprompts = []; return wRoster().length; })()"""

# set up the contracts and quests for one sport, in its ground's town or on the ground's own map
SETUP = """([sport, where]) => {
  const G = W_GRDS.find(g => g.sport === sport), region = W_GRD_REG[G.city], N = wNotices(), day = WG.dayAbs;
  const map = where === 'ground' ? G.id : where === 'away' ? Object.keys(W_GRD_REG).find(c => W_GRD_REG[c] !== region) : G.city;
  wEnterMap(map, MAPS[map].spawn[0], MAPS[map].spawn[1]); WG.min = 12 * 60;
  const c = (t, x) => Object.assign({ id: 't_' + t + '_' + sport, city: G.city, region, t, prog: 0, pay: { gold: 5, fans: 2, card: 0 }, until: day + 9999 }, x);
  N.taken = [c('sport', { sport })].concat(sport === 'baseball' ? [] : [c('ground', { g: G.id })]); N.done = 0;
  for (const p of wRoster()) p.pq = { t: 'sport', sport, n: 0, need: 9, st: 'go' };
  return { g: G.id, city: G.city, region, map: WG.map, here: wRegionHere(), taken: N.taken.map(x => x.t) };
}"""
# what each engine says about who played, read from its own record of the game (and the world it reported)
CAPTURE = """(() => { if (window.__cap) return; window.__cap = 1; const f = wEngineEnd;
  wEngineEnd = function (W, r, sport) { window.__M = wEngineFacts(W, r, sport); window.__W = JSON.parse(JSON.stringify(W)); return f.apply(this, arguments); }; })()"""
PLAYED = """(sport) => { const keys = L => Object.keys(L || {}).map(Number).filter(id => wPlayer(id)).sort((a, b) => a - b);
  const W = window.__W || {};
  // baseball: your players in the finished game's box (wBD keeps the last game, simulated or played)
  if (sport === 'baseball') { const me = W.home ? 1 : 0; return [...new Set(wBD.box().filter(b => b.side === me).map(b => b.rid))].filter(id => typeof id === 'number' && wPlayer(id)).sort((a, b) => a - b); }
  if (sport === 'football') return keys(wGfg().games[0].line);
  if (sport === 'basketball') return keys(wBkg().games[0].line);
  if (sport === 'hockey') return keys(wHkg().games[0].line);
  if (sport === 'soccer') return keys(wScg().games[0].line);
  return (W.ids || []).filter(id => typeof id === 'number' && wPlayer(id)).sort((a, b) => a - b); }"""
STATE = """(() => ({ taken: wNotices().taken.map(c => c.t), done: wNotices().done, quests: wRoster().filter(p => p.pq && p.pq.n > 0).map(p => p.id).sort((a, b) => a - b),
  last: WG.lastMatch, modal: !document.getElementById('modal').hidden, M: window.__M || null,
  squad: ((window.__W || {}).ids || []).filter(id => typeof id === 'number') }))()"""
CLOSE = """(() => { const m = document.getElementById('modal'); if (!m.hidden) { const c = document.querySelector('#modalBox [data-close]'); if (c) c.click(); }
  document.querySelectorAll('#modalBox button').forEach(() => {}); if (!m.hidden && typeof closeModal === 'function') closeModal(); UI.view = 'world'; wEnginesShow('world'); })()"""

async def play_until(pg, start, want='win'):
    for i in range(TRIES):
        await pg.evaluate("WG.dayAbs += 1")  # each club plays you once a day
        await pg.evaluate(start)
        st = await pg.evaluate(STATE)
        await pg.evaluate(CLOSE)
        if st['last'] and st['last']['result'] == want: return i + 1, st
    return TRIES, st

async def main():
    source_checks()
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={'width': 1300, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        cerrs = []; pg.on('console', lambda m: cerrs.append(m.text) if m.type == 'error' else None)
        await new_journey(pg)
        await pg.evaluate(FILL)

        await pg.evaluate(CAPTURE)
        # ---------- a win in every engine meets its sport's and its ground's contract, and the quests of who played ----------
        for sport, (_, _, start) in ENGINES.items():
            # a loss first: the team is weakened until one comes (each game from fresh contracts and quests)
            lost = None
            await pg.evaluate("(() => { window.__lv = wRoster().map(p => p.lvl); for (const p of wRoster()) p.lvl = 1; })()")
            for i in range(TRIES):
                await pg.evaluate(SETUP, [sport, 'city']); await pg.evaluate("WG.dayAbs += 1"); await pg.evaluate(start)
                st = await pg.evaluate(STATE); await pg.evaluate(CLOSE)
                if st['last'] and st['last']['result'] == 'lose': lost = st; break
            await pg.evaluate("(() => { wRoster().forEach((p, i) => p.lvl = window.__lv[i]); })()")
            if check(lost is not None, f'{sport}: a loss came within {TRIES} games with the team weakened', st):
                check(lost['done'] == 0 and len(lost['taken']) == (1 if sport == 'baseball' else 2) and not lost['quests'], f'{sport}: a lost game meets no contract and no quest', lost)
            for where in ('city', 'ground'):
                setup = await pg.evaluate(SETUP, [sport, where])
                n, st = await play_until(pg, start, 'win')
                print(f'  {sport} ({where}, {setup["map"]}): a win in {n} game(s)')
                if not check(st['last'] and st['last']['result'] == 'win', f'{sport} ({where}): a simulated win came within {TRIES} games', st): continue
                check('sport' not in st['taken'], f'{sport} ({where}): the win meets the contract "win a {sport} game in the region"', st)
                if sport != 'baseball':
                    check('ground' not in st['taken'], f'{sport} ({where}): the win meets the contract "win a game at {setup["g"]}"', st)
                played = await pg.evaluate(PLAYED, sport)
                check(played and st['quests'] == played, f'{sport} ({where}): the win counts for the "win {sport} matches" quests of exactly the players who played', {'quests': st['quests'], 'played': played, 'squad': st['squad']})

        # ---------- baseball: saved, the nine changed, resumed, won: the nine who took the field ----------
        await pg.evaluate(SETUP, ['baseball', 'city'])
        r0 = await pg.evaluate("(() => { WG.dayAbs += 1; return wStartBall({ club: 'local', how: 'play' }); })()")
        check(r0 == '', 'baseball: a game played by hand starts', r0)
        await pg.wait_for_function("WG.ball.live && !!WG.ball.live.snap", timeout=30000)
        sat = await pg.evaluate("""(() => { wBallLeave(); const before = WG.nine.order.map(o => o.id).filter(id => typeof id === 'number');
          const id = before[before.length - 1], msg = wNineSit(id); return { id, msg, before, after: WG.nine.order.map(o => o.id).filter(id => typeof id === 'number'), view: UI.view, live: !!WG.ball.live }; })()""")
        check(sat['live'] and sat['msg'] and sat['id'] not in sat['after'], 'baseball: a game saved and left, then one of the nine sits out on the Nine tab', sat)
        await pg.evaluate("wResumeBall()")
        await pg.wait_for_function("UI.view === 'diamond' && wBD.live", timeout=15000)
        # (the XP each player is given, recorded as it is paid)
        await pg.evaluate("(() => { window.__xp = {}; window.__gx = wGiveXp; wGiveXp = function (p, n) { window.__xp[p.id] = (window.__xp[p.id] || 0) + n; return window.__gx.apply(this, arguments); }; })()")
        try:
            await pg.evaluate("(() => { const me = WG.ball.live.world.home ? 1 : 0; wBD.G.teams[me].R += 40; wBD.G.teams.forEach(t => t.ctl = 'cpu'); wBD.simToEnd(true); })()")
            await pg.wait_for_function("!WG.ball.live", timeout=30000)
        finally: await pg.evaluate("(() => { wGiveXp = window.__gx; })()")
        st = await pg.evaluate(STATE); played = await pg.evaluate(PLAYED, 'baseball')
        xp = await pg.evaluate("""(played) => { const g = WG.ball.games[0], base = Math.round(W_BALL.xp * g.tier), want = {}, got = {};
          for (const p of wRoster()) { want[p.id] = played.includes(p.id) ? base + (g.mvp === p.id ? W_BALL.mvpXp : 0) : Math.round(base * W_BALL.benchShare); got[p.id] = window.__xp[p.id] || 0; }
          return { want, got, mvp: g.mvp, base }; }""", played)
        await pg.evaluate(CLOSE)
        if check(st['last'] and st['last']['result'] == 'win', 'baseball: the resumed game is won', st):
            check(played and st['quests'] == played and sat['id'] in st['quests'], 'baseball: the resumed win counts for the nine in its box (the one who sat out after the save played, and counts)',
                  {'quests': st['quests'], 'box': played, 'sat': sat['id'], 'nine now': sat['after']})
            check(xp['want'] == xp['got'] and (xp['mvp'] is None or xp['mvp'] in played) and xp['got'][str(sat['id'])] >= xp['base'],
                  'baseball: the resumed win pays full XP to the nine in its box (the one who sat out after the save too) and the player of the game their bonus (if any: a box where no one of yours scored above nothing names none, wBallMvp)', {**xp, 'sat': sat['id']})

        # ---------- hockey and soccer: someone in the squad who never played is not counted ----------
        HOLD = """(sport) => { window.__held = null; const keep = sport === 'hockey' ? wRinkSettle : wPitchSettle; window.__keep = keep;
          const pickRow = (rows, W, ok) => rows.filter(x => typeof W.ids[x.ri] === 'number' && wPlayer(W.ids[x.ri]) && ok(x)).pop();
          if (sport === 'hockey') wRinkSettle = function (r, us, them, box) { const W = wHkg().live.world, row = pickRow(box && box[0] ? box[0].rows : [], W, x => x.sec > 0);
            if (row) { window.__held = W.ids[row.ri]; row.sec = 0; } return keep.apply(this, arguments); };
          else wPitchSettle = function (sum) { const W = wScg().live.world, rows = (sum && sum.box && sum.box[0]) || [], row = pickRow(rows, W, () => true);
            if (row) { window.__held = W.ids[row.ri]; sum.box[0] = rows.filter(x => x !== row); } return keep.apply(this, arguments); }; }"""
        UNHOLD = """(sport) => { if (sport === 'hockey') wRinkSettle = window.__keep; else wPitchSettle = window.__keep; }"""
        for sport in ('hockey', 'soccer'):
            await pg.evaluate(SETUP, [sport, 'city']); await pg.evaluate(HOLD, sport)
            try: n, st = await play_until(pg, ENGINES[sport][2], 'win')
            finally: await pg.evaluate(UNHOLD, sport)
            held = await pg.evaluate("window.__held"); played = await pg.evaluate(PLAYED, sport)
            if check(st['last'] and st['last']['result'] == 'win', f'{sport} (one held out): a simulated win came within {TRIES} games', st):
                check(held is not None and held in st['squad'] and held not in st['quests'] and played and held not in played and st['quests'] == played,
                      f'{sport}: a squad player who never played is not counted, and everyone who did is', {'held': held, 'squad': st['squad'], 'quests': st['quests'], 'played': played})

        # ---------- a cup game counts at its sport's ground and in its region, wherever it is started ----------
        # (the ref names no live cup: W_ON_END.bkcup and .sccup return early on a week that isn't the cup's, logging
        # nothing, so only where the game counts is under test here)
        cups = {'basketball': "wStartCourt({ club: 'local', how: 'sim', kind: 'bkcup', cup: true, ref: { week: -1, round: 0 } })",
                'soccer': "wStartPitch({ club: 'local', how: 'sim', kind: 'sccup', cup: true, ref: { week: -1, round: 0 } })"}
        for sport, start in cups.items():
            setup = await pg.evaluate(SETUP, [sport, 'away'])
            n, st = await play_until(pg, start, 'win')
            M = st['M'] or {}
            print(f'  {sport} cup from {setup["map"]} ({setup["here"]}): a win in {n} game(s)')
            if not check(st['last'] and st['last']['result'] == 'win', f'{sport} cup: a simulated win came within {TRIES} games', st): continue
            check(setup['here'] != setup['region'] and M.get('g') == setup['g'] and M.get('region') == setup['region'],
                  f'{sport} cup: started in another region, the game counts at {setup["g"]} and in its region', {'setup': setup, 'M': M})
            check('sport' not in st['taken'] and 'ground' not in st['taken'], f'{sport} cup: it meets the ground\'s and the region\'s contracts', st)

        # ---------- night is judged at the game, not after the clock moves on ----------
        late = []
        for sport, (_, _, start) in ENGINES.items():
            r = await pg.evaluate("""([sport, start]) => { const G = W_GRDS.find(g => g.sport === sport); wEnterMap(G.city, MAPS[G.city].spawn[0], MAPS[G.city].spawn[1]);
              WG.dayAbs += 1; WG.min = 18 * 60; const dark = wDarkness(); window.__M = null; (0, eval)(start); return { dark, M: window.__M, after: WG.min }; }""", [sport, start])
            await pg.evaluate(CLOSE)
            if not r['M'] or r['M']['night']: late.append(f"{sport}: dark {r['dark']} at kickoff, night {r['M'] and r['M']['night']}, clock after {r['after']}")
        check(not late, 'every engine judges night at the game (a game started at 6pm, in daylight, is not a night game)', late)

        # ---------- Apex Athletic's fixture at the Charter Court meets the Plains' club contract ----------
        f = await pg.evaluate("""(() => { wEnterMap('graftonbury', MAPS.graftonbury.spawn[0], MAPS.graftonbury.spawn[1]); const F = wFixtures(), f = F.games.find(x => x.a === 'me' || x.b === 'me');
          f.a = 'apex'; f.b = 'me'; f.g = 'g_court'; delete f.done;
          const N = wNotices(), c = (t, x) => Object.assign({ id: 'x_' + t, city: 'graftonbury', region: 'plains', t, prog: 0, pay: { gold: 5, fans: 2, card: 0 }, until: WG.dayAbs + 9999 }, x);
          N.taken = [c('club', { club: wNoticeClub('plains') }), c('ground', { g: 'g_court' })]; N.done = 0;
          return { club: wNoticeClub('plains'), mine: wMyFixture(), here: !!wFixHere('g_court') }; })()""")
        check(f['club'] == 'apex' and f['here'], 'the Plains\' club contract is Apex Athletic, and your fixture against them is at the Charter Court', f)
        won = None
        for i in range(TRIES):
            st = await pg.evaluate("""(() => { const F = wFixtures(), f = F.games.find(x => x.a === 'me' || x.b === 'me'); delete f.done; WG.dayAbs = Math.min(WG.dayAbs, F.day);
              const r = wBkfixPlay('sim'); return { r, last: WG.lastMatch, taken: wNotices().taken.map(c => c.t), done: wNotices().done }; })()""")
            await pg.evaluate(CLOSE)
            if st['last'] and st['last']['kind'] == 'bkfix' and st['last']['result'] == 'win': won = st; break
        print(f'  Apex fixture: {"a win in " + str(i + 1) if won else "no win in " + str(TRIES)}')
        if check(won is not None, f'a simulated win over Apex in their fixture came within {TRIES} games', st):
            check('club' not in won['taken'], 'beating Apex in the fixture, on the engine, meets "beat Apex Athletic"', won)
            check('ground' not in won['taken'], 'and the Charter Court\'s ground contract ("your fixture there")', won)

        # ---------- the GAME card never contradicts an enabled fixture button ----------
        bad, seen = [], {}
        for g in await pg.evaluate("W_GRDS.filter(g => g.sport !== 'baseball').map(g => g.id)"):
            for n in range(1, 9):
                r = await pg.evaluate("""([gid, n]) => { const G = wGrd(gid); wEnterMap(G.city, MAPS[G.city].spawn[0], MAPS[G.city].spawn[1]);
                  const keep = WG.roster.slice(); WG.roster = keep.slice(0, n);
                  const F = wFixtures(), f = F.games.find(x => x.a === 'me' || x.b === 'me'); f.a = wLeagueClubs().find(c => c !== 'apex') || f.a; f.b = 'me'; f.g = gid; delete f.done;
                  try { wOpenGrdCard(gid); const box = document.getElementById('modalBox'), alert = box.querySelector('[role="alert"]');
                    const li = [...box.querySelectorAll('.wbclubs li')].find(x => /League fixture/.test(x.textContent));
                    const on = li ? [...li.querySelectorAll('button')].filter(b => !b.disabled).length : 0;
                    return { alert: alert ? alert.textContent : '', fixtureOn: on, row: !!li }; }
                  finally { WG.roster = keep; const c = document.querySelector('#modalBox [data-close]'); if (c) c.click(); } }""", [g, n])
                seen.setdefault(g, []).append((n, r['fixtureOn'] > 0, bool(r['alert'])))
                if r['fixtureOn'] and r['alert'] and not r['alert'].startswith('Friendly and Challenge:'):
                    bad.append(f"{g} with {n}: {r['alert'][:110]}")
        print('  fixture buttons on / alert, by squad size:', json.dumps({g: ''.join('F' if on and al else 'f' if on else 'a' if al else '.' for _, on, al in v) for g, v in seen.items()}))
        check(all(any(on for _, on, _ in v) for v in seen.values()), 'every engine ground shows a playable League fixture at some squad size', {g: v for g, v in seen.items() if not any(on for _, on, _ in v)})
        check(not bad, 'with a League fixture button enabled, the GAME card\'s alert says it is about the Friendly and the Challenge', bad)

        # ---------- the Ballpark gets no league fixtures, and the sale says so ----------
        b = await pg.evaluate("""(() => { WG.ground = null; wEnterMap('graftonbury', MAPS.graftonbury.spawn[0], MAPS.graftonbury.spawn[1]); wOpenGround('graftonbury');
          const box = document.getElementById('modalBox'), row = [...box.querySelectorAll('.wbclubs li')].find(x => /Ballpark/.test(x.textContent));
          const out = { row: row ? row.textContent : '', terms: (box.querySelector('p.hint') || {}).textContent || '', keeper: DB.chars.gk_ballpark.topics.home.t };
          const c = box.querySelector('[data-close]'); if (c) c.click(); renderHelp(); out.help = (document.getElementById('wHelpGround') || document.getElementById('wHelp') || {}).textContent || '';
          out.draws = []; return out; })()""")
        check('no league fixtures' in b['row'].lower(), 'the Ballpark\'s row in the sale says no league fixtures are played there', b['row'])
        check('Ballpark' in b['terms'] and 'no fixtures' in b['terms'], 'the terms say home fixtures are not at the Ballpark', b['terms'][:300])
        check('no fixtures' in b['keeper'], 'the Ballpark keeper\'s HOME line says the League plays no fixtures there', b['keeper'])
        check(re.search(r'league fixture there every other round, at any ground but the Ballpark', b['help']) is not None, 'How to play says the same', b['help'][:200])
        draws = await pg.evaluate("""(() => { WG.ground = { town: 'graftonbury', grd: 'g_ballpark' }; let at = 0; for (let i = 0; i < 40; i++) { const R = wDrawRound(), f = R.games.find(x => x.a === 'me' || x.b === 'me'); if (f && f.g === 'g_ballpark') at++; } WG.ground = null; return at; })()""")
        check(draws == 0, 'and the draw never puts a fixture at the Ballpark, even as your home ground', draws)

        check(not errs, 'no page errors', errs[:5])
        check(not cerrs, 'no console errors (the engine ends log what they catch there)', cerrs[:5])
        await br.close()
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
