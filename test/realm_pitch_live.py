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
SKL = N or 80          # matches a skill pairing (half with each side)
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
          const plain = ['G', 'L', 'GD'].every(k => { const v = wSC[k], j = JSON.stringify(v); return j === JSON.stringify(JSON.parse(j)); });
          const was = JSON.stringify(wSC.G); wSC.simMatch({ seed: 99, keep: true }); const kept = JSON.stringify(wSC.G) === was;
          return { same: a === b, differs: a !== c, mid: s1 === s2, plain, live, kept, n: wSC.L.pl.length, sides: [0, 1].map(s => wSC.L.pl.filter(q => q.side === s).length) }; })()""")
        check(d['same'] and d['differs'], 'a seeded match plays the same every time, and another seed plays another match', d)
        check(d['mid'] and d['plain'], 'the same seed gives the same state mid-match, and the match, the play and the beat are plain JSON', d)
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
        check(sk['1v0']['win'] > .55, f"a Knight beats a Squire ({sk['1v0']['win']:.2f} of {SKL}, sides alternating)", sk)
        check(sk['2v1']['win'] > .55, f"an Archmage beats a Knight ({sk['2v1']['win']:.2f} of {SKL}, sides alternating)", sk)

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
