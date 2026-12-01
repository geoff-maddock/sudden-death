# Realm pitch tactics (issue #122, phase 4): tactics, set pieces and the read. Press high, sit deep and counter change
# the play itself (where the line sits, how close the carrier is pressed, how much goes long), and each is the better
# pick somewhere without deciding matches. Each set-piece choice is what's taken and has a case where it's better. The
# team sheet shows the other side's habits and a suggestion. A Knight presses when behind late; an Archmage reads a
# repeated corner, a penalty side and your tactic, and adjusts. Throw-ins come a few a match. Asserts; exits nonzero
# on failure. The quick check runs small samples with wide bands; `python3 test/realm_pitch_tactics.py lab` runs
# 300 matches a pairing and 300 set pieces a seed base, bands tight.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

LAB = len(sys.argv) > 1 and sys.argv[1] == 'lab'
FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:900]))
    if not ok: FAILS.append(what)
    return ok

HELP = r"""
window.__K = { home: ['golem', 'troll', 'dwarf', 'minotaur', 'ogre', 'werewolf', 'vampire', 'witch', 'lich', 'harpy', 'wraith', 'zombie', 'skeleton'],
  away: ['spider', 'gorgon', 'kobold', 'goblin', 'skeleton', 'elf', 'dwarf', 'troll', 'witch', 'harpy', 'vampire', 'werewolf', 'zombie'],
  fast: ['spider', 'harpy', 'goblin', 'werewolf', 'elf', 'kobold', 'wraith', 'vampire', 'harpy', 'goblin', 'werewolf', 'elf', 'skeleton'],
  big: ['golem', 'troll', 'ogre', 'minotaur', 'troll', 'werewolf', 'vampire', 'witch', 'lich', 'harpy', 'ogre', 'zombie', 'skeleton'],
  small: ['spider', 'goblin', 'kobold', 'goblin', 'skeleton', 'elf', 'kobold', 'wraith', 'witch', 'harpy', 'vampire', 'goblin', 'elf'],
  att: ['skeleton', 'minotaur', 'werewolf', 'harpy', 'ogre', 'vampire', 'elf', 'witch', 'gorgon', 'harpy', 'minotaur', 'zombie', 'troll'] };
// A's tactic against B's on a roster, n matches with the sides alternating, both locked: { win, goals, line, pressD, long }
window.__vs = (A, B, club, n) => { const k = __K[club]; let w = 0; const m = { g: [0, 0], line: [0, 0], press: [0, 0], long: [0, 0] };
  for (let i = 0; i < n; i++) { const f = i % 2, s = wSC.simMatch({ seed: 6000 + i, skill: 1, teams: [{ name: 'A', kinds: k }, { name: 'B', kinds: k }], tac: f ? [B, A] : [A, B], tacLock: true }), me = f ? 1 : 0;
    if (s.win === me) w++; m.g[0] += s.score[me]; m.g[1] += s.score[1 - me]; m.line[0] += s.line[me]; m.line[1] += s.line[1 - me]; m.press[0] += s.pressD[me]; m.press[1] += s.pressD[1 - me]; m.long[0] += s.longShare[me]; m.long[1] += s.longShare[1 - me]; }
  const r = a => a.map(x => Math.round(x / n * 100) / 100); return { win: w / n, goals: r(m.g), line: r(m.line), pressD: r(m.press), long: r(m.long) }; };
// a set piece n times: goal, shot and kept rates
window.__spAt = (o, n, base) => { let g = 0, sh = 0, kp = 0, m = 0, picks = new Set(); for (let i = 0; i < n; i++) { const r = wSC.spTrial(Object.assign({ seed: base + i, skill: 1 }, o)); if (!r) continue; m++; g += r.goal; sh += r.shot; kp += r.kept; picks.add(r.pick); }
  return { goal: g / m, shot: sh / m, kept: kp / m, picks: [...picks] }; };
window.__sp = (o, n) => { let g = 0, sh = 0, kp = 0, m = 0, picks = new Set(); for (let i = 0; i < n; i++) { const r = wSC.spTrial(Object.assign({ seed: 100 + i, skill: 1 }, o)); if (!r) continue; m++; g += r.goal; sh += r.shot; kp += r.kept; picks.add(r.pick); }
  return { goal: g / m, shot: sh / m, kept: kp / m, picks: [...picks] }; };
0"""

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1280, 'height': 1000})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
        await pg.evaluate(HELP)

        # ---------- tactics change the play ----------
        b = await pg.evaluate("(() => ({ pd: __vs('press', 'deep', 'away', 10), cp: __vs('counter', 'press', 'away', 10) }))()")
        pd, cp = b['pd'], b['cp']
        check(pd['line'][0] > pd['line'][1] + 10 and cp['line'][1] > cp['line'][0] + 5, 'the line: a high press holds it far up the pitch, sitting deep and countering much lower', b)
        check(pd['pressD'][0] < pd['pressD'][1] - .2, 'pressing high closes the carrier down closer than sitting deep', b)
        check(cp['long'][0] > cp['long'][1] + .08 and cp['long'][0] > pd['long'][1] + .08, 'a counter plays much more of it long than a press or a deep side', b)

        # ---------- each tactic is the better pick somewhere, and none decides matches ----------
        # (quick: a small sample with a wide band; `python3 test/realm_pitch_tactics.py lab` runs 300 a pairing, bands tight)
        n = 300 if LAB else 40
        m = await pg.evaluate(f"(() => ({{ pressOverDeep: __vs('press', 'deep', 'fast', {n}), deepOverCounter: __vs('deep', 'counter', 'fast', {n}), counterOverPress: __vs('counter', 'press', 'home', {n}) }}))()")
        print('     ' + json.dumps({k: v['win'] for k, v in m.items()}))
        bar = .52 if LAB else .45
        check(m['pressOverDeep']['win'] > bar, f"pressing high is the better pick against a deep side for a quick team ({m['pressOverDeep']['win']:.2f})", m['pressOverDeep'])
        check(m['deepOverCounter']['win'] > bar, f"sitting deep is the better pick against a counter for a quick team ({m['deepOverCounter']['win']:.2f})", m['deepOverCounter'])
        check(m['counterOverPress']['win'] > bar, f"the counter is the better pick against a press for a big, strong team ({m['counterOverPress']['win']:.2f})", m['counterOverPress'])
        check(all(v['win'] < .78 for v in m.values()), 'no tactic decides matches', {k: v['win'] for k, v in m.items()})

        # ---------- set pieces: each choice is taken; what holds, ahead on each of three seed bases (phase 4's review) ----------
        # (quick: 100 a seed base, the claim pooled over the three; lab: 300 a base, and ahead on each base)
        k = 300 if LAB else 100
        sp = await pg.evaluate(f"""(() => {{ const att = {{ name: 'ATT', kinds: __K.att }}, D = {{ name: 'D', kinds: __K.small }}, n = {k}, out = {{}};
          const per = (o, pick) => [100, 5000, 20000].map(b => __spAt(Object.assign({{ teams: [att, D], pick }}, o), n, b));
          const c = {{ k: 'corner', side: 0, at: {{ x: 100, y: 32.5 }} }}, fw = {{ k: 'free', side: 0, at: {{ x: 82, y: 24 }} }}, own = {{ k: 'free', side: 0, at: {{ x: 30, y: 10 }} }}, th = {{ k: 'throw', side: 0, at: {{ x: 80, y: 32.5 }} }};
          for (const pick of ['near', 'far', 'short']) out['corner:' + pick] = per(c, pick);
          for (const pick of ['shoot', 'cross']) out['fkw:' + pick] = per(fw, pick);
          for (const pick of ['short', 'long']) {{ out['ownP:' + pick] = per(Object.assign({{ tac: ['counter', 'press'] }}, own), pick); out['ownD:' + pick] = per(Object.assign({{ tac: ['counter', 'deep'] }}, own), pick); out['thr:' + pick] = per(th, pick); }}
          return out; }})()""")
        each = lambda a, b, key: all(x[key] > y[key] for x, y in zip(sp[a], sp[b])) if LAB else sum(x[key] for x in sp[a]) > sum(y[key] for y in sp[b])
        where = 'on every seed base' if LAB else 'pooled over three seed bases'
        pct = {kk: [[round(x['goal'] * 100), round(x['shot'] * 100), round(x['kept'] * 100)] for x in v] for kk, v in sp.items()}
        print('     set pieces, three seed bases [goal %, shot %, kept %]: ' + json.dumps(pct))
        check(all(len(x['picks']) == 1 and x['picks'][0] == kk.split(':')[1] for kk, v in sp.items() for x in v), 'each set-piece choice is the one taken (the log has the pick)', {kk: [x['picks'] for x in v] for kk, v in sp.items()})
        check(each('corner:short', 'corner:near', 'shot') and each('corner:short', 'corner:far', 'shot'), 'a short corner, cut back along the ground, makes the most shots, ' + where, pct)
        check(each('fkw:cross', 'fkw:shoot', 'goal'), 'a free kick from wide: crossing beats a shot from that angle, ' + where, pct)
        check(each('ownP:long', 'ownP:short', 'kept') and each('ownD:short', 'ownD:long', 'kept'), 'a free kick in your own half: long keeps it against a press, short keeps it against a deep side, ' + where, pct)
        check(each('thr:long', 'thr:short', 'shot'), 'a long throw into the box makes more shots than a short one, ' + where, pct)

        # ---------- the team sheet ----------
        sh = await pg.evaluate("""(() => { wSC.start({ seed: 31, teams: [{ name: 'Us', kinds: __K.home }, { name: 'Them', kinds: __K.away }], tac: ['counter', 'press'] });
          for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); const S = wSC.sheet(0); return S; })()""")
        check(sh['name'] == 'Them' and sh['tac'] == 'press' and sh['form'] and 'corner' in sh and 'pen' in sh and sh['danger']['n'] and sh['suggest']['tac'] == 'counter' and 'long behind them' in sh['suggest']['why'],
              'the team sheet shows their tactic, formation, corners, penalties and danger man, and the suggestion with its reason ("they press high: play it long behind them")', sh)

        # ---------- the read ----------
        rd = await pg.evaluate("""(() => { const out = {}, out2 = (G) => { Object.assign(wSC.L.ball, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); wSC.L.last = 0; for (let t = 0; t < 10 && wSC.phase === 'live'; t++) wSC.tick(1 / 30); };
          // a Knight behind late presses; the team sheet, drawn as the whistle is announced, already shows it
          wSC.start({ seed: 32, skill: [1, 1], tac: ['counter', 'deep'] }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const G = wSC.G; G.half = 2; G.clock = G.plen * .8; G.score = [1, 0]; out.before = G.tac[1]; let seen = null; const o = wSC.onPhase; wSC.onPhase = ph => { if (ph === 'dead' && seen == null) seen = wSC.sheet(0).tac; };
          out2(G); wSC.onPhase = o; out.knight = G.tac[1]; out.why = (G.tacLog.slice(-1)[0] || {}).why; out.sheet = seen;
          // a Squire behind late doesn't
          wSC.start({ seed: 32, skill: [1, 0], tac: ['counter', 'deep'] }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const H = wSC.G; H.half = 2; H.clock = H.plen * .8; H.score = [1, 0]; out2(H); out.squire = H.tac[1];
          // in Watch, your change on the bar lands at the next whistle
          wSC.start({ seed: 34, skill: [1, 1], tac: ['counter', 'counter'], mode: 'watch' }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          wSC.setTac('deep'); out.queued = wSC.tacNext; out2(wSC.G); out.watch = [wSC.G.tac[0], wSC.tacNext];
          return out; })()""")
        check(rd['before'] == 'deep' and rd['knight'] == 'press' and rd['why'] == 'behind late' and rd['squire'] == 'deep', 'a Knight behind late switches to pressing high at the next stoppage; a Squire doesn\'t read the game', rd)
        check(rd['sheet'] == 'press', 'the team sheet, drawn as that whistle is announced, shows the tactic they have changed to', rd)
        check(rd['queued'] == 'deep' and rd['watch'] == ['deep', None], 'in Watch, a tactic picked on the bar in play lands at the next stoppage', rd)
        ar = await pg.evaluate("""(() => { const out = {}; wSC.start({ seed: 33, skill: [1, 2], tac: ['deep', 'press'] }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const G = wSC.G, L = wSC.L, out2 = () => { Object.assign(L.ball, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); L.last = 1; for (let t = 0; t < 10 && wSC.phase === 'live'; t++) wSC.tick(1 / 30); for (let t = 0; t < 200 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); };
          const corner = () => { Object.assign(L.ball, { st: 'dead', h: -1, x: 100, y: 32.5, z: 0, vx: 0, vy: 0, vz: 0, k: '' }); G.restart = { k: 'corner', side: 0, at: { x: 100, y: 32.5 }, why: 't' }; Object.assign(wSC.GD, { ph: 'dead', t: 0, deadT: .1, labPick: { side: 0, k: 'corner', pick: 'near' } }); for (let t = 0; t < 60 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); };
          // you change to press: at the whistle it lands on, the Archmage hasn't seen it yet; after a stretch of play under it, it answers
          wSC.setTac('press'); out2(); out.landed = [G.tac[0], G.tac[1]]; for (let t = 0; t < 30 * 120 && G.tacT[0] < 45 && G.tac[1] !== 'counter'; t++) wSC.tick(1 / 30); out.seen = G.tacT[0]; out2(); out.later = G.tac[1]; out.why = (G.tacLog.slice(-1)[0] || {}).why || '';
          corner(); corner(); corner();
          Object.assign(L.ball, { st: 'dead', h: -1, x: 100, y: 32.5, z: 0, vx: 0, vy: 0, vz: 0, k: '' }); G.restart = { k: 'corner', side: 0, at: { x: 100, y: 32.5 }, why: 't' }; Object.assign(wSC.GD, { ph: 'dead', t: 0, deadT: .1 });
          for (let t = 0; t < 40 && wSC.phase !== 'take'; t++) wSC.tick(1 / 30);
          out.read = wSC.reads[1].corner; out.habit = wSC.habits[0].corner;
          const tall = L.pl.filter(p => p.side === 1 && !p.off && p.role !== 'keeper').sort((a, b) => b.r.head * b.siz - a.r.head * a.siz).slice(0, 3);
          out.markNear = tall.every(p => p.y > 0 && p.x > 92);
          let left = 0, n = 0; for (let i = 0; i < 60; i++) { const r = wSC.penKick(6, 11, { aim: 'left', pow: 'placed' }, null); if (i >= 3) { n++; if (r.dive === 'left') left++; } }
          out.penRead = wSC.reads[1].pen; out.diveLeft = left / n;
          // a 50/50 split is no habit: left, right, left, right
          wSC.start({ seed: 35, skill: [1, 2] }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          for (let i = 0; i < 4; i++) wSC.penKick(6, 11, { aim: i % 2 ? 'right' : 'left', pow: 'placed' }, null);
          let l2 = 0; for (let i = 0; i < 40; i++) { const r = wSC.penKick(6, 11, { aim: i % 2 ? 'right' : 'left', pow: 'placed' }, null); if (r.dive === 'left') l2++; }
          out.split = { read: wSC.reads[1].pen || null, diveLeft: l2 / 40 };
          return out; })()""")
        check(ar['landed'] == ['press', 'press'] and ar['later'] == 'counter' and 'reads' in ar['why'], 'an Archmage answers your tactic only after it has seen it played: not at the whistle your change lands on, but after a stretch under it (the counter against your press)', ar)
        check(ar['habit']['near'] >= 3 and ar['read'] == 'near' and ar['markNear'], 'an Archmage reads your corners going to the near post, and puts its three best in the air there', ar)
        check(ar['penRead'] == 'left' and ar['diveLeft'] > .6, 'an Archmage\'s keeper reads your penalties going left, and dives that way more often than not', ar)
        check(ar['split']['read'] is None and ar['split']['diveLeft'] < .6, 'a 50/50 split (left, right, left, right) is no habit: nothing is read', ar['split'])

        # ---------- throw-ins a few a match, and the calibration holds ----------
        th = await pg.evaluate("""(() => { let n = 0, goals = 0, shots = 0; for (let i = 0; i < 12; i++) { const s = wSC.simMatch({ seed: 4000 + i, skill: [1, 1] }); n += s.taken.throw; goals += s.score[0] + s.score[1]; shots += s.shots[0] + s.shots[1]; } return { throws: n / 12, goals: goals / 12, shots: shots / 24 }; })()""")
        check(th['throws'] >= 2 and 1.3 <= th['goals'] <= 3.6 and 8 <= th['shots'] <= 15, f"throw-ins come a few a match ({th['throws']:.1f}), and goals and shots stay in their bands", th)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
