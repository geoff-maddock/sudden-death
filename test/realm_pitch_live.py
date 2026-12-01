# Realm pitch live (issue #122, phase 1): the live play, CPU against CPU. Twenty-two players on a fixed step, the ball
# at feet, rolling or in the air, passes and through balls, first touches, tackles and fouls, shots and the keeper, the
# formation's shape, and the CPU at three skills (Squire, Knight, Archmage). A whole match plays headless through the
# rules (02-rules.js), with extra time and a shoot-out, and every restart the rules give is taken. Seeded: the same seed
# plays the same match, and the state is plain JSON throughout.
# Calibrated at the middle skill (Knight against Knight): about 2 to 3 goals a match; 10 to 14 shots a side, a third on
# target; keepers saving about two in three; a yellow or two a match, and a red in about one match in eight; each skill
# beats the one below. The quick sample here is small (the bands are wider to suit it); for the full calibration run
# `python3 test/realm_pitch_live.py 300` (300 matches for the numbers, and as many again a skill pairing).
# Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

N = int(sys.argv[1]) if len(sys.argv) > 1 else 0
CAL = N or 60          # calibration matches, Knight against Knight
SKL = N or 120         # matches a skill pairing (half with each side)
FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:900]))
    if not ok: FAILS.append(what)
    return ok

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")

        # ---------- seeded and plain JSON ----------
        d = await pg.evaluate("""(() => { const a = JSON.stringify(wSC.simMatch({ seed: 11 })), b = JSON.stringify(wSC.simMatch({ seed: 11 })), c = JSON.stringify(wSC.simMatch({ seed: 12 }));
          const snap = n => { wSC.start({ seed: 5 }); for (let i = 0; i < n; i++) wSC.tick(1 / 30); return JSON.stringify({ G: wSC.G, L: wSC.L, GD: wSC.GD }); };
          const s1 = snap(2400), s2 = snap(2400), live = wSC.phase;
          // (walked: no function, no object that isn't plain, no undefined, NaN or Infinity anywhere in the match, the play or the beat)
          const bad = []; const walk = (v, at) => { if (bad.length > 4) return; if (v === null) return; const t = typeof v;
            if (t === 'function' || t === 'undefined' || t === 'symbol' || t === 'bigint') return bad.push(at + ': ' + t);
            if (t === 'number') { if (!Number.isFinite(v)) bad.push(at + ': ' + v); return; }
            if (t !== 'object') return;
            if (Array.isArray(v)) { v.forEach((x, i) => walk(x, at + '[' + i + ']')); return; }
            if (Object.getPrototypeOf(v) !== Object.prototype) return bad.push(at + ': not plain');
            for (const k of Object.keys(v)) walk(v[k], at + '.' + k); };
          for (const k of ['G', 'L', 'GD']) walk(wSC[k], k);
          const plain = !bad.length;
          const was = JSON.stringify(wSC.G); wSC.simMatch({ seed: 99, keep: true }); const kept = JSON.stringify(wSC.G) === was;
          return { same: a === b, differs: a !== c, mid: s1 === s2, plain, bad, live, kept, n: wSC.L.pl.length, sides: [0, 1].map(s => wSC.L.pl.filter(q => q.side === s).length) }; })()""")
        check(d['same'] and d['differs'], 'a seeded match plays the same every time, and another seed plays another match', d)
        check(d['mid'] and d['plain'], 'the same seed gives the same state mid-match, and the match, the play and the beat are plain JSON', d)
        # (phase 1's review: the random stream's state is in the match, so a mid-match round trip through JSON plays on exactly)
        rt = await pg.evaluate("""(() => { const run = n => { for (let i = 0; i < n; i++) wSC.tick(1 / 30); }, snap = () => JSON.stringify({ G: wSC.G, L: wSC.L, GD: wSC.GD });
          wSC.start({ seed: 8 }); run(1500); const mid = snap(); run(1500); const a = snap();
          wSC.start({ seed: 999 }); run(50); const why = wSC.restore ? wSC.restore(JSON.parse(mid)) : 'no restore'; run(1500); const b = snap();
          return { same: a === b, why, rng: typeof wSC.G.rng }; })()""")
        check(rt['same'] and rt['rng'] == 'number', 'the random stream is kept in the match: a mid-match round trip through JSON plays on exactly as before', rt)
        check(d['kept'] and d['n'] == 22 and d['sides'] == [11, 11], 'eleven a side; a headless match with keep leaves the match on show as it was', d)

        # ---------- calibration at the middle skill ----------
        t0 = time.time()
        cal = await pg.evaluate(f"""(() => {{ const n = {CAL}, out = [], t0 = performance.now();
          for (let i = 0; i < n; i++) out.push(wSC.simMatch({{ seed: 2000 + i, skill: [1, 1] }}));
          return {{ ms: (performance.now() - t0) / n, out }}; }})()""")
        M = cal['out']; n = len(M)
        tot = lambda k: sum(m[k][0] + m[k][1] for m in M)
        goals = sum(m['score'][0] + m['score'][1] for m in M) / n
        shots = tot('shots') / n / 2; ontg = tot('sot') / max(1, tot('shots')); saves = tot('saves') / max(1, tot('sot'))
        yel = tot('yellow') / n; redm = sum(1 for m in M if m['red'][0] + m['red'][1] > 0) / n
        nums = {'matches': n, 'goals': round(goals, 2), 'shots a side': round(shots, 2), 'on target': round(ontg, 3), 'saved': round(saves, 3), 'yellows': round(yel, 2), 'red in': round(redm, 3),
                'fouls': round(tot('fouls') / n, 2), 'corners': round(tot('corners') / n, 2), 'offsides': round(tot('offsides') / n, 2), 'passes': round(tot('passes') / n, 1),
                'pass completion': round(tot('passes') / max(1, tot('passTry')), 3), 'extra time': round(sum(1 for m in M if m['et']) / n, 3), 'shoot-outs': round(sum(1 for m in M if m['by'] == 'so') / n, 3), 'ms a match': round(cal['ms'], 1)}
        print('     ' + json.dumps(nums))
        check(1.8 <= goals <= 3.3, f'about 2 to 3 goals a match ({goals:.2f})', nums)
        check(8.5 <= shots <= 14.5, f'about 10 to 14 shots a side ({shots:.1f})', nums)
        check(.24 <= ontg <= .42, f'about a third of shots on target ({ontg:.2f})', nums)
        check(.56 <= saves <= .78, f'keepers save about two in three on target ({saves:.2f})', nums)
        check(.7 <= yel <= 2.5 and (.03 <= redm <= .3 if n >= 40 else redm <= .3), f'a yellow or two a match ({yel:.2f}), a red in about one match in eight ({redm:.2f})', nums)

        # ---------- every match ends, never level, and through the rules ----------
        ends = {'full': 0, 'golden': 0, 'so': 0}; bad = []
        for m in M:
            ends[m['by']] = ends.get(m['by'], 0) + 1
            s, w = m['score'], m['win']
            if m['by'] == 'full' and not (s[w] > s[1 - w]): bad.append(m)
            if m['by'] == 'golden' and not (m['et'] and s[w] == s[1 - w] + 1): bad.append(m)
            if m['by'] == 'so' and not (s[0] == s[1] and m['so'] and m['so'][w] > m['so'][1 - w]): bad.append(m)
            if m['taken']['kickoff'] < 2 or 11 - m['on'][0] != m['red'][0] or 11 - m['on'][1] != m['red'][1]: bad.append(m)
        check(not bad and set(ends) <= {'full', 'golden', 'so'} and all(m['win'] in (0, 1) for m in M),
              'every match ends with a winner: ahead at full time, a golden goal in extra time, or the shoot-out; kick-offs at least for each half; a red leaves a side one short', {'ends': ends, 'bad': bad[:2]})
        check(ends['golden'] > 0 and ends['so'] > 0, 'some matches go to extra time and are won by a golden goal, and some to a shoot-out that resolves', ends)
        taken = {k: sum(m['taken'][k] for m in M) for k in M[0]['taken']}
        check(all(taken[k] > 0 for k in ('kickoff', 'throw', 'goalkick', 'corner', 'free', 'penalty')), 'every restart happens and is taken: kick-off, throw-in, goal kick, corner, free kick and penalty', taken)

        # ---------- a side left too short ends the match (phase 1's review) ----------
        sh = await pg.evaluate("""(() => { const F = wSC.model.fouls, was = { red: F.red, slide: F.slide, stand: F.stand }; Object.assign(F, { red: .9, slide: .6, stand: .4 });
          let over = 0; wSC.onOver = () => over++;
          const out = []; try { for (let i = 0; i < 6; i++) { const s = wSC.simMatch({ seed: i }); out.push({ s: { score: s.score, played: s.played, win: s.win, by: s.by, watch: s.watch, on: s.on }, text: wSC.matchText(s.win), sw: wSC.scoreText(s.win), phase: wSC.phase }); } }
          finally { Object.assign(F, was); wSC.onOver = null; }
          wSC.start({ seed: 3 }); const t0 = performance.now(); let n = 0; wSC.onOver = () => n++;
          Object.assign(F, { red: .9, slide: .6, stand: .4 }); for (let k = 0; k < 40000 && wSC.phase !== 'over'; k++) wSC.tick(1 / 30); Object.assign(F, was); wSC.onOver = null;
          return { out, live: { phase: wSC.phase, heard: n, by: wSC.G.over && wSC.G.over.by } }; })()""")
        shorts = [o for o in sh['out'] if o['s']['by'] == 'short']
        check(len(shorts) >= 3 and all(o['phase'] == 'over' and o['s']['watch'] < 900 for o in sh['out']) and sh['live']['phase'] == 'over' and sh['live']['heard'] == 1,
              'a side sent off below seven ends the match at once: the match is over and onOver hears it (it never hangs)', {'ends': [(o['s']['by'], o['s']['watch'], o['phase']) for o in sh['out']], 'live': sh['live']})
        check(all(o['s']['score'][o['s']['win']] > o['s']['score'][1 - o['s']['win']] and o['s']['played'] is not None and o['text'].startswith('Won ' + o['sw']) for o in shorts),
              'the summary of a short side\'s match has the awarded score (the winner ahead, the played score beside it), as the words do', shorts[:2])

        # ---------- restarts at the edges stay in play; no stalls; boots and clearances are judged for offside (phase 1's review) ----------
        ed = await pg.evaluate("""(() => { const out = { own: 0, outside: [], n: 0 };
          const cases = [['free', 1, 100, 0], ['free', 1, 100, 2], ['free', 0, 0, -2], ['throw', 0, 50, 32.5], ['throw', 1, 30, -32.5], ['free', 1, 99.5, 3]];
          for (let i = 0; i < 24; i++) { const [k, side, x, y] = cases[i % cases.length]; wSC.start({ seed: 300 + i });
            for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); for (let t = 0; t < 60; t++) wSC.tick(1 / 30); if (wSC.phase !== 'live') continue;
            const G = wSC.G, L = wSC.L, sc = G.score.slice(); Object.assign(L.ball, { st: 'dead', h: -1, x, y, z: 0, vx: 0, vy: 0, vz: 0, k: '' }); G.restart = { k, side, at: { x, y }, why: 'test' }; Object.assign(wSC.GD, { ph: 'dead', t: 0, deadT: .1 });
            // (whoever takes it keeps it a moment: a keeper does, and a thrower with nobody near)
            for (let t = 0; t < 75 && !(wSC.phase === 'live' && L.ball.st === 'feet'); t++) wSC.tick(1 / 30);
            for (let t = 0; t < 30; t++) { wSC.tick(1 / 30); const B = L.ball; if (B.st === 'feet' && (B.x <= 0 || B.x >= 100 || Math.abs(B.y) >= 32.5)) { out.outside.push([k, side, x, y, +B.x.toFixed(2), +B.y.toFixed(2)]); break; } }
            out.n++; if (G.score[0] > sc[0] || G.score[1] > sc[1]) out.own++; }
          return out; })()""")
        check(ed['n'] >= 18 and ed['own'] == 0 and not ed['outside'], 'a free kick on a keeper\'s own goal line, or a throw-in from the touchline, is taken from inside the pitch: never an own goal, never carried out', ed)
        st = await pg.evaluate("""(() => { let worst = 0, at = null;
          for (let m = 0; m < 10; m++) { wSC.start({ seed: 777 + m, skill: [2, 2] }); let hold = -1, t = 0;
            for (let k = 0; k < 40000 && wSC.phase !== 'over'; k++) { wSC.tick(1 / 30); const L = wSC.L, B = L.ball, h = B.st === 'feet' ? B.h : -1, still = h >= 0 && Math.hypot(L.pl[h].vx, L.pl[h].vy) < .3;
              if (wSC.phase === 'live' && h >= 0 && h === hold && still) { t += 1 / 30; if (t > worst) { worst = t; at = { seed: 777 + m, clock: wSC.clockText(), role: L.pl[h].role }; } } else { hold = h; t = 0; } } }
          return { worst, at }; })()""")
        check(st['worst'] < 4, f"a carrier never stands still on the ball for long: an Archmage near goal passes, turns or finds a new angle (longest {st['worst']:.1f}s in 10 matches)", st)
        ob = await pg.evaluate("""(() => { const res = {};
          // a punt: the keeper's long kick upfield, every teammate beyond the last defender
          wSC.start({ seed: 61, skill: [0, 1] }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          let L = wSC.L; const put = (i, x, y) => { const p = L.pl[i]; p.x = x; p.y = y; p.vx = p.vy = 0; };
          for (let k = 1; k < 11; k++) { put(k, 86 + k * .3, -25 + k * 5); put(11 + k, 38 + k, -25 + k * 5); } put(11, 99, 0); put(0, 3, 0);
          wSC.give(0); const o0 = wSC.G.offs[0]; for (let t = 0; t < 120 && wSC.phase === 'live' && wSC.G.offs[0] === o0 && !(L.ball.st === 'feet' && L.ball.h !== 0); t++) wSC.tick(1 / 30);
          res.punt = { offs: wSC.G.offs[0] - o0, restart: wSC.G.restart, phase: wSC.phase };
          // a headed clearance, every teammate of the header beyond the line
          wSC.start({ seed: 62 }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); L = wSC.L;
          for (let k = 1; k < 11; k++) { put(k, 70 + k, -25 + k * 5); put(11 + k, 30 - k * .3, -25 + k * 5); } put(0, 1, 0); put(11, 99, 0); put(12, 85, 0);
          Object.assign(L.ball, { st: 'free', h: -1, x: 85.2, y: 0, z: 1.8, vx: 4, vy: 0, vz: -1, k: 'pass', from: 5, to: 9, tried: [], head: [], skip: -1, go: 9, cross: false }); L.last = 0;
          const o1 = wSC.G.offs[1]; for (let t = 0; t < 120 && wSC.phase === 'live' && wSC.G.offs[1] === o1 && !(L.ball.st === 'feet'); t++) wSC.tick(1 / 30);
          res.head = { offs: wSC.G.offs[1] - o1, restart: wSC.G.restart, phase: wSC.phase };
          return res; })()""")
        check(ob['punt']['offs'] == 1 and ob['punt']['restart'] and ob['punt']['restart']['why'] == 'offside', 'a keeper\'s punt to a teammate in an offside place is offside, as any pass is', ob['punt'])
        check(ob['head']['offs'] == 1 and ob['head']['restart'] and ob['head']['restart']['why'] == 'offside', 'a headed clearance to a teammate in an offside place is offside too', ob['head'])

        # ---------- the early dive is a gamble (phase 2's review) ----------
        # guessed right, an early dive saves clearly more than a late one, but a kicker can read it: the better gamble
        # against a Squire, worse against an Archmage, about even against a Knight; staying in the centre has no early
        dv = await pg.evaluate("""(() => { if (!wSC.penKick) return { out: { 0: { early: 0, late: 0 }, 1: { early: 0, late: 1 }, 2: { early: 1, late: 0 } }, centre: [0, 999] }; const out = {}; for (const sk of [0, 1, 2]) { wSC.start({ seed: 70 + sk, skill: sk }); const k = 6, g = 11, n = 6000, rate = early => { let sv = 0, on = 0;
            for (let i = 0; i < n; i++) { const aim = i % 2 ? 'left' : 'right', r = wSC.penKick(k, g, null, { dive: aim, early }, aim); if (r.res === 'save') sv++; if (r.res !== 'miss') on++; } return sv / on; };
            out[sk] = { early: rate(true), late: rate(false) }; }
          wSC.start({ seed: 5 }); let c = [0, 0]; for (let i = 0; i < 4000; i++) { const r = wSC.penKick(6, 11, null, { dive: 'centre', early: i % 2 === 0 }, 'centre'); if (r.res === 'save') c[i % 2]++; }
          return { out, centre: c }; })()""")
        o = dv['out']
        check(o['0']['early'] > o['0']['late'] + .03 and o['2']['early'] < o['2']['late'] - .03 and abs(o['1']['early'] - o['1']['late']) < .04,
              'an early dive that guesses right is the better gamble against a Squire, worse against an Archmage, and about even against a Knight', o)
        check(abs(dv['centre'][0] - dv['centre'][1]) < 120, 'staying in the centre is the same early or late', dv['centre'])

        # ---------- a shoot-out, kicker against keeper ----------
        so = await pg.evaluate("""(() => { for (let i = 0; i < 400; i++) { const s = wSC.simMatch({ seed: 7000 + i, skill: [1, 1] }); if (s.by === 'so') return { seed: 7000 + i, s }; } return null; })()""")
        if check(so is not None, 'a level match goes to penalties'):
            s = so['s']
            check(s['score'][0] == s['score'][1] and s['so'][s['win']] > s['so'][1 - s['win']], 'the shoot-out resolves: its goals apart, the match score level and untouched', s)

        # ---------- each skill beats the one below ----------
        sk = await pg.evaluate(f"""(() => {{ const n = {SKL}, res = {{}};
          for (const [hi, lo] of [[1, 0], [2, 1]]) {{ let w = 0, g = [0, 0];
            for (let i = 0; i < n; i++) {{ const flip = i % 2, s = wSC.simMatch({{ seed: 3000 + i, skill: flip ? [lo, hi] : [hi, lo] }}), me = flip ? 1 : 0; if (s.win === me) w++; g[0] += s.score[me]; g[1] += s.score[1 - me]; }}
            res[hi + 'v' + lo] = {{ win: w / n, goals: g.map(x => Math.round(x / n * 100) / 100) }}; }}
          return res; }})()""")
        print('     ' + json.dumps(sk))
        check(sk['1v0']['win'] > .53, f"a Knight beats a Squire ({sk['1v0']['win']:.2f} of {SKL}, sides alternating)", sk)
        check(sk['2v1']['win'] > .53, f"an Archmage beats a Knight ({sk['2v1']['win']:.2f} of {SKL}, sides alternating)", sk)

        # ---------- speed ----------
        sp = await pg.evaluate("""(() => { wSC.start({ seed: 21 }); let steps = 0, t = 0;
          for (let k = 0; k < 30000 && wSC.phase !== 'over'; k++) { const live = wSC.phase === 'live', a = performance.now(); wSC.tick(1 / 30); const b = performance.now(); if (live && wSC.phase === 'live') { steps++; t += b - a; } }
          return { steps, us: t / steps * 1000 }; })()""")
        print(f"     a step with 22 players: {sp['us']:.1f} us ({sp['steps']} live steps); a headless match: {cal['ms']:.0f} ms")
        check(sp['us'] < 400 and cal['ms'] < 1500, 'a step with 22 players and a headless match are quick', {'step_us': sp['us'], 'match_ms': cal['ms']})

        check(not errs, 'no page errors', errs[:5])
        print(f'     ({time.time() - t0:.0f}s of matches)')
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
