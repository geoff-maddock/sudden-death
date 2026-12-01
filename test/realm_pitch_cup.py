# Realm pitch cup (issue #122, phase 10): the Frost Boot and league fixtures at the Hoarfrost Pitch. The Frost Boot is a
# table in W_BRACKETS (its numbers, words and hooks); Sister Hogline runs it (her CUP); entry is a field of eight, you
# first; your quarter-final is played on the engine (Simulate) and its result goes into the bracket, the rest of the round
# played on the same engine, nobody level (penalties if need be); the semi-final on the pitch (Manage) is saved and left,
# reloaded and resumed from the cup card where it was; the final is one match, and winning it pays the gold, the fans,
# a pick of soccer cards, the first piece of W_PITCH_KIT.prize's gear you lack and its potion, the journal (the medal)
# and the Wall of Awards; with every piece already, gold instead. A league fixture at the Pitch opens the engine from
# the ground's card (Play, Manage, Simulate), records the result in the table and is done; the clubs' own fixtures there
# are played on the engine. How to play explains both. Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:900]))
    if not ok: FAILS.append(what)
    return ok

CLOSE_ALL = """(() => { for (let i = 0; i < 12 && !document.getElementById('modal').hidden; i++) {
  const b = document.querySelector('#modalBox [data-close], #modalBox #wPitchOk, #modalBox .btn, #modalBox button'); if (!b) break; b.click(); }
  WG.cardOffer = null; })()"""
UNTIL_BRACKET = """(async () => { for (let i = 0; i < 30 && !document.querySelector('#modalBox .wdcb'); i++) {
  if (document.getElementById('modal').hidden) { wDrain(); } else { const b = document.querySelector('#modalBox .card, #modalBox [data-close], #modalBox #wPitchOk, #modalBox .btn, #modalBox button'); if (b) b.click(); }
  await new Promise(r => setTimeout(r, 100)); } return !!document.querySelector('#modalBox .wdcb'); })()"""
CUP = "(() => { const D = WG.sccup; return D && { round: D.round, out: D.out, done: D.done, champ: D.champ, pending: D.pending, field: D.field, games: D.games }; })()"
# a winner every time: by goals, or level on penalties
FAIR = "(g => Number.isInteger(g.ra) && Number.isInteger(g.rb) && [g.a, g.b].includes(g.w) && ['', 'p', 'g'].includes(g.end) && (g.ra === g.rb ? g.end === 'p' : (g.w === g.a ? g.ra > g.rb : g.rb > g.ra)))"
TO_END = "(() => { wSC.pause(true); let i = 0; while (wPitchLive() && wSC.phase !== 'over' && i++ < 200000) { const so = wSC.so; if (so && so.wait) wSC.soPick(so.wait === 'kick' ? { aim: 'left' } : { dive: 'right' }); wSC.tick(1 / 30); } return wSC.phase === 'over'; })()"

async def boot(pg):
    await pg.wait_for_function("typeof wOpenBoot === 'function' && typeof wSC !== 'undefined'")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1200, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await boot(pg)
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")

        reg = await pg.evaluate("""(() => { const C = W_BRACKETS.sccup; return { name: C.name, view: C.view, store: C.store, rounds: C.K.rounds.length, size: C.K.size,
          hooks: ['live', 'base', 'sim', 'won', 'mark'].every(k => typeof C[k] === 'function'), marks: [C.mark({ end: 'p' }), C.mark({ end: 'g' }), C.mark({ end: 'c' }), C.mark({ end: '' })] }; })()""")
        check(reg == {'name': 'Frost Boot', 'view': 'pitch', 'store': 'games', 'rounds': 3, 'size': 8, 'hooks': True, 'marks': ['†', '*', '‡', '']}, 'the Frost Boot is a table in W_BRACKETS: its numbers, words and hooks', reg)
        t = await pg.evaluate("(() => { const K = DB.chars.gk_sheet; return { act: K.topics.cup && K.topics.cup.act, job: /CUP/.test(K.topics.job.t) }; })()")
        check(t == {'act': 'sccup', 'job': True}, 'Sister Hogline runs the Frost Boot CUP', t)
        await pg.evaluate("(() => { for (const kind of ['elf', 'spider', 'gorgon', 'dwarf', 'golem']) if (wRoster().length < 7) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern')); RUN.gold = 500; WG.pitch = null; wElevenSync(); })()")

        await pg.evaluate("wRunAct('sccup')"); await pg.wait_for_selector('#modalBox #wBootEnter:not([disabled])')
        await pg.click('#wBootEnter'); await pg.wait_for_selector('#modalBox [data-boothow]')
        D = await pg.evaluate(CUP); f = D['field']
        check(len(f) == 8 and len(set(f)) == 8 and f[0] == 'me' and any(x.startswith('wild:') for x in f), 'entry: a field of eight, you first, rivals and regional sides', f)
        check(await pg.evaluate("RUN.gold") == 460, 'the fee is paid')
        hows = await pg.evaluate("[...document.querySelectorAll('#modalBox [data-boothow]')].map(b => b.dataset.boothow)")
        check(hows == ['play', 'manage', 'sim'], 'each round: Play, Manage or Simulate', hows)

        # ---------- the quarter-final, simulated on the engine; its result in the bracket ----------
        await pg.click('#modalBox [data-boothow="sim"]')
        await pg.wait_for_selector('#wPitchOk')
        mine = await pg.evaluate("(() => { const g = WG.scg.games[0]; return { how: g.how, tier: g.tier, us: g.us, them: g.them, r: g.r, kind: WG.lastMatch.kind }; })()")
        await pg.click('#wPitchOk')
        check(await pg.evaluate(UNTIL_BRACKET), 'after the result card, the bracket shows')
        D = await pg.evaluate(CUP); qf = D['games'][0]
        check(mine['how'] == 'sim' and mine['tier'] == 1 and mine['kind'] == 'sccup' and qf[0]['a'] == 'me' and [qf[0]['ra'], qf[0]['rb']] == [mine['us'], mine['them']] and (qf[0]['w'] == 'me') == (mine['r'] == 'win'),
              'your quarter-final is played on the engine (tier 1), and its result is the bracket\'s', {'mine': mine, 'qf': qf[0]})
        check(len(qf) == 4 and not D['pending'] and await pg.evaluate(f"WG.sccup.games[0].slice(1).every({FAIR})"), 'the rest of the round is played on the engine, every match with a winner (penalties if level)', qf[1:])
        await pg.evaluate(CLOSE_ALL)
        if D['out']:
            # (lost the quarter-final: a fresh cup next week, the result forced, so the rest can be checked)
            await pg.evaluate("(() => { WG.dayAbs += 7; WG.day += 7; WG.scg.met = {}; wBootEnter(); W_FBOOT.force = 'win'; wBootPlay('sim'); document.querySelectorAll('#wPitchOk').forEach(x => x.click()); WG.cardOffer = null; wBootCatchUp(); })()")
            await pg.evaluate(CLOSE_ALL)

        # ---------- the semi-final on the pitch: saved and left, reloaded, resumed from the cup card ----------
        await pg.evaluate("wOpenBoot()"); await pg.wait_for_selector('#modalBox [data-boothow="manage"]')
        await pg.click('#modalBox [data-boothow="manage"]')
        await pg.wait_for_function("UI.view === 'pitch' && WG.scg.live && WG.scg.live.world.kind === 'sccup'", timeout=15000)
        sm = await pg.evaluate("({ tier: WG.scg.live.world.tier, mode: wSC.mode, cup: WG.scg.live.world.cup, bag: !!(wSC.bags && wSC.bags[1]), save: !$('wPitchSave').hidden, ground: !!wSC.G.ground })")
        check(sm == {'tier': 2, 'mode': 'manage', 'cup': True, 'bag': True, 'save': True, 'ground': True}, 'the semi-final is tier 2, on the pitch, with the snow, their bag and Save and leave', sm)
        mid = await pg.evaluate("""(() => { wSC.pause(true); for (let t = 0; t < 30 * 120; t++) wSC.tick(1 / 30); const out = { clock: wSC.G.clock, half: wSC.G.half, score: wSC.G.score.slice() }; $('wPitchSave').click(); out.after = wPitchLive(); return out; })()""")
        sv = await pg.evaluate("(() => { const s = JSON.parse(localStorage.getItem(wSaveKey())); return { view: UI.view, live: !!(s.WG.scg.live && s.WG.scg.live.snap), kind: s.WG.scg.live && s.WG.scg.live.world.kind, games: s.WG.sccup.games[1].length }; })()")
        check(mid['after'] and sv == {'view': 'world', 'live': True, 'kind': 'sccup', 'games': 0}, 'Save and leave keeps the cup match: in the save, the round still open', [mid, sv])
        await pg.reload(); await boot(pg)
        await pg.evaluate("wStart(wLoadSave())"); await pg.wait_for_function("UI.view === 'world' && !!WG", timeout=20000)
        await pg.evaluate(CLOSE_ALL)
        await pg.evaluate("wRunAct('sccup')"); await pg.wait_for_selector('#modalBox #wBootRes')
        await pg.click('#wBootRes')
        await pg.wait_for_function("UI.view === 'pitch' && !!WSC && WSC.world", timeout=15000)
        rs = await pg.evaluate("({ clock: wSC.G.clock, half: wSC.G.half, score: wSC.G.score.slice(), kind: WG.scg.live.world.kind, mode: wSC.mode })")
        # (a frame may run before the clock is read: a second's tolerance on it; the score and the half exactly)
        check(rs['kind'] == 'sccup' and rs['half'] == mid['half'] and abs(rs['clock'] - mid['clock']) < 1 and rs['score'] == mid['score'] and rs['mode'] == 'manage', 'after a reload the cup card\'s Resume puts the semi-final back where it was', [mid, rs])
        await pg.evaluate("W_FBOOT.force = 'win'")
        check(await pg.evaluate(TO_END), 'the semi-final plays to its end')
        await pg.evaluate("document.querySelectorAll('#wPitchOk').forEach(x => x.click())")
        await pg.click('#wPitchBack')
        check(await pg.evaluate(UNTIL_BRACKET), 'back in the world, the bracket shows')
        D = await pg.evaluate(CUP)
        check(D['round'] == 2 and len(D['games'][1]) == 2 and D['games'][1][0]['w'] == 'me', 'the semi-finals are in: on to the final', D['games'][1])
        await pg.evaluate(CLOSE_ALL)

        # ---------- the final: one match, and the prize ----------
        await pg.evaluate("(() => { window.__offers = []; const o = wCardOffer; wCardOffer = function (spec) { __offers.push(spec); return o.apply(this, arguments); }; })()")
        g0 = await pg.evaluate("RUN.gold"); fans0 = await pg.evaluate("RUN.fans || 0")
        have = await pg.evaluate("wBootGear().filter(id => (WG.items[id] || 0) > 0)")
        cid0 = await pg.evaluate("WG.items.sccider || 0")
        await pg.evaluate("(() => { W_FBOOT.force = 'win'; wBootPlay('sim'); document.querySelectorAll('#wPitchOk').forEach(x => x.click()); WG.cardOffer = null; wBootCatchUp(); WG.cardOffer = null; })()")
        await pg.evaluate(CLOSE_ALL)
        D = await pg.evaluate(CUP)
        won = await pg.evaluate("({ wins: WG.sccupWins, log: WG.sccupLog.length, journal: wJ().wins.map(w => w.t), sport: (wJ().wins.find(w => w.t === 'Won the Frost Boot') || {}).sport })")
        check(D['champ'] == 'me' and D['done'] and len(D['games'][2]) == 1 and won['wins'] == 1 and won['log'] == 1 and await pg.evaluate("RUN.gold") - g0 >= 150 and await pg.evaluate("RUN.fans") - fans0 >= 20,
              'the final is one match: win it, the Frost Boot, its gold and fans', [D['champ'], D['games'][2], won])
        offers = await pg.evaluate("__offers.map(o => ({ pick: o.pick, pool: (o.pool || []).length }))")
        check(any(o['pick'] == 3 for o in offers), 'the prize includes a pick of 3 cards', offers)
        check('Won the Frost Boot' in won['journal'] and won['sport'] == 'soccer', 'it goes in the journal: the medal', won)
        gear = await pg.evaluate("wBootGear().filter(id => (WG.items[id] || 0) > 0)")
        check(len(gear) == len(have) + 1 and all(g in ['sc_mittens', 'sc_armband', 'sc_scarf'] for g in gear), "and the first piece of W_PITCH_KIT.prize's gear you did not have", [have, gear])
        check(await pg.evaluate("WG.items.sccider || 0") == cid0 + 1, "and its potion: Hogline's Hot Cider")
        wall = await pg.evaluate("(() => { wWallText(); return WLOG.slice(-3).map(l => l[0]).join(' '); })()")
        check('Frost Boot' in wall, 'and on the Wall of Awards', wall)
        check('once a week' in await pg.evaluate("wBootEnter()"), 'the next cup is next week')
        allg = await pg.evaluate("""(() => { for (const id of wBootGear()) WG.items[id] = 1; const g = RUN.gold, n = Object.keys(WG.items).length; const keep = wGainCard; wGainCard = () => {};
          try { wBootWon(); } finally { wGainCard = keep; } return { gold: RUN.gold - g, items: Object.keys(WG.items).length - n }; })()""")
        check(allg['gold'] == 150 + 60 and allg['items'] == 0, 'with every piece of the gear, the Boot pays gold instead', allg)
        await pg.evaluate(CLOSE_ALL)

        # ---------- league fixtures at the Pitch ----------
        fx = await pg.evaluate("""(() => { const F = wFixtures(), f = F.games.find(x => x.a === 'me' || x.b === 'me'); if (!f) return { none: true };
          f.g = 'g_sheet'; f.done = 0; const club = f.a === 'me' ? f.b : f.a;
          wOpenGrdCard('g_sheet'); const btns = [...document.querySelectorAll('#modalBox [data-scfixhow]')].map(b => b.dataset.scfixhow), cards = !!document.querySelector('#modalBox [data-gplay], #modalBox [data-grdplay], #modalBox .wbclubs');
          document.querySelector('#modalBox [data-close]').click();
          const L = wLeague(), me0 = L.me.w + L.me.l, t0 = L.table[club] ? L.table[club].w + L.table[club].l : null, n0 = L.results.length, r = wScfixPlay('sim'); const g0 = WG.scg.games[0]; for (let i = 0; i < 6 && !document.getElementById('modal').hidden; i++) document.querySelector('#modalBox .btn, #modalBox button').click();
          const res = L.results.find(x => x.g === 'g_sheet' && (x.a === 'me' || x.b === 'me')) || L.results[0];
          // (the clubs' fixture: the engine must run, wPitchSimClubs spied)
          let ran = 0; const spy = wPitchSimClubs; wPitchSimClubs = function () { ran++; return spy.apply(this, arguments); };
          const others = Object.keys(L.table).filter(c => c !== 'me' && c !== club).slice(0, 2), w0 = others.map(c => L.table[c].w + L.table[c].l), sim = wSimAt(others[0], others[1], 'g_sheet');
          wPitchSimClubs = spy;
          return { btns, cards, r, done: f.done, kind: WG.lastMatch.kind, how: g0 && g0.how, res: { sport: res.sport, g: res.g, me: res.a === 'me' || res.b === 'me' }, added: L.results.length > n0,
            sim: { sport: sim.sport, ok: sim.sa >= sim.sb, played: others.map((c, i) => L.table[c].w + L.table[c].l - w0[i]), ran }, again: wScfixPlay('sim'),
            table: { me: L.me.w + L.me.l - me0, club: t0 == null ? null : L.table[club].w + L.table[club].l - t0 } }; })()""")
        check(not fx.get('none') and fx['btns'] == ['play', 'manage', 'sim'] and fx['r'] == '' and fx['done'] == 1 and fx['kind'] == 'scfix' and fx['how'] == 'sim',
              "a league fixture at the Pitch: Play, Manage and Simulate on the ground's card, played on the engine, and the fixture is done", fx)
        check(fx['res'] == {'sport': 'soccer', 'g': 'g_sheet', 'me': True} and fx['added'] and 'not at the Hoarfrost Pitch' in fx['again'], "the fixture's result goes in the league's results, and it can't be played twice", fx)
        check(fx['sim']['sport'] == 'soccer' and fx['sim']['ok'] and fx['sim']['played'] == [1, 1] and fx['sim']['ran'] == 1, "the clubs' own fixtures at the Pitch are played on the engine", fx['sim'])
        check(fx['table']['me'] == 1 and fx['table']['club'] in (None, 1), "your fixture's result is in the table: your row, and the club's when it has one", fx['table'])
        # (phase 10's review) a clubs' match played while a match of yours is on screen leaves it there; a result
        # decided in the shoot-out says so
        kp = await pg.evaluate("""(() => { wPitchGame({ mode: 'watch', seed: 9 }); wSC.pause(true); for (let t = 0; t < 300; t++) wSC.tick(1 / 30); const before = JSON.stringify(wSC.snapshot());
          const L = wLeague(), cl = Object.keys(L.table).filter(c => c !== 'me').slice(0, 2); wPitchSimClubs(cl[0], cl[1], 2); const same = JSON.stringify(wSC.snapshot()) === before; wLeavePitch();
          const t = wResultText({ a: cl[0], b: cl[1], sa: 1, sb: 1, sport: 'soccer', g: 'g_sheet', so: 1, day: 1 }), u = wResultText({ a: cl[0], b: cl[1], sa: 2, sb: 1, sport: 'soccer', g: 'g_sheet', gg: 1, day: 1 });
          let marked = 0; for (let k = 0; k < 40; k++) { const s = wPitchSimClubs(cl[0], cl[1], 2); if (s.ra === s.rb && s.end !== 'p') marked = -99; }
          return { same, t, u, marked }; })()""")
        check(kp['same'], "the clubs' matches are played without touching the match on screen (its play and random stream)", kp)
        check('1–1 on penalties' in kp['t'] and 'with a golden goal' in kp['u'] and kp['marked'] == 0, "a league result decided in the shoot-out reads 'on penalties' (a golden goal says so), and no level score goes unmarked", kp)
        await pg.evaluate(CLOSE_ALL)

        # ---------- where it is, and How to play ----------
        bt = await pg.evaluate("""(() => { wOpenCamp('pitch'); const tab = !!document.querySelector('#wCampBody [data-sccup]'); WCAMP.close();
          wOpenPitchCard(); const card = !!document.querySelector('#modalBox [data-sccup]'); return { tab, card }; })()""")
        check(bt['tab'] and bt['card'], 'the Pitch tab and the match card have a Frost Boot button', bt)
        await pg.evaluate(CLOSE_ALL)
        hp = await pg.evaluate("(() => { renderHelp(); const a = (document.getElementById('wPitchHowCup') || {}).textContent || '', b = (document.getElementById('wHelpPitchCup') || {}).textContent || ''; return [['Frost Boot', 'CUP', 'penalties', 'fixture'].map(s => a.includes(s)), ['Frost Boot', 'CUP', 'fixture'].map(s => b.includes(s))]; })()")
        check(all(hp[0]) and all(hp[1]), 'How to play explains the Frost Boot and the fixtures', hp)
        check(await pg.evaluate("wAudit().length === 0"), 'the audit is clean', await pg.evaluate("wAudit()"))

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
