# Realm pitch world (issue #122, phase 5): soccer from the world. Sister Hogline's MATCH: a club at your tier in Play,
# Manage or Simulate, each recording the right result, rewards and your own players' box lines (call-ups never); the
# head to head, the ground's record and the last matches. A reload mid-match picks it up and plays on exactly; a match
# kept already decided is settled once, at load. Your habits carry to the next match against that club. The kick-about
# wall is practice and records nothing. Halla Frost cheers your goals and talks about the last match. The pitch has its
# ground music row. Asserts; exits nonzero on failure.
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

HELP = r"""
// the frame loop held still: the match moved on by the test; in You play every card answered (the first choice, play on)
window.__run = (max, k) => { const dt = 1 / 30; for (let t = 0; t < (max || 99999) && wSC.phase !== 'over'; t++) {
    if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); if (wSC.subCard) wSC.subChoose(null); const so = wSC.so; if (so && so.wait) wSC.soPick(so.wait === 'kick' ? { aim: 'left' } : { dive: 'right' });
    wSC.now += dt; wSC.tick(dt); if (k && t >= k) break; } };
window.__rec = () => { const B = WG.scg || {}; return { games: (B.games || []).length, w: B.w || 0, l: B.l || 0, live: !!B.live, gold: RUN.gold, fans: RUN.fans || 0, grd: JSON.parse(JSON.stringify((WG.grd && WG.grd.rec && WG.grd.rec.g_sheet) || null)), stats: JSON.parse(JSON.stringify(WG.scstats || {})) }; };
0"""

async def boot(pg, fresh):
    if fresh:
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
    await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
    await pg.evaluate(HELP)

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1280, 'height': 1000})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await boot(pg, True)
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"):
            await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        await pg.evaluate("(() => { for (const kind of ['golem', 'elf', 'ogre', 'harpy']) if (wRoster().length < 6) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern')); WG.pitch = null; wElevenSync(); wSave(); })()")

        # ---------- MATCH: the card, and Simulate ----------
        cd = await pg.evaluate("(() => { const t = DB.chars.gk_sheet.topics.match; wOpenPitchCard(); const n = document.querySelectorAll('[data-scclub][data-schow=\"sim\"]').length; document.querySelector('#modalBox [data-close]').click(); return { act: t.act, n }; })()")
        check(cd['act'] == 'scmatch' and cd['n'] >= 1, "Sister Hogline's MATCH opens the match card: each club in Play, Manage or Simulate", cd)
        sm = await pg.evaluate("""(() => { const b = __rec(), cu = WG.pitch.cu.map(c => c.cid); const why = wStartPitch({ club: 'local', how: 'sim' }); const a = __rec(), g = WG.scg.games[0];
          document.querySelectorAll('#wPitchOk').forEach(x => x.click());
          return { why, b, a, g, ids: Object.keys(a.stats).map(Number), roster: wRoster().map(p => p.id), cu, hab: !!WG.scg.habit.local, stored: JSON.parse(JSON.stringify(WG.scg.habit.local || null)) }; })()""")
        a, b, g = sm['a'], sm['b'], sm['g']
        won = g and g['r'] == 'win'
        check(sm['why'] == '' and not a['live'] and a['games'] == b['games'] + 1 and a['w'] + a['l'] == b['w'] + b['l'] + 1 and g['how'] == 'sim',
              'Simulate: the result at once, in the last matches, a win or a loss', {'g': g, 'a': {k: a[k] for k in ('games', 'w', 'l', 'live')}})
        check((a['gold'] > b['gold'] and a['fans'] > b['fans']) if won else (a['gold'] == b['gold']), 'a win pays gold and fans (the following); a loss costs nothing', {'won': won, 'gold': [b['gold'], a['gold']], 'fans': [b['fans'], a['fans']]})
        check(a['grd'] is None and a['w'] + a['l'] == 1, "the record here is the engine's own (WG.scg); the ground's card-match record is left alone", {'grd': a['grd'], 'w': a['w'], 'l': a['l']})
        check(len(sm['ids']) >= 5 and all(i in sm['roster'] for i in sm['ids']) and all(v['m'] == 1 for v in a['stats'].values()) and sm['hab'],
              'your own players who played get their box lines (one match each); no call-up is recorded; the habits are kept for next time', {'ids': sm['ids'], 'stats': a['stats']})
        lines = sum(v.get('g', 0) for v in a['stats'].values())
        check(lines <= g['us'], 'the box lines add up: your own players\' goals are no more than the score', {'goals': lines, 'us': g['us']})

        # ---------- Manage ----------
        mg = await pg.evaluate("""(() => { WG.dayAbs++; const b = __rec(); const why = wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true);
          const st = { view: UI.view, mode: wSC.mode, auto: wSC.autoSubs, live: !!WG.scg.live, snap: !!WG.scg.live.snap, hab: wSC.G.habit[0] };
          __run(); const s = wSC.summary(), a = __rec(), g0 = WG.scg.games[0]; document.querySelectorAll('#wPitchOk').forEach(x => x.click());
          return { why, st, b, a, g0, win: s.win, score: s.score, stored: WG.scg.habit.local }; })()""")
        st = mg['st']
        check(mg['why'] == '' and st['view'] == 'pitch' and st['mode'] == 'manage' and st['auto'] and st['live'] and st['snap'], 'Manage: the match on the pitch, your side playing on its own with Auto subs, kept from the kick-off', st)
        check(not mg['a']['live'] and mg['g0']['how'] == 'manage' and (mg['g0']['r'] == 'win') == (mg['win'] == 0) and [mg['g0']['us'], mg['g0']['them']] == mg['score'] and mg['a']['games'] == mg['b']['games'] + 1,
              'a managed match ends in the record with its own result and score', {'g0': mg['g0'], 'win': mg['win'], 'score': mg['score']})
        check(all(v['m'] >= 2 for k, v in mg['a']['stats'].items() if k in [str(x) for x in sm['ids']]), 'your players\' lines add up over matches', mg['a']['stats'])
        hb = mg['st']['hab']
        so = sm['stored']
        check(so and sum(sum(so[g].values()) for g in ('corner', 'pen', 'tac')) > 0 and all(hb[g][k] >= so[g][k] for g in ('corner', 'pen', 'tac') for k in so[g]), 'your habits from the last match against the club start the next one (the club remembers)', {'stored': so, 'start': hb})

        # ---------- Play, by hand (idle: your players play on) ----------
        pl = await pg.evaluate("""(() => { WG.dayAbs++; const why = wStartPitch({ club: 'local', how: 'play' }); wSC.pause(true); const mode = wSC.mode; __run(); const s = wSC.summary(), g0 = WG.scg.games[0]; document.querySelectorAll('#wPitchOk').forEach(x => x.click());
          return { why, mode, g0, win: s.win, score: s.score, live: !!WG.scg.live }; })()""")
        check(pl['why'] == '' and pl['mode'] == 'play' and not pl['live'] and pl['g0']['how'] == 'play' and (pl['g0']['r'] == 'win') == (pl['win'] == 0) and [pl['g0']['us'], pl['g0']['them']] == pl['score'],
              'Play: your side by hand, and the result recorded as it ended', pl)
        await pg.evaluate("wLeavePitch()")

        # ---------- reloads, on the game's own saves (#120's rule: saved at every commit point; phase 5's review) ----------
        async def reload_resume():
            await boot(pg, False)
            await pg.evaluate("(() => { wStart(wLoadSave()); })()")
            await pg.wait_for_function("UI.view === 'world' && !!WG")
            return await pg.evaluate("""(() => { const live = !!(WG.scg && WG.scg.live); document.querySelectorAll('#modalBox button').forEach(b => { if (/Later/.test(b.textContent)) b.click(); });
              if (live && WG.scg.live.snap && !WG.scg.live.snap.G.over) { wResumePitch(); wSC.pause(true); } return live; })()""")

        # mid-play: the save every W_SCG.saveMs in play (made due here by the clock, not by hand)
        await pg.evaluate("(() => { WG.dayAbs++; wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); __run(99999, 2400); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); } WSCG.saved = 0; })()")
        await pg.wait_for_function("Date.now() - WSCG.saved < 5000", timeout=5000)
        # (what it would have been: the saved moment played on here, with the world's saving held off so the save stays as it was)
        exp = await pg.evaluate("(() => { const sn = JSON.parse(JSON.stringify(WG.scg.live.snap)); WSC.world = false; wSC.restore(sn); __run(99999, 900); return JSON.stringify({ G: wSC.G, L: wSC.L }); })()")
        live = await reload_resume()
        rl = await pg.evaluate("(() => { __run(99999, 900); return { view: UI.view, same: JSON.stringify({ G: wSC.G, L: wSC.L }) }; })()")
        check(live and rl['view'] == 'pitch' and rl['same'] == exp, 'a reload mid-play: the match is waiting, and resumed it plays on exactly from the game\'s own save', {'live': live, 'view': rl['view'], 'same': rl['same'] == exp})
        await pg.evaluate("(() => { __run(); document.querySelectorAll('#wPitchOk').forEach(x => x.click()); wLeavePitch(); })()")

        # a set-piece pick: your penalty, taken, then the page goes before the next whistle: never offered again
        pen = await pg.evaluate("""(() => { WG.dayAbs++; wStartPitch({ club: 'local', how: 'play' }); wSC.pause(true); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const G = wSC.G, GD = wSC.GD; G.restart = { k: 'penalty', side: 0, at: wSC.penSpot(0), why: 'a test' }; Object.assign(GD, { ph: 'dead', t: 0, deadT: .1 });
          for (let t = 0; t < 200 && !wSC.choice; t++) wSC.tick(1 / 30);
          const card = wSC.choice && wSC.choice.k, why = wSC.choose({ pick: 'left', pow: 'placed' }); return { card, why, res: GD.pen && GD.pen.res, taken: G.taken.penalty }; })()""")
        await reload_resume()
        pen2 = await pg.evaluate("(() => { const G = wSC.G, GD = wSC.GD; return { choice: !!wSC.choice, ph: wSC.phase, res: GD.pen && GD.pen.res, taken: G.taken.penalty, restart: G.restart && G.restart.k }; })()")
        check(pen['card'] == 'penalty' and pen['why'] == '' and pen2['choice'] is False and pen2['res'] == pen['res'] and pen2['taken'] == pen['taken'] and pen2['restart'] != 'penalty',
              'a penalty picked and taken, then a reload: the kick stands as it was struck, never offered again', {'before': pen, 'after': pen2})

        # a change at a whistle: made, then a reload: it stays made
        await pg.evaluate("(() => { if (WSC) { __run(); document.querySelectorAll('#wPitchOk').forEach(x => x.click()); wLeavePitch(); } })()")
        sb = await pg.evaluate("""(() => { WG.dayAbs++; wStartPitch({ club: 'local', how: 'play' }); wSC.pause(true); const L = wSC.L; for (const p of L.pl) if (p.side === 0 && p.role !== 'keeper') p.sta = .5; wSC.GD.subAt = null; for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          Object.assign(L.ball, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); L.last = 1; for (let t = 0; t < 10 && wSC.phase === 'live'; t++) wSC.tick(1 / 30);
          const c = wSC.subCard; if (!c) return { card: false }; const why = wSC.subChoose({ out: c.on[0][0], in: c.bench[0] }); return { card: true, why, subs: wSC.G.subs[0], lineup: wSC.G.lineup[0].slice() }; })()""")
        await reload_resume()
        sb2 = await pg.evaluate("(() => ({ subs: wSC.G.subs[0], lineup: wSC.G.lineup[0].slice() }))()")
        check(sb['card'] and sb['why'] == '' and sb2['subs'] == sb['subs'] == 1 and sb2['lineup'] == sb['lineup'], 'a change made at a whistle, then a reload: it stays made', {'before': sb, 'after': sb2})

        # mid-shoot-out: three kicks, then the page goes: they all stand
        so = await pg.evaluate("""(() => { const G = wSC.G; G.half = 3; G.clock = G.etLen - .05; G.score = [1, 1]; for (let t = 0; t < 900 && wSC.phase !== 'so'; t++) { if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); if (wSC.subCard) wSC.subChoose(null); wSC.tick(1 / 30); }
          const kicks = () => G.so ? G.so.kicks[0].length + G.so.kicks[1].length : 0;
          for (let t = 0; t < 3000 && !(kicks() >= 3 && wSC.so.cur && wSC.so.cur.st === 'kick'); t++) { const S = wSC.so; if (S && S.wait) wSC.soPick(S.wait === 'kick' ? { aim: 'left', pow: 'placed' } : { dive: 'right' }); wSC.tick(1 / 30); }
          return { ph: wSC.phase, kicks: JSON.parse(JSON.stringify(G.so.kicks)), rng: G.rng }; })()""")
        await reload_resume()
        so2 = await pg.evaluate("(() => ({ ph: wSC.phase, kicks: JSON.parse(JSON.stringify(wSC.G.so.kicks)), rng: wSC.G.rng }))()")
        check(so['ph'] == 'so' and sum(len(k) for k in so['kicks']) == 3 and so2['kicks'] == so['kicks'] and so2['rng'] == so['rng'], 'mid-shoot-out, a reload: every kick taken stands (the random stream with them)', {'before': so, 'after': so2})

        # the deciding kick, then the page goes before the whistle: the match is settled at load, once
        dk = await pg.evaluate("""(() => { const G = wSC.G, b = __rec(); for (let t = 0; t < 6000 && !G.over; t++) { const S = wSC.so; if (S && S.wait) wSC.soPick(S.wait === 'kick' ? { aim: 'left', pow: 'placed' } : { dive: 'right' }); wSC.tick(1 / 30); }
          return { over: !!G.over, ph: wSC.phase, b }; })()""")
        await boot(pg, False)
        dk2 = await pg.evaluate("(() => { wStart(wLoadSave()); return __rec(); })()")
        await pg.wait_for_function("UI.view === 'world' && !!WG")
        await boot(pg, False)
        dk3 = await pg.evaluate("(() => { wStart(wLoadSave()); return __rec(); })()")
        await pg.wait_for_function("UI.view === 'world' && !!WG")
        check(dk['over'] and dk['ph'] == 'so' and not dk2['live'] and dk2['games'] == dk['b']['games'] + 1 and dk3['games'] == dk2['games'],
              'the deciding shoot-out kick, then a reload before the whistle: the match is settled at load, and only once', {'kick': dk, 'load': dk2['games'], 'again': dk3['games']})
        await pg.evaluate("document.querySelectorAll('#wPitchOk, #modalBox [data-close]').forEach(x => x.click())")

        # ---------- a match kept already decided is settled once, at load ----------
        # (a finished snapshot made by hand, kept to reach w159's path with the result card; the real timing is the deciding
        # shoot-out kick above)
        kp = await pg.evaluate("""(() => { WG.dayAbs++; wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); const world = JSON.parse(JSON.stringify(WG.scg.live.world));
          const keepOver = wSC.onOver; wSC.onOver = null; __run(); wSC.onOver = keepOver; const sn = wSC.snapshot();
          WG.scg.live = { world, snap: sn }; const before = __rec(); WSC = null; showView('world'); wSave(); return { before, over: !!sn.G.over }; })()""")
        await boot(pg, False)
        k2 = await pg.evaluate("""(() => { wStart(wLoadSave()); const a = __rec(); return { a }; })()""")
        await pg.wait_for_function("UI.view === 'world' && !!WG")
        await pg.wait_for_timeout(300)
        # (the result card shows when the world is free: a level-up or a card pick may come first, and is answered)
        card = ''
        for _ in range(6):
            t = await pg.evaluate("(() => { const m = document.getElementById('modal'); return m.hidden ? '' : document.getElementById('modalBox').innerText; })()")
            if 'Full time' in t: card = t; await pg.evaluate("document.querySelectorAll('#wPitchOk').forEach(x => x.click())"); break
            await pg.evaluate("(() => { const b = document.querySelector('#modalBox button'); if (b) b.click(); wNextPrompt && wNextPrompt(); })()"); await pg.wait_for_timeout(200)
        await boot(pg, False)
        k3 = await pg.evaluate("(() => { wStart(wLoadSave()); return __rec(); })()")
        check(kp['over'] and not k2['a']['live'] and k2['a']['games'] == kp['before']['games'] + 1 and k3['games'] == k2['a']['games'] and 'Full time' in card,
              'a match kept already decided is settled at load (its card shows), and once: another reload changes nothing', {'kept': kp, 'after': k2['a']['games'], 'again': k3['games'], 'card': card[:80]})
        await pg.wait_for_function("UI.view === 'world' && !!WG")

        # ---------- the kick-about wall: practice, nothing recorded ----------
        pr = await pg.evaluate("""(() => { document.querySelectorAll('#modalBox [data-close], #wPitchOk').forEach(x => x.click()); const b = __rec(); let sum = null; const o = wSC.onOver; wSC.onOver = s => { sum = s; if (o) o(s); };
          wOpenSpot('sp_maker'); const row = !!document.getElementById('wSpotPitch'); document.getElementById('wSpotPitch').click(); wSC.pause(true);
          const st = { view: UI.view, yard: !!wSC.yard, title: document.getElementById('wPitchTitle').textContent };
          __run(); wSC.onOver = o; const a = __rec(); return { row, st, sum, same: JSON.stringify(b) === JSON.stringify(a) }; })()""")
        check(pr['row'] and pr['st']['view'] == 'pitch' and pr['st']['yard'] and pr['sum'] and pr['sum']['yard'] and len(pr['sum']['reps']) == 9 and [r['k'] for r in pr['sum']['reps']] == ['pass'] * 3 + ['touch'] * 3 + ['shot'] * 3,
              'the kick-about wall: practice at the wall, nine reps (passes, first touches, shots), each a success or not', pr)
        check(pr['same'], 'practice records nothing: no result, no lines, no rewards', pr['same'])
        await pg.evaluate("wLeavePitch()")

        # ---------- Halla Frost ----------
        ha = await pg.evaluate("""(() => { wPitchGame({ mode: 'watch', seed: 4 }); wSC.pause(true); __run(99999, 200);
          wSC.goal(0, {}); wSC.onPhase('dead'); const bank = document.getElementById('wPitchBank'), t = DB.chars.gf_sheet.topics.match.t, snow = !!DB.chars.gf_sheet.topics.snow;
          return { bank: bank.hidden ? '' : bank.textContent, said: (WSC.halla || []).length, topic: t, snow, last: WG.scg.games[0].text }; })()""")
        check('Halla Frost' in ha['bank'] and ha['said'] == 1 and ha['snow'] and ha['last'] in ha['topic'], 'Halla Frost cheers your goal from the bank, and talks about the last match', ha)
        await pg.evaluate("wLeavePitch()")
        # (her greeting and her JOB lead to MATCH and SNOW; SNOW says only what's true now)
        hg = await pg.evaluate("(() => { const H = DB.chars.gf_sheet; return { greet: H.greet, job: H.topics.job && H.topics.job.t, snow: H.topics.snow.t }; })()")
        check(all(w in hg['greet'] for w in ('MATCH', 'SNOW')) and hg['job'] and all(w in hg['job'] for w in ('MATCH', 'SNOW')) and 'drift' in hg['snow'],
              "Halla's greeting and her JOB lead to her MATCH and SNOW topics; SNOW tells what the snow does now", hg)
        # (after Resume she cheers only a new goal, never an old one again)
        hr = await pg.evaluate("""(() => { WG.dayAbs++; wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); __run(99999, 200); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); wSC.goal(0, {}); wSC.onPhase('dead'); const said = WSC.halla.length; wSC.take();
          wPitchLeaveGame(); wResumePitch(); wSC.pause(true); wSC.onPhase('dead'); const again = WSC.halla.length, bank = document.getElementById('wPitchBank').hidden;
          let g2 = null; for (let k = 0; k < 20 && !(g2 && g2.ok) && wSC.phase !== 'over'; k++) { for (let t = 0; t < 400 && wSC.phase !== 'live' && wSC.phase !== 'over'; t++) { if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); wSC.tick(1 / 30); } if (wSC.restart) wSC.take(); g2 = wSC.goal(0, {}); }
          wSC.onPhase('dead'); const fresh = WSC.halla.length;
          __run(); document.querySelectorAll('#wPitchOk').forEach(x => x.click()); wLeavePitch(); return { said, again, bank, fresh }; })()""")
        check(hr['said'] == 1 and hr['again'] == 0 and hr['fresh'] == 1, 'after Resume, Halla cheers only a new goal of yours, never the old one again', hr)

        # ---------- the bar in Watch: your side's CPU changes your tactic at a whistle, and the bar shows it (phase 4's review) ----------
        wb = await pg.evaluate("""(() => { wPitchGame({ mode: 'watch', seed: 6, skill: 1 }); wSC.pause(true); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const G = wSC.G, L = wSC.L; G.skill = [1, 1]; G.tac = ['counter', 'counter']; $('wPitchTac').value = 'counter'; G.half = 2; G.clock = G.plen * .8; G.score = [0, 1];
          Object.assign(L.ball, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); L.last = 1; for (let t = 0; t < 10 && wSC.phase === 'live'; t++) wSC.tick(1 / 30);
          const out = { tac: G.tac[0], bar: $('wPitchTac').value, mode: wSC.mode }; wLeavePitch(); return out; })()""")
        check(wb['mode'] == 'watch' and wb['tac'] == 'press' and wb['bar'] == 'press', "in Watch, when your side's CPU changes your tactic at a whistle, the bar shows the new one", wb)

        # ---------- the ground's music ----------
        mu = await pg.evaluate("""(() => { const V = W_GRD_MUSIC.pitch; WG.dayAbs++; wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); const live = musicWanted().slice();
          const G = wSC.G; G.restart = { k: 'penalty', side: 0, at: { x: 88, y: 0 }, why: 't' }; const hype = musicWanted().slice(); G.restart = null;
          wPitchLeaveGame(); return { row: !!V && V.g === 'g_sheet' && V.rec === 'scg', live, hype, kept: !!WG.scg.live }; })()""")
        check(mu['row'] and mu['live'] == ['wg_g_sheet', 'fight'] and mu['hype'] == ['wg_g_sheet', 'hype'] and mu['kept'], "the Pitch's ground music: fight in a match, hype at a penalty; Save and leave keeps the match", mu)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
