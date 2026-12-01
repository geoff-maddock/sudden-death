# Realm pitch ground (issue #122, phase 8): the Hoarfrost Pitch's ways. The falling snow lies and drifts: a ball rolled
# through a drift slows (and, deep and slow, stops dead), a lofted one flies true; Sister Hogline rolls the pitch at half
# time (the drifts go, the ice stays). The ice patches: a fast runner slips more without Spiked Boots, a rolled ball
# skids on, a slide on ice is more often a foul. The CPU reads both by skill. Off in the bare engine and at the
# kick-about wall, on in the Realm's matches at the Pitch; the state is plain JSON in G and comes back exactly through a
# reload; Sister Hogline's and Halla Frost's lines; How to play. Asserts; exits nonzero on failure.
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
window.__T = id => ({ name: 'Us', roster: ['spider', 'golem', 'werewolf', 'kobold', 'vampire', 'gorgon', 'harpy', 'lich', 'troll', 'ogre', 'elf', 'goblin', 'zombie'].map((kind, i) => Object.assign({ n: kind + i, kind, num: i + 1 }, id ? { gear: { id, name: W_GEAR[id].name, fx: JSON.parse(JSON.stringify(W_GEAR[id].fx)) } } : {})) });
window.__go = (o) => { wSC.pause(true); wSC.start(Object.assign({ seed: 11, skill: [1, 1], mode: 'watch', ground: true }, o || {})); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); return wSC.phase; };
// every player far from (x, y) and held there, so a ball rolls on its own
window.__clearAround = () => { for (const p of wSC.L.pl) { p.x = p.side ? 99 : 1; p.y = 0; p.vx = p.vy = 0; p.stun = 9; } };
// a ball from (x, y) along x at v (z, vz: in the air), then n steps: its speed and where it got to
window.__roll = (x, y, v, z, vz, n) => { const B = wSC.L.ball; __clearAround(); Object.assign(B, { st: 'free', h: -1, x, y, z: z || 0, vx: v, vy: 0, vz: vz || 0, k: 'loose', from: -1, to: -1, go: 0, tried: [], skip: -1, head: [] });
  for (let t = 0; t < n && wSC.phase === 'live'; t++) { for (const p of wSC.L.pl) { p.stun = 9; } wSC.tick(1 / 30); } return { v: Math.round(Math.hypot(B.vx, B.vy) * 100) / 100, x: Math.round(B.x * 100) / 100, z: B.z }; };
0"""

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1280, 'height': 1000})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
        await pg.evaluate(HELP)

        # ---------- off unless asked; on, drawn from the seeded stream ----------
        off = await pg.evaluate("""(() => { wSC.pause(true); const a = wSC.simMatch({ seed: 21, skill: [1, 1] }), b = wSC.simMatch({ seed: 21, skill: [1, 1], ground: false });
          wSC.start({ seed: 3 }); const bare = wSC.ground; wSC.startYard({}); const yard = wSC.ground;
          const g1 = (wSC.start({ seed: 7, ground: true }), wSC.ground), g2 = (wSC.start({ seed: 7, ground: true }), wSC.ground), g3 = (wSC.start({ seed: 8, ground: true }), wSC.ground);
          // (off is the play without the ground: the fingerprint of three matches, as phase 12 retuned the match (extra time,
          // the exhibition's sides, an Archmage's play, straight reds); before that, the build before phase 8, cca6d97)
          const fp = [21, 22, 23].map(seed => { const m = wSC.simMatch({ seed, skill: [1, 1] }); return [seed, m.score.join('-'), m.shots.join('-'), m.passes.join('-')].join(':'); }).join(' ');
          return { same: JSON.stringify([a.score, a.shots, a.passes, a.poss]) === JSON.stringify([b.score, b.shots, b.passes, b.poss]) && fp === '21:0-2:12-11:117-97 22:1-0:9-10:106-99 23:1-1:14-7:144-136', fp, bare, yard, seeded: JSON.stringify(g1) === JSON.stringify(g2) && JSON.stringify(g1) !== JSON.stringify(g3), drifts: g1.drift.length, ice: g1.ice.length, ground: a.ground }; })()""")
        check(off['same'] and off['bare'] is None and off['yard'] is None and off['ground'] is None, 'the ground is off in the bare engine and at the kick-about wall: a match plays exactly as it did before the ground came in', off)
        check(off['seeded'] and off['drifts'] >= 6 and off['ice'] >= 3, 'asked for, it is drawn from the seeded stream: drift places along the touchlines and in the goalmouths, and ice patches', off)

        # ---------- the snow: drifts slow a rolled ball, not a lofted one; deep and slow, it stops dead ----------
        sn = await pg.evaluate("""(() => { const out = {}; const run = (d, z, vz) => { __go(); const D = wSC.G.ground, Z = D.drift[0]; D.drift.forEach(q => q.d = 0); D.lay = 0; D.ice.forEach(q => q.g = 0); Z.d = d; return __roll(Z.x - 4, Z.y, 14, z, vz, 12); };
          out.clear = run(0); out.drift = run(1); out.airClear = run(0, .5, 4); out.airDrift = run(1, .5, 4);
          __go(); const D = wSC.G.ground, Z = D.drift[0]; D.drift.forEach(q => q.d = 0); D.lay = 0; D.ice.forEach(q => q.g = 0); Z.d = 1; const st0 = D.tally.stops; out.dead = __roll(Z.x, Z.y, 2.2, 0, 0, 3); out.stops = wSC.G.ground.tally.stops - st0;
          // and the snow lying over the whole pitch slows a rolled ball anywhere
          __go(); const E = wSC.G.ground; E.drift.forEach(q => q.d = 0); E.ice.forEach(q => q.g = 0); E.lay = 0; out.layClear = __roll(40, 0, 14, 0, 0, 12); __go(); wSC.G.ground.drift.forEach(q => q.d = 0); wSC.G.ground.ice.forEach(q => q.g = 0); wSC.G.ground.lay = 1; out.lay = __roll(40, 0, 14, 0, 0, 12);
          return out; })()""")
        check(sn['drift']['v'] < sn['clear']['v'] - 2, 'a ball rolled through a drift slows', sn)
        check(abs(sn['airDrift']['v'] - sn['airClear']['v']) < 1e-6 and abs(sn['airDrift']['x'] - sn['airClear']['x']) < 1e-6, 'a ball in the air flies true over a drift', sn)
        check(sn['dead']['v'] == 0 and sn['stops'] >= 1, 'deep in a drift, a slow ball stops dead', sn)
        check(sn['lay']['v'] < sn['layClear']['v'] - 1, 'snow lying over the pitch slows a rolled ball anywhere', sn)
        # the snow comes and goes, and builds as it falls
        cg = await pg.evaluate("""(() => { __go({ seed: 31 }); const seen = new Set(); let maxD = 0; for (let t = 0; t < 30 * 200 && wSC.phase !== 'break'; t++) { wSC.tick(1 / 30); if (t % 30 === 0) { const D = wSC.G.ground; seen.add(wSC.snowWord()); maxD = Math.max(maxD, ...D.drift.map(z => z.d)); } } return { words: [...seen], maxD }; })()""")
        check(len(cg['words']) >= 2 and cg['maxD'] > .1, 'the snow comes and goes through a match, and the drifts build as it falls', cg)
        # Sister Hogline rolls the pitch at half time: the drifts go, the ice stays
        ht = await pg.evaluate("""(() => { __go({ seed: 32 }); const G = wSC.G, D = G.ground; D.drift.forEach(z => z.d = .8); D.lay = .6; D.ice[0].g = .9; G.clock = G.plen - .05;
          for (let t = 0; t < 600 && wSC.phase !== 'break'; t++) wSC.tick(1 / 30); const E = wSC.G.ground; return { ph: wSC.phase, drifts: E.drift.map(z => z.d), lay: E.lay, ice: E.ice[0].g, msg: wSC.msg, rolls: E.tally.rolls }; })()""")
        # (phase 8's review) the half-time line names the ice only when there is some; her call as heavy snow comes is the
        # advice that pays (harder ground passes, crosses, the ice), not the long ball
        hn = await pg.evaluate("""(() => { __go({ seed: 33 }); const G = wSC.G, D = G.ground; D.ice.forEach(z => z.g = 0); G.clock = G.plen - .05; for (let t = 0; t < 600 && wSC.phase !== 'break'; t++) wSC.tick(1 / 30); const noIce = wSC.msg;
          let call = ''; for (let sd = 1; sd < 60 && !call; sd++) { __go({ seed: sd }); for (let t = 0; t < 30 * 240 && wSC.phase !== 'over' && !call; t++) { wSC.tick(1 / 30); const g = wSC.G.ground; if (g && /Here it comes/.test(g.said)) call = g.said; } }
          return { noIce, call }; })()""")
        check('Sister Hogline rolls' in hn['noIce'] and 'ice' not in hn['noIce'].split('Sister Hogline rolls')[1], 'with no ice formed, the half-time line doesn\'t speak of ice', hn)
        check(hn['call'] and 'harder' in hn['call'] and 'in the air' not in hn['call'], "Sister Hogline's call as heavy snow comes is the advice that pays: hit it harder, cross it, mind the ice", hn)
        check(ht['ph'] == 'break' and all(d == 0 for d in ht['drifts']) and ht['lay'] == 0 and ht['ice'] >= .9 and 'Sister Hogline rolls' in ht['msg'] and ht['rolls'] == 1,
              'at half time Sister Hogline rolls the pitch: the drifts and the snow lying go, the ice stays', ht)

        # ---------- the ice ----------
        ic = await pg.evaluate("""(() => { const out = {};
          // a fast runner on ice slips: fewer in Spiked Boots (the same seeds, the whole pitch ice)
          const slips = gid => { let n = 0; for (let s = 0; s < 6; s++) { __go({ seed: 40 + s, teams: [__T(gid), __T(gid)] }); const D = wSC.G.ground; D.ice = [{ x: 50, y: 0, r: 90, g: 1 }]; D.want = 0; D.fall = 0; for (let t = 0; t < 30 * 40 && wSC.phase !== 'over'; t++) wSC.tick(1 / 30); n += D.tally.slips[0] + D.tally.slips[1]; } return n; };
          out.slips = [slips(null), slips('sc_spikes')];
          // a rolled ball skids on over ice
          const sk = ice => { __go(); const D = wSC.G.ground; D.drift.forEach(q => q.d = 0); D.lay = 0; D.ice = ice ? [{ x: 40, y: 0, r: 12, g: 1 }] : []; return __roll(36, 0, 12, 0, 0, 15); };
          out.skid = [sk(false), sk(true)];
          return out; })()""")
        check(ic['slips'][0] >= 10 and ic['slips'][1] < ic['slips'][0] * .75, 'on ice a fast runner slips, much less in Spiked Boots', ic['slips'])
        check(ic['skid'][1]['v'] > ic['skid'][0]['v'] + 1 and ic['skid'][1]['x'] > ic['skid'][0]['x'], 'a rolled ball skids on, faster and further, over ice', ic['skid'])
        # a slide on ice: further than meant, and more often a foul (the same slides, on ice and off it)
        sl = await pg.evaluate("""(() => { const run = ice => { let slides = 0, fouls = 0, go = 0; for (let n = 0; n < 500; n++) { __go({ seed: 900 + n }); const G = wSC.G, L = wSC.L, D = G.ground; D.drift.forEach(q => q.d = 0); D.lay = 0;
              D.ice = ice ? [{ x: 50, y: 0, r: 8, g: 1 }] : []; const c = L.pl.findIndex(p => p.side === 0 && p.role === 'forward'), d = L.pl.findIndex(p => p.side === 1 && p.role === 'defender');
              L.pl.forEach((p, k) => { if (k !== c && k !== d) { p.x = p.side ? 95 : 5; p.cd = 9; } }); const P = L.pl[c], Q = L.pl[d]; P.x = 50; P.y = 0; P.vx = 6; P.vy = 0; wSC.give(c); Q.x = 48.2; Q.y = .4; Q.vx = Q.vy = 0; Q.cd = 0; Q.stun = 0; const f0 = G.fouls[1];
              for (let t = 0; t < 3 && wSC.phase === 'live'; t++) { wSC.tick(1 / 30); if (Q.act === 'slide') break; } if (Q.act === 'slide' || G.fouls[1] > f0) { slides++; go += Math.hypot(Q.vx, Q.vy); if (G.fouls[1] > f0) fouls++; } }
            return { slides, fouls, rate: Math.round(fouls / Math.max(1, slides) * 1000) / 1000, go: Math.round(go / Math.max(1, slides) * 10) / 10 }; };
          return { off: run(false), on: run(true) }; })()""")
        check(sl['off']['slides'] >= 30 and sl['on']['slides'] >= 30 and sl['on']['rate'] > sl['off']['rate'] * 1.25, 'a slide on ice is more often a foul', sl)

        # ---------- the CPU reads both by skill ----------
        rd = await pg.evaluate("""(() => { const out = {}, at = sk => { __go({ skill: [sk, sk] }); const G = wSC.G, L = wSC.L, D = G.ground; D.lay = 1; const i = L.pl.findIndex(p => p.side === 0 && p.role === 'midfielder'); L.pl[i].x = 40; L.pl[i].y = 0; wSC.give(i);
            const v = wSC.gndPassV(i, 65, 0); D.ice = [{ x: 40, y: 0, r: 6, g: 1 }]; const P = L.pl[i]; P.vx = 7; P.vy = 0; const cap = wSC.gndCap(i), j = L.pl.findIndex(p => p.side === 0 && p.role === 'defender'); L.pl[j].x = 40.5; L.pl[j].y = .5; L.pl[j].vx = 7; const capOff = wSC.gndCap(j);
            return { v: Math.round(v * 100) / 100, plain: Math.round(wSC.passV(Math.hypot(65 - L.ball.x, L.ball.y)) * 100) / 100, cap, capOff }; };
          out.squire = at(0); out.knight = at(1); out.archmage = at(2); return out; })()""")
        check(rd['squire']['v'] == rd['squire']['plain'] and rd['knight']['v'] > rd['knight']['plain'] + 2 and rd['archmage']['v'] == rd['knight']['v'],
              'in snow a Knight and an Archmage hit a ground pass harder for the snow in its way; a Squire weighs it as on clear grass', rd)
        check(rd['squire']['cap'] == 1 and rd['knight']['cap'] < 1 and rd['knight']['capOff'] == 1 and rd['archmage']['cap'] < 1 and rd['archmage']['capOff'] < 1,
              "on ice a Squire sprints on; a Knight's carrier keeps off a sprint, and an Archmage's players all do", rd)

        # ---------- the Realm ----------
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        await pg.evaluate(HELP)
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); (() => { for (const kind of ['golem', 'elf', 'ogre', 'harpy']) if (wRoster().length < 6) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern')); WG.pitch = null; wElevenSync(); wSave(); })()")
        on = await pg.evaluate("""(() => { const out = {}; wPitchGame({ mode: 'watch', seed: 4 }); out.game = !!wSC.G.ground; wLeavePitch();
          wPitchPractice(); out.wall = wSC.G.ground; wLeavePitch();
          WG.dayAbs++; const why = wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); out.match = !!wSC.G.ground; out.why = why;
          // (a stretch of play, then the game's own save; the snow as it stands, in the save)
          for (let t = 0; t < 30 * 90; t++) wSC.tick(1 / 30); for (let t = 0; t < 900 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); WSCG.saved = 0; return out; })()""")
        check(on['game'] and on['wall'] is None and on['match'] and on['why'] == '', "on in the Realm's matches at the Pitch (a MATCH, the exhibition GAME), off at the kick-about wall", on)
        await pg.wait_for_function("Date.now() - WSCG.saved < 5000", timeout=8000)
        sv = await pg.evaluate("(() => { const sn = WG.scg.live.snap; return { g: JSON.stringify(sn.G.ground), has: !!sn.G.ground }; })()")
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'"); await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
        rl = await pg.evaluate("""(() => { wStart(wLoadSave()); document.querySelectorAll('#modalBox button').forEach(b => { if (/Later/.test(b.textContent)) b.click(); }); wResumePitch(); wSC.pause(true); return JSON.stringify(wSC.G.ground); })()""")
        check(sv['has'] and rl == sv['g'], 'the snow, the drifts and the ice are plain JSON in the match, and come back exactly through a reload', {'saved': sv['g'][:200], 'back': rl[:200]})
        await pg.evaluate("(() => { for (let t = 0; t < 30 * 600 && wSC.phase !== 'over'; t++) { const so = wSC.so; if (so && so.wait) wSC.soPick(so.wait === 'kick' ? { aim: 'left' } : { dive: 'right' }); wSC.tick(1 / 30); } document.querySelectorAll('#wPitchOk').forEach(x => x.click()); wLeavePitch(); })()")

        # ---------- Sister Hogline, Halla Frost, How to play ----------
        tk = await pg.evaluate("""(() => { const K = DB.chars.gk_sheet, H = DB.chars.gf_sheet; renderHelp(); const a = document.getElementById('wPitchHowGround'), b = document.getElementById('wHelpPitchGround');
          return { job: K.topics.job.t, snow: K.topics.snow && K.topics.snow.t, ice: K.topics.ice && K.topics.ice.t, halla: H.topics.snow.t, how: a ? a.textContent : '', help: b ? b.textContent : '' }; })()""")
        check('SNOW' in tk['job'] and 'ICE' in tk['job'] and tk['snow'] and 'drift' in tk['snow'] and 'half time' in tk['snow'] and tk['ice'] and 'spiked boots' in tk['ice'], "Sister Hogline's SNOW and ICE, from her JOB", tk)
        check('drift' in tk['halla'] and 'half time' in tk['halla'], "Halla Frost's SNOW tells what the snow does now", tk['halla'])
        check(all(w in tk['how'] for w in ('snow', 'drift', 'air', 'half time', 'ice', 'slip', 'Spiked Boots', 'foul', 'kick-about wall')) and 'ice' in tk['help'], "How to play: the Pitch's ways in plain words", tk)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
