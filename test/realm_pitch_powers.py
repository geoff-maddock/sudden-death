# Realm pitch powers (issue #122, phase 6): monster powers on the Hoarfrost Pitch. Flow builds from completed passes;
# the terrace's song fills on the play and pays for the ultimate, once a match; each kind's powers do something real
# in the live play (a sample: a golem nobody can tackle, a werewolf's speed, a kobold's shot, a gorgon's stare and its
# curse, a vampire's drain, a lich's Grave Wall); a curse lands on the player marked, and the physio lifts it at a
# stoppage for one of the side's changes; situation powers are offered only in their moments; the CPU casts by its
# skill, every cast with a reason; Auto powers casts for you in Manage; call-ups bring none; the pick on the Pitch tab
# sticks, and an old save gets the defaults. Asserts; exits nonzero on failure.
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
// a match on the engine alone, held still: side 0 brings the kinds a check needs (a spider in goal, the golem out of it)
window.__T0 = { name: 'Us', roster: ['spider', 'golem', 'werewolf', 'kobold', 'vampire', 'gorgon', 'harpy', 'lich', 'troll', 'ogre', 'elf', 'goblin', 'zombie', 'witch'].map((kind, i) => ({ n: kind + i, kind, num: i + 1, r: kind === 'golem' ? { keep: 1 } : {}, pw: { att: 0, def: 0 } })) };
window.__go = (o) => { wSC.pause(true); wSC.start(Object.assign({ teams: [__T0, null], seed: 11, skill: [1, 1], powers: true, mode: 'watch' }, o || {})); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); return wSC.phase; };
window.__ix = (s, kind) => wSC.L.pl.findIndex(p => p.side === s && p.kind === kind && !p.off);
window.__clear = () => { const G = wSC.G; G.fxs = []; G.curses = []; G.flow = [8, 8]; wSC.fxNow(); };
// the ball out over the touchline: a stoppage
window.__out = () => { const L = wSC.L; Object.assign(L.ball, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); L.last = 1; for (let t = 0; t < 10 && wSC.phase === 'live'; t++) wSC.tick(1 / 30); };
// put player i at (x, y), still
window.__put = (i, x, y) => { const p = wSC.L.pl[i]; p.x = x; p.y = y; p.vx = p.vy = 0; p.stun = 0; p.cd = 0; p.act = ''; return p; };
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

        # ---------- the tables ----------
        tb = await pg.evaluate("""(() => { const K = Object.keys(wSC.kinds).filter(k => k !== '_'), ids = new Set(); let dup = 0, bad = [];
          for (const k of K) { for (const r of ['att', 'def']) for (const a of [0, 1]) { const P = wSC.powOf(k, r, a); if (ids.has(P.id)) dup++; ids.add(P.id); if (!P.n || !P.desc || !(P.cost > 0)) bad.push(P.id); }
            const U = wSC.ultOf(k); if (ids.has(U.id)) dup++; ids.add(U.id); }
          const curses = K.filter(k => [0, 1].some(a => wSC.powOf(k, 'def', a).curse)).length;
          return { kinds: K.length, dup, bad, curses, sits: Object.keys(wSC.sit) }; })()""")
        check(tb['kinds'] >= 18 and tb['dup'] == 0 and not tb['bad'] and tb['curses'] >= 6 and tb['sits'] == ['injurytime', 'backinit', 'goldengoal', 'fromthespot'],
              'every kind has two attacking and two defending powers and an ultimate, each id its own; some kinds\' defending powers curse; four situation powers', tb)

        # ---------- flow builds from passes ----------
        fl = await pg.evaluate("""(() => { __go(); const G = wSC.G, f0 = G.flow.slice(), p0 = G.passes.slice(); let steps = [];
          for (let t = 0; t < 3000 && steps.length < 4; t++) { const a = G.passes.slice(), f = G.flow.slice(); wSC.tick(1 / 30); for (const s of [0, 1]) if (G.passes[s] > a[s] && f[s] < wSC.flowRules.max - .3 && !G.casts.some(c => c.side === s && c.min === wSC.minute())) steps.push(Math.round((G.flow[s] - f[s]) * 100) / 100); }
          const on = { f0, f1: G.flow.slice(), steps };
          __go({ powers: false }); for (let t = 0; t < 1500; t++) wSC.tick(1 / 30); return { on, off: { flow: wSC.G.flow.slice(), passes: wSC.G.passes.slice() } }; })()""")
        st = fl['on']['steps']
        check(len(st) >= 4 and all(x >= 0.149 for x in st), 'flow: each completed pass adds to it (more in a move of three and more)', fl)
        check(fl['off']['flow'] == [2, 2] and sum(fl['off']['passes']) > 5, 'with powers off, passes build no flow', fl['off'])

        # ---------- the song pays for the ultimate, once a match ----------
        sg = await pg.evaluate("""(() => { __go(); const G = wSC.G, out = {}; for (let t = 0; t < 4000 && G.song[0] + G.song[1] < 20; t++) wSC.tick(1 / 30); out.filled = G.song.slice();
          __clear(); const i = __ix(0, 'lich'); out.early = wSC.castUlt(0, i);
          G.song[0] = wSC.songRules.ult + 5; out.ok = wSC.castUlt(0, i); out.after = G.song[0]; out.used = G.ultUsed[0]; out.fx = G.fxs.filter(e => e.k === 'ult').map(e => e.id);
          G.song[0] = 100; out.again = wSC.castUlt(0, i); return out; })()""")
        check(sum(sg['filled']) >= 20 and 'song' in sg['early'] and sg['ok'] == '' and sg['after'] == 5 and sg['used'] and sg['fx'] == ['gravewall'] and sg['again'] == 'One ultimate a match.',
              'the song fills as the match goes on; the ultimate waits for it, takes it, and comes once a match', sg)

        # ---------- each kind's powers do something real (a sample) ----------
        fx = await pg.evaluate("""(() => { const out = {}; __go(); const G = wSC.G, L = wSC.L;
          // a werewolf's Wolf Stride: much faster
          __clear(); let i = __ix(0, 'werewolf'); wSC.give(i); let a = wSC.top(i); out.stride = [wSC.cast(0, i), a, wSC.top(i)];
          // a kobold's Ember Boot, in front of goal: their shot beats the keeper more
          __clear(); i = __ix(0, 'kobold'); const gx = wSC.goalX(0), d = wSC.dir(0); __put(i, gx - d * 15, 2); wSC.give(i); a = wSC.shotOdds(i).q; out.ember = [wSC.cast(0, i), a, wSC.shotOdds(i).q];
          // a gorgon's Stare: their keeper hardly set
          __clear(); i = __ix(0, 'gorgon'); __put(i, gx - d * 15, 0); wSC.give(i); a = wSC.shotOdds(i).set; out.stare = [wSC.cast(0, i), a, wSC.shotOdds(i).set];
          // a lich's Grave Wall: nothing gets past your keeper
          __clear(); const j = wSC.L.pl.findIndex(p => p.side === 1 && p.role === 'forward'), hx = wSC.goalX(1), hd = wSC.dir(1); __put(j, hx - hd * 14, 0); wSC.give(j); a = wSC.shotOdds(j).q;
          G.poss = 0; G.song[0] = 100; G.ultUsed[0] = false; out.wall = [wSC.castUlt(0, __ix(0, 'lich')), a, wSC.shotOdds(j).q];
          return out; })()""")
        check(fx['stride'][0] == '' and fx['stride'][2] > fx['stride'][1] * 1.3, "a werewolf's Wolf Stride: they run much faster", fx['stride'])
        check(fx['ember'][0] == '' and fx['ember'][2] > fx['ember'][1] + .1, "a kobold's Ember Boot: their shot beats the keeper more", fx['ember'])
        check(fx['stare'][0] == '' and fx['stare'][2] < fx['stare'][1] * .3, "a gorgon's Stare: their keeper is hardly set", fx['stare'])
        check(fx['wall'][0] == '' and fx['wall'][2] < .03 < fx['wall'][1], "a lich's Grave Wall: nothing gets past your keeper while it lasts", fx['wall'])

        # a golem who is Rooted: no tackle takes the ball off them (the same tackles, with and without)
        ro = await pg.evaluate("""(() => { const run = on => { let won = 0; for (let n = 0; n < 40; n++) { __go({ seed: 300 + n }); __clear(); const G = wSC.G, L = wSC.L, i = __ix(0, 'golem'), j = L.pl.findIndex(p => p.side === 1 && p.role === 'defender');
              __put(i, 50, 0); wSC.give(i); if (on && wSC.cast(0, i)) return -1; __put(j, 50.8, .3); const tk = G.stat[1].reduce((s, x) => s + x.tk, 0);
              for (let t = 0; t < 4 && wSC.phase === 'live'; t++) wSC.tick(1 / 30); if (G.stat[1].reduce((s, x) => s + x.tk, 0) > tk) won++; } return won; };
          return { off: run(false), on: run(true) }; })()""")
        check(ro['on'] == 0 and ro['off'] >= 5, "a golem who is Rooted: nobody can knock them off the ball", ro)
        # a vampire's Drain: the opponent at their shoulder tires, the vampire doesn't
        dr = await pg.evaluate("""(() => { const run = on => { __go({ seed: 21 }); __clear(); const L = wSC.L, i = __ix(0, 'vampire'), j = L.pl.findIndex(p => p.side === 1 && p.role === 'midfielder');
            __put(i, 50, 0); wSC.give(i); const why = on ? wSC.cast(0, i) : ''; __put(j, 51.5, 1); const q = L.pl[j], v = L.pl[i]; q.sta = .9; v.sta = .6;
            for (let t = 0; t < 60; t++) { q.stun = v.stun = 1; q.x = 51.5; q.y = 1; v.x = 50; v.y = 0; wSC.tick(1 / 30); } return { why, q: Math.round(q.sta * 100) / 100, v: Math.round(v.sta * 100) / 100 }; };
          return { off: run(false), on: run(true) }; })()""")
        check(dr['on']['why'] == '' and dr['on']['q'] < dr['off']['q'] - .15 and dr['on']['v'] > dr['off']['v'] + .05, "a vampire's Drain: the player marking them tires fast, and the vampire gets it", dr)

        # ---------- a curse lands; the physio lifts it at a stoppage, for a change ----------
        # (their side a Squire, whose physio never comes on by itself)
        cu = await pg.evaluate("""(() => { __go({ seed: 41, skill: [1, 0] }); __clear(); const G = wSC.G, L = wSC.L, i = __ix(0, 'gorgon'), j = L.pl.findIndex(p => p.side === 1 && p.role === 'forward');
          __put(i, 40, 0); __put(j, 42, 0); wSC.give(j); const why = wSC.cast(0, i), C = wSC.curses[0] || {}, t = C.i, before = t != null ? wSC.top(t) : 0;
          const out = { why, target: t === j, w: C.w, top: [Math.round(before * 100) / 100] };
          // (heavy legs: the same player, the curse off for a moment)
          const keep = G.curses; G.curses = []; wSC.fxNow(); out.top.unshift(Math.round(wSC.top(t) * 100) / 100); G.curses = keep; wSC.fxNow();
          out.live = wSC.physio(1, t); __out(); out.ph = wSC.phase; const subs = G.subs[1];
          out.lift = wSC.physio(1, t); out.subs = [subs, G.subs[1]]; out.left = wSC.curses.length; out.log = G.casts.slice(-1)[0]; out.subLog = G.subLog.filter(e => e.why === 'physio' || e.off === e.on).length;
          // (no changes left: no physio)
          __go({ seed: 42, skill: [1, 0] }); __clear(); const G2 = wSC.G; __put(i, 40, 0); __put(j, 42, 0); wSC.give(j); wSC.cast(0, i); __out(); G2.subs[1] = wSC.subRules.max; out.none = wSC.physio(1, wSC.curses[0].i);
          // (and a curse wears off at half time)
          __go({ seed: 43, skill: [1, 0] }); __clear(); __put(i, 40, 0); __put(j, 42, 0); wSC.give(j); wSC.cast(0, i); const n0 = wSC.curses.length; const G3 = wSC.G; G3.clock = G3.plen - .05; for (let k = 0; k < 400 && wSC.phase !== 'break'; k++) wSC.tick(1 / 30);
          out.half = [n0, wSC.phase, wSC.curses.length];
          return out; })()""")
        check(cu['why'] == '' and cu['target'] and cu['w'] == 'stone legs' and cu['top'][1] < cu['top'][0] * .75, "a gorgon's Stone Legs lands on the player they mark: much slower", cu)
        check('stoppage' in cu['live'] and cu['ph'] != 'live' and cu['lift'] == '' and cu['subs'][1] == cu['subs'][0] + 1 and cu['left'] == 0 and cu['log']['k'] == 'physio',
              'the physio lifts a curse only at a stoppage, and it costs one of the side\'s changes', cu)
        check('substitutions are used' in cu['none'] and cu['half'] == [1, 'break', 0], 'with no changes left there is no physio; and a curse wears off at half time', cu)
        check(cu['subLog'] == 0, "the physio is no change in the changes' log (nobody came on or off): the box score isn't fooled", cu)

        # ---------- phase 6's review: who leaves takes their power and their curse; one cast at a time; the shoot-out ----------
        rv = await pg.evaluate("""(() => { const out = {};
          // Rooted on the golem, then the golem subbed off at a stoppage: the substitute isn't Rooted, and the match plays on the same after a reload
          __go({ seed: 51, skill: [1, 0] }); __clear(); let G = wSC.G, L = wSC.L, i = __ix(0, 'golem'); __put(i, 50, 0); wSC.give(i); out.rooted = wSC.cast(0, i); __out();
          const k = L.pl[i].k, ri = wSC.bench(0)[0]; out.sub = wSC.sub(0, k, ri); out.guard = wSC.fxOf(i, 'guard'); out.fxs = G.fxs.map(e => e.id);
          // (the effects read now, and as a reload rebuilds them from the save: the same)
          const sn = JSON.parse(JSON.stringify(wSC.snapshot())), here = L.pl.map((p, n) => [wSC.fxOf(n, 'guard'), wSC.fxOf(n, 'spd')]); wSC.restore(JSON.parse(JSON.stringify(sn))); out.same = JSON.stringify(wSC.L.pl.map((p, n) => [wSC.fxOf(n, 'guard'), wSC.fxOf(n, 'spd')])) === JSON.stringify(here);
          // a curse, then the cursed player subbed off: the curse goes with them, and the physio has nothing to lift
          __go({ seed: 52, skill: [1, 0] }); __clear(); G = wSC.G; L = wSC.L; const g = __ix(0, 'gorgon'), j = L.pl.findIndex(p => p.side === 1 && p.role === 'forward'); __put(g, 40, 0); __put(j, 42, 0); wSC.give(j);
          out.curse = wSC.cast(0, g); const t0 = (wSC.curses[0] || {}).i;
          // (one cast at a time a side, a curse included)
          out.second = wSC.cast(0, __ix(0, 'golem'));
          __out(); out.subC = wSC.sub(1, L.pl[t0].k, wSC.bench(1)[0]); out.cursesAfterSub = wSC.curses.length; out.physioSub = wSC.physio(1, t0);
          // a curse, then the cursed player sent off: the curse goes too, and no change is spent on them
          __go({ seed: 53, skill: [1, 0] }); __clear(); G = wSC.G; L = wSC.L; __put(g, 40, 0); __put(j, 42, 0); wSC.give(j); wSC.cast(0, g); const t1 = wSC.curses[0].i, c = L.pl.findIndex(p => p.side === 0 && p.role === 'forward');
          const F = wSC.model.fouls, T = wSC.model.tackle, keepF = JSON.stringify(F), keepT = JSON.stringify(T); Object.assign(F, { stand: 1, slide: 1, red: 1, box: 1 }); T.stand = 0; T.slide = 0;
          L.pl.forEach((p, n) => { if (p.side === 1 && n !== t1 && !p.off) { p.x = 5; p.y = (n % 11) * 3 - 15; p.cd = 9; } });
          for (let n = 0; n < 40 && !L.pl[t1].off && wSC.phase === 'live'; n++) { __put(c, 60, 10); wSC.give(c); __put(t1, 60.6, 10.2); wSC.tick(1 / 30); }
          Object.assign(F, JSON.parse(keepF)); Object.assign(T, JSON.parse(keepT));
          out.off = L.pl[t1].off; out.cursesAfterRed = wSC.curses.length; for (let n = 0; n < 200 && !wSC.stopped(); n++) wSC.tick(1 / 30); const s0 = G.subs[1]; out.physioRed = wSC.physio(1, t1); out.subsRed = [s0, G.subs[1]];
          // powers end as the shoot-out starts: it is From the Spot only
          __go({ seed: 54 }); __clear(); G = wSC.G; i = __ix(0, 'werewolf'); wSC.give(i); wSC.cast(0, i); out.before = G.fxs.length; G.half = 3; G.clock = G.etLen - .05; G.score = [1, 1];
          for (let n = 0; n < 900 && wSC.phase !== 'so'; n++) wSC.tick(1 / 30); out.so = [wSC.phase, G.fxs.length];
          return out; })()""")
        check(rv['rooted'] == '' and rv['sub'] == '' and rv['guard'] == 0 and 'rooted' not in rv['fxs'], 'a player subbed off takes their own power with them: the substitute isn\'t Rooted', rv)
        check(rv['same'], 'a match kept at a substitution: the powers on each player are the same after a reload as before it', rv)
        check(rv['curse'] == '' and rv['subC'] == '' and rv['cursesAfterSub'] == 0 and rv['physioSub'] != '', 'a cursed player subbed off takes the curse with them: the physio has nothing to lift', rv)
        check(rv['second'] == 'One power at a time.', 'one cast at a time a side: a curse counts, so no power goes on top of it for its seconds', rv)
        check(rv['off'] and rv['cursesAfterRed'] == 0 and rv['physioRed'] != '' and rv['subsRed'][0] == rv['subsRed'][1], 'a cursed player sent off takes the curse too: no change is spent on them', rv)
        check(rv['before'] >= 1 and rv['so'] == ['so', 0], 'powers end as the shoot-out starts (From the Spot is the only one there)', rv)
        # the CPU lays its curses when they fit: on the player on the ball, or one of their best shooters
        cc = await pg.evaluate("""(() => { const alt = { goblin: 1, werewolf: 1, minotaur: 1, harpy: 1, wraith: 0, vampire: 0, lich: 1, zombie: 1, gorgon: 0, spider: 1, witch: 0 }, K = Object.keys(alt);
          const T = { name: 'Cursers', roster: ['golem'].concat(K, ['goblin', 'harpy']).map((kind, i) => ({ n: kind + i, kind, num: i + 1, r: kind === 'golem' && i === 0 ? {} : {}, pw: { att: 0, def: alt[kind] == null ? 0 : alt[kind] } })) };
          let n = 0, curses = 0, physio = 0, why = {}, matches = 12; for (let i = 0; i < matches; i++) { const s = wSC.simMatch({ seed: 600 + i, skill: [1, 1], powers: true, teams: [T, null] });
            for (const c of s.casts) { if (c.side === 0 && c.k === 'curse') { curses++; why[c.why] = (why[c.why] || 0) + 1; } if (c.side === 1 && c.k === 'physio') physio++; } }
          return { perMatch: curses / matches, physio, why }; })()""")
        # (phase 7's review) one curse a half from a CPU side, and only in its time (before 35' and between 45' and 80')
        ch = await pg.evaluate("""(() => { const alt = { goblin: 1, werewolf: 1, minotaur: 1, harpy: 1, wraith: 0, vampire: 0, lich: 1, zombie: 1, gorgon: 0, spider: 1, witch: 0 }, K = Object.keys(alt);
          const T = { name: 'Cursers', roster: ['golem'].concat(K, ['goblin', 'harpy']).map((kind, i) => ({ n: kind + i, kind, num: i + 1, pw: { att: 0, def: alt[kind] == null ? 0 : alt[kind] } })) }, bad = [];
          for (let i = 0; i < 40; i++) for (const sk of [0, 1, 2]) { const s = wSC.simMatch({ seed: 900 + i, skill: [sk, 1], powers: true, teams: [T, T] });
            for (const side of [0, 1]) { const C = s.casts.filter(c => c.side === side && c.k === 'curse'), h1 = C.filter(c => c.min < 45), h2 = C.filter(c => c.min >= 45 && c.min < 90);
              if (h1.length > 1 || h2.length > 1 || h1.some(c => c.min >= 35) || h2.some(c => c.min >= 80)) bad.push({ seed: 900 + i, sk, side, mins: C.map(c => c.min) }); } }
          return bad; })()""")
        check(ch == [], 'a CPU side, a Squire too, lays at most one curse a half, and only while there is time in the half for it', ch[:5])
        # (their physio, at the next whistle, for a curse on one of their four best, early in the half with changes to spare)
        ph = await pg.evaluate("""(() => { __go({ seed: 61, skill: [1, 1] }); __clear(); const L = wSC.L, i = __ix(0, 'gorgon');
          const best = L.pl.filter(p => p.side === 1 && !p.off && p.role !== 'keeper').sort((a, b) => (b.r.shoot + b.r.tackle) - (a.r.shoot + a.r.tackle))[0], j = L.pl.indexOf(best);
          __put(i, 40, 0); __put(j, 41.5, 0); L.pl.forEach((p, k) => { if (p.side === 1 && k !== j && !p.off) { p.x = 90; } }); wSC.give(j); const why = wSC.cast(0, i), c0 = wSC.curses.length; __out();
          return { why, c0, c1: wSC.curses.length, phys: wSC.G.casts.filter(c => c.k === 'physio' && c.side === 1).map(c => c.why) }; })()""")
        check(ph['why'] == '' and ph['c0'] == 1 and ph['c1'] == 0 and len(ph['phys']) == 1, "their physio lifts a curse on one of their four best at the next whistle, early in the half, with a change to spare", ph)
        check(cc['perMatch'] >= 1 and set(cc['why']) <= {'cursing their player on the ball', 'cursing one of their best shooters', 'cursing the player marking their best attacker', 'cursing the player they mark'}, 'a Knight lays its curses when they fit (on the player on the ball, a best shooter, or whoever marks its best attacker)', cc)
        # ids that won't clash with the other engines' superstars' powers (soccer's own star file comes in phase 9)
        ids = await pg.evaluate("""(() => { const theirs = new Set(), STAR = new Set(W_STARS.map(s => s.id)), walk = (o, d, star) => { if (!o || typeof o !== 'object' || d > 5) return; if (Array.isArray(o)) return o.forEach(x => walk(x, d + 1, star));
            if (star && typeof o.id === 'string' && (o.n || o.name) && (o.desc || o.fx)) theirs.add(o.id); for (const k in o) if (k !== 'fx') walk(o[k], d + 1, star || STAR.has(k)); };
          for (const [k, E] of Object.entries(W_ENGINES)) { if (k === 'pitch') continue; for (const key of Object.keys(E.api)) { let v; try { v = E.api[key]; } catch (e) { continue; } if (v && typeof v === 'object' && /pow|ult|sit|book|star/i.test(key)) walk(v, 0, false); } }
          const mine = []; for (const k in wSC.pows) for (const r of ['att', 'def']) for (const P of wSC.pows[k][r]) mine.push(P.id); for (const k in wSC.ult) mine.push(wSC.ult[k].id);
          return { seen: theirs.size, clash: mine.filter(id => theirs.has(id)) }; })()""")
        check(ids['seen'] > 50 and ids['clash'] == [], "soccer's power ids clash with none of the other engines' superstar powers", ids)

        # ---------- situation powers only in their moments ----------
        si = await pg.evaluate("""(() => { __go(); const G = wSC.G, ok = (s, id) => wSC.sitOpts(s).find(o => o.id === id).ok, out = {};
          out.start = Object.keys(wSC.sit).filter(id => ok(0, id) || ok(1, id));
          G.half = 2; G.clock = G.plen * .97; G.score = [0, 1]; out.injury = [ok(0, 'injurytime'), ok(1, 'injurytime'), wSC.minute()];
          G.score = [0, 0]; out.level = ok(0, 'injurytime');
          G.restart = { k: 'kickoff', side: 0, at: { x: 50, y: 0 }, why: 'the goal' }; out.back = [ok(0, 'backinit'), ok(1, 'backinit')];
          G.restart.why = 'the second half'; out.half = ok(0, 'backinit');
          G.restart = { k: 'penalty', side: 1, at: { x: 12, y: 0 }, why: 'foul' }; out.spot = [ok(0, 'fromthespot'), ok(1, 'fromthespot')]; G.restart = null;
          G.half = 3; G.clock = 1; out.et = [ok(0, 'goldengoal'), ok(1, 'goldengoal')];
          G.flow[1] = 8; out.cast = wSC.castSit(1, 'goldengoal'); out.again = wSC.castSit(1, 'goldengoal');
          return out; })()""")
        check(si['start'] == [] and si['injury'][:2] == [True, False] and si['level'] is False and si['back'] == [True, False] and si['half'] is False and si['spot'] == [False, True] and si['et'] == [True, True] and si['cast'] == '' and si['again'] == 'Once a match.',
              'situation powers: none at the start; Injury Time behind past 85\', Back in It at the kick-off after conceding, From the Spot at your penalty, Golden Goal in extra time; once a match each', si)
        sp = await pg.evaluate("""(() => { let a = 0, b = 0, n = 300; __go(); const G = wSC.G, k = __ix(0, 'kobold'), g = wSC.L.pl.findIndex(p => p.side === 1 && p.role === 'keeper');
          for (let t = 0; t < n; t++) { if (wSC.penKick(k, g, { aim: 'left', pow: 'placed' }, { dive: 'left', early: true }).res === 'goal') a++; G.spot[0] = true; if (wSC.penKick(k, g, { aim: 'left', pow: 'placed' }, { dive: 'left', early: true }).res === 'goal') b++; }
          return { plain: a / n, spot: b / n, left: G.spot[0] }; })()""")
        check(sp['spot'] > sp['plain'] + .1 and sp['left'] is False, 'From the Spot: the kick is surer and harder to save, and it is used up by the kick', sp)

        # ---------- the CPU casts by its skill, every cast with a reason ----------
        cp = await pg.evaluate("""(() => { const why = [{}, {}], ult = []; let n = [0, 0];
          for (let i = 0; i < 12; i++) { const s = wSC.simMatch({ seed: 900 + i, skill: [0, 2], powers: true });
            for (const c of s.casts) { if (c.k === 'physio') continue; n[c.side]++; why[c.side][c.why] = (why[c.side][c.why] || 0) + 1; if (c.side === 1 && c.k === 'ult') ult.push(c.why); } }
          const off = wSC.simMatch({ seed: 900, skill: [1, 1] }); return { n, why, ult, off: off.casts.length, powers: off.powers }; })()""")
        w0, w1 = cp['why'][0], cp['why'][1]
        check(cp['n'][0] > 0 and set(w0) <= {'at random'} and cp['n'][1] > 0 and 'at random' not in w1 and all(w1), 'a Squire casts whatever it has, at random; an Archmage casts in the right third and at the right moments, each cast with its reason', cp)
        check(cp['ult'] and set(cp['ult']) <= {'behind', 'a close finish'} and cp['off'] == 0 and cp['powers'] is False, "an Archmage saves its ultimate for a close finish or when behind; with powers off nobody casts", cp)

        # ---------- a journey: the picks, call-ups, Auto powers, by hand ----------
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        await pg.evaluate(HELP)
        await pg.evaluate("(() => { for (const kind of ['golem', 'elf', 'ogre', 'harpy']) if (wRoster().length < 6) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern')); WG.pitch = null; wElevenSync(); wSave(); })()")

        # the pick on the Pitch tab sticks
        pk = await pg.evaluate("""(() => { wOpenCamp('pitch'); const p = wRoster()[1], row = document.querySelector(`#wCampBody [data-fid="${p.id}"]`), sel = row && row.querySelector('[data-scpw="att"]');
          const before = JSON.stringify(p.scPw); sel.value = '1'; sel.dispatchEvent(new Event('change')); const after = JSON.parse(JSON.stringify(p.scPw));
          const again = document.querySelector(`#wCampBody [data-fid="${p.id}"] [data-scpw="att"]`).value, m = wPitchPlayer(p);
          const cu = document.querySelector('#wCampBody .wcu'), cuText = cu ? cu.textContent : '';
          document.querySelector('#modalBox [data-close]') && document.querySelector('#modalBox [data-close]').click();
          return { id: p.id, before, after, again, pw: m.pw, cu: /no powers/.test(cuText), opts: sel.options.length }; })()""")
        check(pk['before'] == '{"att":0,"def":0}' and pk['after'] == {'att': 1, 'def': 0} and pk['again'] == '1' and pk['pw'] == {'att': 1, 'def': 0} and pk['opts'] == 2 and pk['cu'],
              'the Pitch tab: each player picks one of two attacking powers (and defending); the pick sticks and goes into the match; a call-up has none', pk)
        # an old save gets the defaults, and a pick survives a reload
        old = await pg.evaluate("""(id => { wSave(); const raw = JSON.parse(localStorage.getItem(wSaveKey())), R = raw.WG ? raw.WG.roster : (raw.wg || raw).roster;
          const keep = JSON.parse(JSON.stringify(raw)); const roster = (function find(o) { if (!o || typeof o !== 'object') return null; if (Array.isArray(o.roster) && o.roster.length && o.roster[0].kind) return o.roster; for (const k in o) { const r = find(o[k]); if (r) return r; } return null; })(raw);
          for (const p of roster) if (p.id !== id) delete p.scPw; wStart(raw); const a = wRoster().map(p => [p.id, JSON.stringify(p.scPw)]);
          return { mine: (a.find(x => x[0] === id) || [])[1], rest: a.filter(x => x[0] !== id).every(x => x[1] === '{"att":0,"def":0}') }; })""", pk['id'])
        check(old['mine'] == '{"att":1,"def":0}' and old['rest'], 'an old save without the picks gets the defaults; a pick made is kept', old)
        await pg.wait_for_function("UI.view === 'world' && !!WG")

        # call-ups bring none; Auto powers casts for you in Manage, and stops when switched off; the strip and the sheet
        mg = await pg.evaluate("""(() => { const why = wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); const G = wSC.G, T = G.teams[0];
          const cu = WG.scg.live.world.ids.map((id, ri) => id == null ? ri : -1).filter(ri => ri >= 0), out = { why, cuPw: cu.map(ri => T.roster[ri].pw), ownPw: T.roster.filter((m, ri) => !cu.includes(ri)).every(m => !!m.pw), auto: wSC.autoPow };
          const onPitch = wSC.L.pl.map((p, i) => [p, i]).filter(([p]) => p.side === 0 && cu.includes(p.ri)); out.cuOpts = onPitch.map(([p, i]) => [wSC.powOpt(0, i), wSC.ultOpts(0).some(o => o.i === i)]);
          for (let t = 0; t < 30 * 300 && !G.casts.some(c => c.side === 0 && c.k !== 'physio'); t++) wSC.tick(1 / 30);
          const c0 = G.casts.find(c => c.side === 0 && c.k !== 'physio'); out.cast = c0 || null; out.cuCast = G.casts.some(c => c.side === 0 && cu.includes(c.ri));
          wPitchRows(true); out.strip = { shown: !document.getElementById('wPitchPowRow').hidden, text: document.getElementById('wPitchPow').textContent };
          out.sheet = document.getElementById('wPitchSheet').textContent.includes('Their powers:');
          document.querySelector('#wPitchPow [data-scauto]').click(); out.off = wSC.autoPow; const n = G.casts.filter(c => c.side === 0 && c.k !== 'physio').length;
          for (let t = 0; t < 30 * 120 && wSC.phase !== 'over'; t++) wSC.tick(1 / 30); out.after = G.casts.filter(c => c.side === 0 && c.k !== 'physio').length - n;
          out.them = G.casts.filter(c => c.side === 1).length;
          wPitchLeaveGame(); return out; })()""")
        check(mg['why'] == '' and mg['cuPw'] and all(x is None for x in mg['cuPw']) and mg['ownPw'] and all(o[0] is None and not o[1] for o in mg['cuOpts']),
              'call-ups bring no powers (none to cast, no ultimate); your own players bring theirs', mg)
        check(mg['auto'] and mg['cast'] and mg['cast']['why'] not in ('', 'by hand') and not mg['cuCast'] and mg['strip']['shown'] and 'Auto powers' in mg['strip']['text'] and 'Flow' in mg['strip']['text'] and mg['sheet'],
              'Manage: Auto powers on, and your captain casts for your side with its reason; the Powers strip shows flow and the song; the team sheet shows their powers', mg)
        check(mg['off'] is False and mg['after'] == 0 and mg['them'] > 0, 'Auto powers off: your side casts nothing, theirs goes on casting', mg)

        # by hand: Q casts your player's power; the strip offers it; it's drawn
        bh = await pg.evaluate("""(() => { wPitchGame({ mode: 'play', seed: 5 }); const G = wSC.G; for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          wSC.pause(true); G.flow[0] = 8; const i = wSC.L.pl.findIndex(p => p.side === 0 && p.role === 'forward'); wSC.give(i); wSC.now = 100; wSC.input({ steer: [0, 0] });
          wPitchRows(true); const strip = document.getElementById('wPitchPow').textContent; return { me: wSC.me, i, strip, has: !!document.querySelector('#wPitchPow [data-scpow="pow"]') }; })()""")
        await pg.keyboard.press('q')
        bh2 = await pg.evaluate("(() => { const c = wSC.G.casts.slice(-1)[0] || null; let drawn = true; try { wSC.render(); } catch (e) { drawn = String(e); } const r = wSC.castMine('ult'); return { c, drawn, ult: r }; })()")
        check(bh['me'] == bh['i'] and bh['has'] and 'Q:' in bh['strip'] and bh2['c'] and bh2['c']['why'] == 'by hand' and bh2['c']['side'] == 0 and bh2['drawn'] is True and 'song' in bh2['ult'],
              'You play: the strip offers your player\'s power, Q casts it (by hand, in This match), and it is drawn; the ultimate waits for the song', {'bh': bh, 'bh2': bh2})
        await pg.evaluate("wLeavePitch()")

        # ---------- How to play ----------
        hp = await pg.evaluate("(() => { renderHelp(); const a = document.getElementById('wPitchHowPow'), b = document.getElementById('wHelpPitchPow'); return [a ? a.textContent : '', b ? b.textContent : '']; })()")
        check(all(w in hp[0] for w in ('flow', 'song', 'ultimate', 'curse', 'physio', 'situation powers', 'Auto powers', 'Injury Time', 'open play', 'one cast at a time')) and 'pick' in hp[1], 'How to play: soccer powers, flow, the song, the ultimate, curses and the physio, situation powers and Auto powers', hp)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
