# Realm pitch (issue #122, phase 0): the Hoarfrost Pitch, the soccer engine, builds in its own scope (wSC) behind
# W_ENGINES (pitch, with an empty #v-pitch view the Realm's view switching shows and hides), and its rules are pure
# functions on a plain-JSON match.
# The clock: two halves (4 minutes on Play; 3, 4 or 6 by option) shown 0' to 90', the sides swapping ends at half time;
# level at full time, one golden-goal period of extra time (two-thirds of a half: 2:40 at 4-minute halves), shown 90' to 120'; still level, the shoot-out:
# five kicks each in turn, ended as soon as one side can't catch up, then sudden death in pairs, its goals kept apart
# from the score. A foul is a free kick, or a penalty in the fouling side's own box. Two yellows are a red, a red is
# off for good and the side plays one short. Offside at the pass: in the opponents' half, beyond the ball and beyond the
# second-last defender; never from a throw-in, goal kick or corner; switched off by an option. Restarts say who takes
# them and from where: kick-offs, throw-ins, goal kicks, corners (by who touched it last), free kicks and penalties.
# A match can't end level. A refused call says why and changes nothing. Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:800]))
    if not ok: FAILS.append(what)
    return ok

HELP = r"""
// the period's time runs out, and it ends
window.__end = () => { wSC.run(1e6); return wSC.periodEnd(); };
// the restart waiting is taken (any kind) by a short pass back, never offside
window.__go = () => { const r = wSC.restart; if (!r) return null; if (r.k === 'penalty') return wSC.take().took.k; const d = wSC.dir(r.side);
  return wSC.pass({ side: r.side, ball: r.at, to: { x: r.at.x - d * 3, y: r.at.y * .9 }, opp: [] }).took; };
// a restart, short: [k, side, x, y]
window.__r = r => r ? [r.k, r.side, r.at.x, r.at.y] : null;
// shoot-out kicks in turn: 'Y' scored, 'N' missed; returns each kick's win
window.__kicks = s => s.split('').map(c => wSC.soKick(c === 'Y').win);
window.__json = () => JSON.stringify(wSC.G) === JSON.stringify(JSON.parse(JSON.stringify(wSC.G)));
0"""

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1200, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        await pg.evaluate(HELP)

        # ---------- the seam ----------
        sc = await pg.evaluate("""(() => ({ engine: !!W_ENGINES.pitch && W_ENGINES.pitch.api === wSC && W_ENGINES.pitch.sport === 'soccer' && W_ENGINES.pitch.view === 'pitch',
          leak: Object.getOwnPropertyNames(window).filter(n => /^(sc[A-Z]|SC_|SCP$)/.test(n)), on: wSC.on, view: !!document.getElementById('v-pitch') && document.getElementById('v-pitch').hidden,
          before: [wSC.goal(0).why, wSC.out({ x: 0, y: 0, last: 0 }).why, wSC.pass({ side: 0, ball: { x: 1, y: 1 }, to: { x: 2, y: 2 } }).why, wSC.soKick(true).why, wSC.card(0, 1, 'y').why,
            wSC.minute(), wSC.clockText(), wSC.matchText(0), wSC.soTurn(), wSC.restart, wSC.over, wSC.periodEnd(), wSC.live(), wSC.dir(0)] }))()""")
        check(sc['engine'] and sc['leak'] == [] and sc['on'] is False and sc['view'] is True,
              'the Hoarfrost Pitch is W_ENGINES.pitch (soccer, view pitch), in its own scope: none of its names on the page, its view there and hidden', sc)
        check(sc['before'] == ['No match.'] * 5 + [0, '', '', None, None, None, None, False, None], 'before any match, its calls answer without an error, and every change is refused', sc['before'])

        # ---------- a new match and its options ----------
        nm = await pg.evaluate("""(() => { const G = wSC.newMatch({}), d = [G.mins, G.plen, G.etLen, G.offside, G.half, G.clock, G.score, G.on, __r(G.restart), wSC.live(), wSC.minute(), wSC.periodName()];
          const opts = [3, 6, 5, 'x'].map(m => wSC.newMatch({ mins: m }).plen), off = wSC.newMatch({ offside: false }).offside, f1 = __r(wSC.newMatch({ first: 1 }).restart);
          return { d, opts, off, f1, rules: [wSC.rules.mins, wSC.rules.minsAt, wSC.rules.etShare, wSC.rules.side, wSC.rules.so] }; })()""")
        check(nm['d'] == [4, 240, 160, True, 1, 0, [0, 0], [11, 11], ['kickoff', 0, 50, 0], False, 0, '1st half'],
              'a new match: 4-minute halves, 2:40 of extra time (two-thirds of a half), offside on, eleven a side, 0\' in the 1st half, side 0 to kick off from the centre spot', nm['d'])
        check(nm['opts'] == [180, 360, 240, 240] and nm['off'] is False and nm['f1'] == ['kickoff', 1, 50, 0] and abs(nm['rules'][2] - 2 / 3) < 1e-9 and nm['rules'][:2] + nm['rules'][3:] == [4, [3, 4, 6], 11, 5],
              'a half is 3, 4 or 6 minutes by option (anything else is 4); offside switches off; the other side can kick off', nm)

        # ---------- a goal in each half ----------
        h = await pg.evaluate("""(() => { wSC.newMatch({}); const out = {};
          out.dead = wSC.goal(0).why; out.ko = __go(); out.live = wSC.live();
          wSC.run(160); out.m30 = wSC.clockText();
          const g1 = wSC.goal(0, { ri: 9, assist: 7 }); out.g1 = [g1.ok, g1.score, g1.golden, g1.over, __r(g1.restart)];
          out.early = wSC.periodEnd(); out.endRun = wSC.run(1e6).end; out.m45 = wSC.minute(); out.ht = wSC.periodEnd();
          out.h2 = [wSC.G.half, wSC.minute(), wSC.periodName(), __r(wSC.restart), wSC.dir(0), wSC.dir(1), wSC.goalX(0)];
          __go(); wSC.run(60); out.m56 = wSC.minute();
          const g2 = wSC.goal(1, { ri: 3 }); out.g2 = [g2.score, __r(g2.restart)]; __go(); wSC.goal(0); __go();
          out.ft = __end(); out.m90 = wSC.minute(); out.over = wSC.over; out.text = [wSC.matchText(0), wSC.matchText(1)];
          out.after = [wSC.goal(0).why, wSC.periodEnd(), wSC.pass({ side: 0, ball: { x: 1, y: 1 }, to: { x: 2, y: 2 } }).why, wSC.run(10).end];
          out.goals = wSC.G.log.filter(e => e.k === 'goal').map(e => [e.side, e.min, e.ri == null ? null : e.ri, e.assist == null ? null : e.assist]);
          out.json = __json(); return out; })()""")
        check(h['dead'].startswith("The ball isn't in play") and h['ko'] == 'kickoff' and h['live'], 'no goal while the kick-off waits; a pass takes it and the ball is in play', h)
        check(h['m30'] == "30'" and h['g1'] == [True, [1, 0], False, False, ['kickoff', 1, 50, 0]], 'a goal at 30\': 1-0, and the side that conceded kicks off', h['g1'])
        check(h['early'] is None and h['endRun'] and h['m45'] == 45 and h['ht'] == 'half', 'the half can\'t end before its time is up; at 45\' it is half time', h)
        check(h['h2'] == [2, 45, '2nd half', ['kickoff', 1, 50, 0], -1, 1, 0], 'the 2nd half starts at 45\', the sides swapped ends, the other side kicking off', h['h2'])
        check(h['m56'] == 56 and h['g2'] == [[1, 1], ['kickoff', 0, 50, 0]], 'a minute of play in the 2nd half is 11\' on the clock; a goal there levels it', h)
        check(h['ft'] == 'over' and h['m90'] == 90 and h['over'] == {'win': 0, 'score': [2, 1], 'by': 'full'} and h['text'] == ['Won 2-1', 'Lost 1-2'],
              'a goal in each half: won 2-1 at full time (90\')', h)
        check(h['after'] == ['The match is over.', 'over', 'The match is over.', False], 'a match over takes nothing more', h['after'])
        check(h['goals'] == [[0, 30, 9, 7], [1, 56, 3, None], [0, 56, None, None]] and h['json'], 'the log keeps each goal, its minute, scorer and assist; the match is plain JSON', h)

        # ---------- a level match decided by a golden goal ----------
        gg = await pg.evaluate("""(() => { wSC.newMatch({ first: 1 }); const out = { ko1: __r(wSC.restart) }; __go(); wSC.goal(0); __go();
          out.ht = __end(); out.ko2 = __r(wSC.restart); __go(); wSC.goal(1); __go();
          out.ft = __end(); out.et = [wSC.G.half, wSC.minute(), wSC.periodName(), wSC.inEt(), __r(wSC.restart), wSC.dir(1), wSC.over, wSC.matchText(0)];
          __go(); wSC.run(wSC.G.etLen / 2); out.m105 = wSC.clockText();
          const g = wSC.goal(1, { ri: 10 }); out.g = [g.ok, g.golden, g.over, g.score, g.restart];
          out.over = wSC.over; out.text = [wSC.matchText(0), wSC.matchText(1)]; out.then = [wSC.periodEnd(), wSC.G.so];
          wSC.newMatch({}); __go(); wSC.run(30); out.notEt = wSC.goal(0).golden;
          wSC.newMatch({}); __end(); __end(); __go(); wSC.run(1e6); out.m120 = wSC.minute(); return out; })()""")
        check(gg['ko1'] == ['kickoff', 1, 50, 0] and gg['ko2'] == ['kickoff', 0, 50, 0], 'side 1 kicks off the 1st half, so side 0 kicks off the 2nd', gg)
        check(gg['ft'] == 'et' and gg['et'] == [3, 90, 'Extra time', True, ['kickoff', 1, 50, 0], -1, None, "Level, 1-1, 90'"],
              'level 1-1 at full time: extra time from 90\', played the 1st half\'s way, the 1st half\'s kicker kicking off; not over', gg['et'])
        check(gg['m105'] == "105'" and gg['g'] == [True, True, True, [1, 2], None], 'a goal in extra time (105\') is a golden goal: it wins at once, with no kick-off after', gg)
        check(gg['over'] == {'win': 1, 'score': [1, 2], 'by': 'golden'} and gg['text'] == ['Lost 1-2 with a golden goal', 'Won 2-1 with a golden goal'] and gg['then'] == ['over', None],
              'the match says it was won with a golden goal, and there is no shoot-out', gg)
        check(gg['notEt'] is False and gg['m120'] == 120, 'a goal in normal time isn\'t golden; extra time runs to 120\'', gg)

        # ---------- a penalty given as time runs out (phase 0's review) ----------
        # the period can't end while a penalty waits: it is taken, a goal counts (a golden goal in extra time), and
        # anything else ends the period; a free kick given at the whistle is dropped
        lp = await pg.evaluate("""(() => { const out = {}, toEnd2 = () => { wSC.newMatch({}); __end(); __go(); wSC.goal(1); __go(); wSC.run(1e6); };
          toEnd2(); const f = wSC.foul({ side: 1, ri: 4, at: { x: 5, y: 0 } }); out.f = [f.ok, f.pen, __r(f.restart)];
          out.wait = [wSC.periodEnd(), wSC.over, wSC.G.half]; out.take = (wSC.take().took || {}).k; const g = wSC.goal(0, { ri: 9 }); out.goal = [g.ok, g.score];
          out.end = [wSC.periodEnd(), wSC.G.half, wSC.over];
          toEnd2(); wSC.foul({ side: 1, ri: 4, at: { x: 5, y: 0 } }); wSC.take(); out.miss = [wSC.periodEnd(), wSC.over];
          toEnd2(); wSC.foul({ side: 1, ri: 4, at: { x: 50, y: 0 } }); out.free = [wSC.periodEnd(), wSC.over];
          wSC.newMatch({}); __end(); __end(); __go(); wSC.run(1e6); wSC.foul({ side: 1, ri: 2, at: { x: 95, y: 3 } });
          out.etWait = [wSC.periodEnd(), wSC.G.so]; wSC.take(); const gg = wSC.goal(0); out.golden = [gg.golden, wSC.over];
          wSC.newMatch({}); __end(); __end(); __go(); wSC.run(1e6); wSC.foul({ side: 1, ri: 2, at: { x: 95, y: 3 } }); wSC.take(); out.etMiss = [wSC.periodEnd(), !!wSC.G.so];
          return out; })()""")
        check(lp['f'] == [True, True, ['penalty', 0, 12, 0]] and lp['wait'] == [None, None, 2],
              'a penalty given on the last tick: the period doesn\'t end while it waits', lp)
        check(lp['take'] == 'penalty' and lp['goal'] == [True, [1, 1]] and lp['end'] == ['et', 3, None], 'the penalty is taken and scored: it counts, 1-1, and it goes to extra time', lp)
        check(lp['miss'] == ['over', {'win': 1, 'score': [0, 1], 'by': 'full'}] and lp['free'] == ['over', {'win': 1, 'score': [0, 1], 'by': 'full'}],
              'a penalty taken and missed ends the period; a free kick given at the whistle is dropped', lp)
        check(lp['etWait'] == [None, None] and lp['golden'] == [True, {'win': 0, 'score': [1, 0], 'by': 'golden'}] and lp['etMiss'] == ['shootout', True],
              'at the end of extra time a penalty waits too: scored, it is a golden goal; missed, the shoot-out', lp)

        # ---------- the shoot-out ----------
        so = await pg.evaluate("""(() => { const toSo = (o) => { wSC.newMatch(o || {}); __end(); __end(); return __end(); }; const out = {};
          out.start = toSo(); out.s = [wSC.minute(), wSC.periodName(), __r(wSC.restart), wSC.soTurn(), wSC.G.score.slice(), wSC.live(), wSC.goal(0).why, wSC.run(5).end, wSC.matchText(0)];
          out.wrong = wSC.soKick(true, 1).why; out.k = __kicks('YYYYYYYYY'); out.nine = [wSC.soGoals(), wSC.over, __r(wSC.restart)];
          out.k.push(...__kicks('N')); out.w54 = [wSC.over, wSC.G.score.slice(), wSC.matchText(0), wSC.matchText(1), wSC.soKick(true).why, wSC.restart];
          toSo(); out.sd = __kicks('YYYYYYYYYY'); out.sd5 = wSC.soGoals(); out.sd.push(...__kicks('YYN')); out.sdMiss = wSC.over; out.sd.push(...__kicks('Y'));
          out.sdOver = [wSC.over, wSC.G.so.kicks.map(k => k.length)];
          toSo(); __kicks('YYYYYYYYYY'); const a = wSC.soKick(true), b = wSC.soKick(false); out.sd2 = [a.sudden, a.win, b.win, wSC.over];
          toSo({ soFirst: 1 }); out.first = [wSC.soTurn(), __r(wSC.restart)];
          toSo(); out.e1 = __kicks('YNYNYN'); out.e1o = [wSC.over, wSC.G.so.kicks.map(k => k.length)];
          toSo(); out.e2 = __kicks('YYNYYYNY'); out.e2o = [wSC.over, wSC.G.so.kicks.map(k => k.length)];
          out.json = __json(); return out; })()""")
        check(so['start'] == 'shootout' and so['s'] == [120, 'Penalties', ['penalty', 0, 88, 0], 0, [0, 0], False, "It's the shoot-out.", False, 'Penalties, 0-0 (0-0 after extra time)'],
              'level after extra time: the shoot-out, at 120\', from the penalty spot, side 0 first; the clock stopped, no goals in play', so['s'])
        check(so['wrong'] == "It's side 0's kick." and so['k'][:9] == [None] * 9 and so['nine'][0] == [5, 4] and so['nine'][1] is None and so['nine'][2] == ['penalty', 1, 88, 0],
              'the kicks alternate (a kick out of turn is refused); 5-4 with side 1\'s last kick to come isn\'t settled', so)
        check(so['k'][9] == 0 and so['w54'][0] == {'win': 0, 'score': [0, 0], 'by': 'so', 'so': [5, 4]} and so['w54'][1] == [0, 0],
              'a shoot-out won 5-4: its goals are kept apart, and the match score stays 0-0', so['w54'])
        check(so['w54'][2:] == ['Won on penalties, 5-4 (0-0 after extra time)', 'Lost on penalties, 4-5 (0-0 after extra time)', 'The match is over.', None],
              'the match says it was won on penalties, and takes no more kicks', so['w54'][2:])
        check(so['sd'][:10] == [None] * 10 and so['sd5'] == [5, 5] and so['sd'][10:12] == [None, None] and so['sdMiss'] is None and so['sd'][13] == 1 and so['sdOver'] == [{'win': 1, 'score': [0, 0], 'by': 'so', 'so': [6, 7]}, [7, 7]],
              'level 5-5: sudden death in pairs; a miss doesn\'t end it until the other side\'s kick, which wins it 7-6', so)
        check(so['sd2'] == [True, None, 0, {'win': 0, 'score': [0, 0], 'by': 'so', 'so': [6, 5]}], 'in sudden death, a score then a miss ends the pair: won 6-5', so['sd2'])
        check(so['first'] == [1, ['penalty', 1, 88, 0]], 'the other side can kick first', so['first'])
        check(so['e1'] == [None] * 5 + [0] and so['e1o'] == [{'win': 0, 'score': [0, 0], 'by': 'so', 'so': [3, 0]}, [3, 3]],
              'ended early: 3-0 after three each, side 1 can\'t catch up with two kicks left', so['e1o'])
        check(so['e2'] == [None] * 7 + [1] and so['e2o'] == [{'win': 1, 'score': [0, 0], 'by': 'so', 'so': [2, 4]}, [4, 4]] and so['json'],
              'ended early the other way: 4-2 to side 1 with a kick each left', so['e2o'])

        # ---------- cards ----------
        cd = await pg.evaluate("""(() => { wSC.newMatch({}); __go(); const out = {};
          const y1 = wSC.card(1, 4, 'y', 'a late slide'); out.y1 = [y1.card, y1.second, y1.off, y1.on, wSC.yellows(1, 4), wSC.canPlay(1, 4)];
          const y2 = wSC.card(1, 4, 'y'); out.y2 = [y2.card, y2.second, y2.off, y2.on, wSC.canPlay(1, 4), wSC.G.on.slice(), wSC.G.sent.map(a => a.slice())];
          out.again = [wSC.card(1, 4, 'y').why, wSC.foul({ side: 1, ri: 4, at: { x: 50, y: 0 } }).why];
          const r = wSC.card(1, 7, 'r'); out.r = [r.card, r.second, r.on, wSC.G.on.slice(), wSC.canPlay(1, 7), wSC.canPlay(1, 8), wSC.canPlay(0, 4)];
          wSC.card(0, 2, 'y'); __end(); const c = wSC.card(0, 2, 'y'); out.carry = [c.card, c.second, wSC.G.on.slice()];
          out.bad = [wSC.card(0, 1, 'g').why, wSC.card(0, 1, 'toString').why, wSC.card(2, 1, 'y').why, wSC.card(0, -1, 'y').why, wSC.G.on.slice()];
          out.log = wSC.G.log.filter(e => e.k === 'card').map(e => [e.side, e.ri, e.card, e.second]);
          wSC.newMatch({}); for (const ri of [0, 1, 2, 3]) wSC.card(1, ri, 'r'); out.six = [wSC.G.on, wSC.over];
          wSC.newMatch({}); for (const ri of [0, 1, 2]) wSC.card(0, ri, 'r'); out.eight = [wSC.G.on, wSC.over];
          out.json = __json(); return out; })()""")
        check(cd['y1'] == ['y', False, False, 11, 1, True], 'a yellow card: booked, still on', cd['y1'])
        check(cd['y2'] == ['r', True, True, 10, False, [11, 10], [[], [4]]], 'two yellows make a red: the player is off, and the side is down to ten', cd['y2'])
        check(cd['again'] == ['That player has been sent off.'] * 2, 'a player sent off takes no more cards and commits no fouls', cd['again'])
        check(cd['r'] == ['r', False, 9, [11, 9], False, True, True], 'a straight red: down to nine; nobody can come on for those sent off', cd['r'])
        check(cd['carry'] == ['r', True, [10, 9]], 'a yellow carries over half time: a second in the 2nd half is a red', cd['carry'])
        check(cd['bad'][:4] == ['A card is y (yellow) or r (red).'] * 2 + ['A card is for a player (ri) of side 0 or side 1.'] * 2 and cd['bad'][4] == [10, 9],
              'a card that isn\'t a yellow or a red (toString included), or for no player, is refused and changes nothing', cd['bad'])
        check(cd['log'] == [[1, 4, 'y', False], [1, 4, 'r', True], [1, 7, 'r', False], [0, 2, 'y', False], [0, 2, 'r', True]], 'the log keeps each card', cd['log'])
        check(cd['six'] == [[11, 7], None] and cd['eight'] == [[8, 11], None],
              'down to seven, a side plays on', cd)
        sh = await pg.evaluate("""(() => { wSC.newMatch({}); for (const ri of [0, 1, 2, 3, 4]) wSC.card(1, ri, 'r'); return [wSC.G.on, wSC.over, wSC.matchText(0), wSC.matchText(1), wSC.card(1, 9, 'y').why, wSC.goal(0).why]; })()""")
        check(sh == [[11, 6], {'win': 0, 'score': [3, 0], 'by': 'short', 'played': [0, 0]}, 'Won 3-0, awarded: the other side were down to 6', 'Lost 0-3, awarded: down to 6, too few to go on', 'The match is over.', 'The match is over.'],
              'down to six, a side can\'t go on: the match is the other side\'s, awarded 3-0', sh)
        # (phase 0's review: the side left short may have been ahead; the award is 3-0, or the score when the winner already leads by three)
        aw = await pg.evaluate("""(() => { const out = [];
          wSC.newMatch({}); __go(); wSC.goal(1); __go(); for (const ri of [0, 1, 2, 3, 4]) wSC.card(1, ri, 'r'); out.push([wSC.over, wSC.matchText(0), wSC.matchText(1)]);
          wSC.newMatch({}); __go(); for (let k = 0; k < 4; k++) { wSC.goal(0); __go(); } for (const ri of [0, 1, 2, 3, 4]) wSC.card(1, ri, 'r'); out.push([wSC.over, wSC.matchText(0)]);
          return out; })()""")
        check(aw[0] == [{'win': 0, 'score': [3, 0], 'by': 'short', 'played': [0, 1]}, 'Won 3-0, awarded: the other side were down to 6', 'Lost 0-3, awarded: down to 6, too few to go on'],
              'a side left short while ahead 1-0 still loses, and the score reads 3-0 to the winner, never "Won 0-1"', aw[0])
        check(aw[1] == [{'win': 0, 'score': [4, 0], 'by': 'short', 'played': [4, 0]}, 'Won 4-0, awarded: the other side were down to 6'], 'a winner already three or more ahead keeps the score', aw[1])
        # (phase 0's review: a red card in the shoot-out sends the player off, but falling below seven there doesn't end the match)
        sr = await pg.evaluate("""(() => { wSC.newMatch({}); __end(); __end(); __end(); for (const ri of [0, 1, 2, 3, 4]) wSC.card(1, ri, 'r');
          const mid = [wSC.G.on.slice(), wSC.over, wSC.soTurn()]; __kicks('YNYNYN'); return { mid, over: wSC.over }; })()""")
        check(sr['mid'] == [[11, 6], None, 0] and sr['over'] == {'win': 0, 'score': [0, 0], 'by': 'so', 'so': [3, 0]},
              'five reds in the shoot-out leave a side with six, and the kicks go on to the end', sr)
        check(cd['json'], 'the match stays plain JSON with cards in it')

        # ---------- offside ----------
        os_ = await pg.evaluate("""(() => { const D = [{ x: 99, y: 0 }, { x: 80, y: -10 }, { x: 75, y: 10 }, { x: 70, y: 0 }], out = {};
          const move = o => { wSC.newMatch(o); __go(); const p = wSC.pass({ side: 0, ball: { x: 60, y: 0 }, to: { x: 85, y: 5 }, opp: D }); const g = wSC.goal(0, { ri: 9 });
            return { p: [p.ok, p.offside, p.took, __r(p.restart)], g: [g.ok, g.why || null], score: wSC.G.score }; };
          out.on = move({}); out.off = move({ offside: false });
          wSC.newMatch({}); __go(); const t = (ball, to, opp) => wSC.offside(0, ball, to, opp || D);
          out.cases = [t({ x: 60, y: 0 }, { x: 80, y: 0 }), t({ x: 90, y: 0 }, { x: 85, y: 0 }), t({ x: 20, y: 0 }, { x: 45, y: 0 }, [{ x: 99, y: 0 }]),
            t({ x: 60, y: 0 }, { x: 75, y: 0 }, [{ x: 80, y: 0 }, { x: 70, y: 0 }, { x: 60, y: 0 }]), t({ x: 60, y: 0 }, { x: 85, y: 0 }, [{ x: 99, y: 0 }, { x: 82, y: 0 }]),
            t({ x: 60, y: 0 }, { x: 81, y: 0 }, [{ x: 99, y: 0 }, { x: 82, y: 0 }]), t({ x: 40, y: 0 }, { x: 60, y: 0 }, [{ x: 99, y: 0 }]), t({ x: 40, y: 0 }, { x: 60, y: 0 }, [])];
          __end(); out.h2 = [wSC.offside(0, { x: 40, y: 0 }, { x: 15, y: 0 }, [{ x: 1, y: 0 }, { x: 20, y: 0 }]), wSC.offside(0, { x: 40, y: 0 }, { x: 85, y: 0 }, D), wSC.offside(1, { x: 40, y: 0 }, { x: 85, y: 0 }, D)];
          wSC.newMatch({}); __go(); wSC.out({ x: 85, y: 32.5, last: 1 }); const th = wSC.pass({ side: 0, ball: { x: 85, y: 32.5 }, to: { x: 95, y: 25 }, opp: D }); out.throw = [th.took, th.offside];
          wSC.newMatch({}); __go(); wSC.out({ x: 100, y: 20, last: 1 }); const co = wSC.pass({ side: 0, ball: { x: 100, y: 32.5 }, to: { x: 95, y: 0 }, opp: [{ x: 99, y: 0 }] }); out.corner = [co.took, co.offside];
          wSC.newMatch({}); __go(); wSC.foul({ side: 1, ri: 2, at: { x: 60, y: 0 } }); const fk = wSC.pass({ side: 0, ball: { x: 60, y: 0 }, to: { x: 85, y: 5 }, opp: D }); out.fk = [fk.took, fk.offside];
          out.log = wSC.G.log.filter(e => e.k === 'offside').length; return out; })()""")
        check(os_['on']['p'] == [True, True, None, ['free', 1, 85, 5]] and os_['on']['g'][0] is False and "isn't in play" in os_['on']['g'][1] and os_['on']['score'] == [0, 0],
              'an offside goal ruled out: beyond the ball and the second-last defender in their half, the flag goes up at the pass, a free kick to the defenders where the receiver was, and the shot that follows doesn\'t count', os_['on'])
        check(os_['off']['p'] == [True, False, None, None] and os_['off']['g'] == [True, None] and os_['off']['score'] == [1, 0],
              'the same move with offside switched off: the goal stands', os_['off'])
        check(os_['cases'] == [False, False, False, True, True, False, True, True],
              'onside level with the second-last defender, behind the ball, in their own half; the keeper off his line leaves the next man the second-last; the keeper counts as one of the two; a side with fewer than two back counts the missing one at halfway', os_['cases'])
        check(os_['h2'] == [True, False, True], 'after half time the ends swap: offside is judged the other way', os_['h2'])
        check(os_['throw'] == ['throw', False] and os_['corner'] == ['corner', False] and os_['fk'] == ['free', True] and os_['log'] == 1,
              'no offside from a throw-in or a corner; from a free kick there is', os_)

        # ---------- fouls ----------
        fl = await pg.evaluate("""(() => { wSC.newMatch({}); __go(); const out = {}, f = (side, x, y, more) => { const r = wSC.foul(Object.assign({ side, ri: 5, at: { x, y } }, more || {})); const o = [r.ok, r.pen, __r(r.restart)]; if (r.ok) __go(); return o; };
          out.inBox = f(1, 90, 10); out.outBox = f(1, 80, 10); out.line = f(1, 82, 22); out.wide = f(1, 90, 23); out.ownEnd = f(0, 5, 0); out.mine = f(0, 90, 0);
          const c = wSC.foul({ side: 1, ri: 6, at: { x: 70, y: -20 }, k: 'behind', card: 'y' }); out.card = [c.foul, c.pen, c.card && c.card.card, wSC.yellows(1, 6), __r(c.restart)];
          out.pending = wSC.foul({ side: 1, ri: 6, at: { x: 70, y: 0 } }).why; __go();
          out.bad = [wSC.foul({ side: 1, ri: 6, at: { x: 70, y: 0 }, k: '__proto__' }).why, wSC.foul({ side: 1, ri: 6, at: { x: 70, y: 0 }, k: 'bite' }).why, wSC.foul({ side: 1, ri: 6, at: { x: 170, y: 0 } }).why, wSC.foul({ side: 1, ri: 6, at: { x: 70, y: 0 }, card: 'blue' }).why, wSC.live()];
          wSC.foul({ side: 1, ri: 3, at: { x: 95, y: 0 }, k: 'shove' }); out.penTake = [wSC.take().took.k, wSC.live()]; const g = wSC.goal(0, { ri: 9 }); out.pen = [g.ok, g.score];
          __go(); __end(); __go(); out.h2 = [f(1, 10, 0), f(1, 90, 0)];
          out.log = wSC.G.log.filter(e => e.k === 'foul').map(e => [e.side, e.foul, e.pen]); out.json = __json(); return out; })()""")
        check(fl['inBox'] == [True, True, ['penalty', 0, 88, 0]], 'a foul in the box: a penalty to the other side, from the penalty spot', fl['inBox'])
        check(fl['outBox'] == [True, False, ['free', 0, 80, 10]] and fl['line'] == [True, True, ['penalty', 0, 88, 0]] and fl['wide'] == [True, False, ['free', 0, 90, 23]],
              'outside the box a free kick where it happened; on the box\'s line it\'s a penalty, just wide of it a free kick', fl)
        check(fl['ownEnd'] == [True, True, ['penalty', 1, 12, 0]] and fl['mine'] == [True, False, ['free', 1, 90, 0]],
              'it\'s the fouling side\'s own box that counts: side 0 fouling in its own box gives side 1 a penalty, and in the other box a free kick', fl)
        check(fl['card'] == ['behind', False, 'y', 1, ['free', 0, 70, -20]], 'a foul can bring a card', fl['card'])
        check(fl['pending'].startswith("The ball isn't in play") and fl['bad'][0] == fl['bad'][1] and fl['bad'][0].startswith('A foul is one of') and fl['bad'][2] == 'A foul happens on the pitch, at { x, y }.' and fl['bad'][3] == 'A card is y (yellow) or r (red).' and fl['bad'][4],
              'no foul while the ball is dead; an unknown foul (__proto__ included), one off the pitch or an unknown card is refused and changes nothing', fl)
        check(fl['penTake'] == ['penalty', True] and fl['pen'] == [True, [1, 0]], 'a penalty taken and scored counts', fl)
        check(fl['h2'] == [[True, True, ['penalty', 0, 12, 0]], [True, False, ['free', 0, 90, 0]]], 'after half time the boxes swap with the ends', fl['h2'])
        check(fl['log'][0] == [1, 'slide', True] and fl['json'], 'the log keeps each foul (a late slide when no kind is named)', fl['log'][:2])

        # ---------- restarts after the ball goes out ----------
        rs = await pg.evaluate("""(() => { wSC.newMatch({}); __go(); const out = {}, o = (x, y, last, high) => { const r = wSC.out({ x, y, last, high }); const a = r.ok ? (r.goal ? ['goal', r.score] : __r(r.restart)) : r.why; if (r.ok) __go(); return a; };
          out.touch = [o(30, 32.5, 0), o(60, -40, 1), o(-3, 40, 1)];
          out.right = [o(100, 20, 0), o(100, 20, 1), o(101, -15, 1), o(100, -6, 0)];
          out.left = [o(0, -20, 1), o(0, -20, 0), o(-1, 12, 0)];
          out.inPlay = o(50, 10, 0); out.pending = (wSC.out({ x: 30, y: 32.5, last: 0 }), wSC.out({ x: 30, y: 32.5, last: 0 }).why); __go();
          out.goal = o(100, 2, 1); out.own = wSC.G.log.filter(e => e.k === 'goal').map(e => [e.side, !!e.own]); out.high = o(100, 2, 0, true);
          out.ownEnd = o(0, 3, 0); out.wrong = (wSC.out({ x: 40, y: 32.5, last: 0 }), wSC.pass({ side: 0, ball: { x: 40, y: 32.5 }, to: { x: 35, y: 30 } }).why);
          out.text = wSC.restartText(wSC.restart); __go(); __end(); __go(); out.h2 = [o(100, 20, 1), o(100, 20, 0), o(0, 20, 0)];
          out.badText = wSC.restartText({ k: 'constructor', side: 0 }); out.bad = wSC.out({ x: 'a', y: 0, last: 0 }).why; out.json = __json(); return out; })()""")
        check(rs['touch'] == [['throw', 1, 30, 32.5], ['throw', 0, 60, -32.5], ['goalkick', 0, 6, 10]],
              'over a touchline: a throw-in to the side that didn\'t touch it last, where it crossed, on that line (and past the corner flag over the goal line, a goal kick)', rs['touch'])
        check(rs['right'] == [['goalkick', 1, 94, 10], ['corner', 0, 100, 32.5], ['corner', 0, 100, -32.5], ['goalkick', 1, 94, -10]],
              'over side 1\'s goal line: the attackers touched it last, a goal kick from the goal area; the defenders did, a corner from that side\'s corner', rs['right'])
        check(rs['left'] == [['goalkick', 0, 6, -10], ['corner', 1, 0, -32.5], ['corner', 1, 0, 32.5]], 'and the same at side 0\'s end', rs['left'])
        check(rs['inPlay'] == 'The ball is still in play.' and rs['pending'].startswith("The ball isn't in play"), 'a ball on the pitch isn\'t out, and nothing goes out while a restart waits', rs)
        check(rs['goal'] == ['goal', [1, 0]] and rs['own'] == [[0, True]] and rs['high'] == ['goalkick', 1, 94, 10] and rs['ownEnd'] == ['goal', [1, 1]],
              'between the posts it\'s a goal for the side attacking that end, an own goal when the defenders touched it last; over the bar, a goal kick', rs)
        check(rs['wrong'] == "It's the other side's restart: a throw-in." and rs['text'] == 'A throw-in to side 1 (over the touchline)', 'only the side whose restart it is takes it; a restart in words', rs)
        check(rs['h2'] == [['goalkick', 0, 94, 10], ['corner', 1, 100, 32.5], ['goalkick', 1, 6, 10]], 'after half time each end belongs to the other side', rs['h2'])
        check(rs['badText'] == '' and rs['bad'].startswith('The ball goes out at') and rs['json'], 'an unknown restart has no words; a bad call is refused; the match is plain JSON', rs)

        # ---------- the view: the Realm's view switching shows and hides it ----------
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"):
            await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        v = await pg.evaluate("""(() => { const P = document.getElementById('v-pitch'), seen = () => [wSC.on, !P.hidden, P.offsetParent !== null];
          showView('pitch'); const shown = seen().concat([UI.view, Object.values(W_ENGINES).filter(E => E.api.on).length]);
          showView('world'); const back = seen(); showView('pitch'); showView('lists'); const other = seen().concat([wJT.on]); showView('world');
          return { shown, back, other, after: seen().concat([wJT.on]) }; })()""")
        check(v['shown'] == [True, True, True, 'pitch', 1], 'showView(\'pitch\') shows #v-pitch and the Pitch is the one engine on', v['shown'])
        check(v['back'] == [False, False, False] and v['other'] == [False, False, False, True] and v['after'] == [False, False, False, False],
              'another view hides it: the world, or another engine\'s', v)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
