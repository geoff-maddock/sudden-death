"""Realm superstar balance (issue #24, phase 4; basketball from issue #77, phase 8): what a superstar adds to a team, in
the card game, football, baseball, basketball, hockey (issue #83, phase 11), bowling (issue #100, phase 11), curling (issue #102, phase 10), jousting (issue #117, phase 9) and soccer (issue #122, phase 9), against an ordinary player of the same level in the same place. (Boxing has its own round robin in
docs/realm/BALANCE.md.)

  python3 test/realm_stars_lab.py 200                    200 of each test for each superstar and the control
  python3 test/realm_stars_lab.py 200 'W_KRK.lash = 2'   a tuning override, run in the page first
  python3 test/realm_stars_lab.py 1000 '' gf,bd          only some tests (normal, elite, gf, bd, bk, hk, bl, cr, bx, gl, jt)
  python3 test/realm_stars_lab.py 200 '' bx k:minotaur,nadir_ring,phoenix   a redeemed Umbral champion (#111, I1), by their star id
  python3 test/realm_stars_lab.py 300 '' elite ctl,kraken only some superstars (ctl: the control; k:zombie: one league kind)

Every test starts a fresh journey with its players at one level and adds one more player at that level: a superstar,
or (the control) a league kind the team does not have yet, picked at random each time. That player starts; somebody
else is captain, so this measures the power and the cards, not the captain's bonus.
  Card game: the realm's card-game bot (test/realm_lab.js) plays a match at full HP: a pickup game (normal) and an
    elite, at level 4 and tier 2. Win rate, and HP lost in a won match (the real cost of a pickup game).
  Football: a whole game, Simulate (wGF.simGame), at an even level, the other side a Knight (tier 2). Win rate.
  Baseball: a whole game, Simulate (wBD.sim), at an even level, tier 2. Win rate.
  Basketball: a whole game, Simulate (wBK.simGame), four of your own and the extra player as your five, the coach
    picking the spots, at an even level, the other side a Knight (tier 2). Win rate and the margin.
  Hockey: a whole game, Simulate (wHK.simGame), five of your own and the extra player as your six, the coach picking
    the spots, at an even level, the other side a Knight (tier 2). Win rate, the margin, and how often they are in goal.
  Bowling: a whole game, Simulate (wBL.simGame), four of your own and the extra player as your five, the order set by
    the ratings, at an even level, the other side a Knight (tier 2), the hall and powers on. Win rate and the margin.
  Curling: a whole game, Simulate (wCR.simGame), three of your own and the extra player as your four, the positions set
    by the ratings, at an even level, the other side a Knight (tier 2), 6 ends, the Shed's ways and powers on. Win rate
    and the margin.
  Boxing (issue #111, I1): a card of three bouts, Simulate, two of your own and the extra player, the other corner tier
    2. The extra player's own bout, and the card.
  Golf (issue #111, I1): a whole match, Simulate, three of your own and the extra player as your four, tier 2, powers on.
  Jousting (issue #117, phase 9): a whole match, Simulate (wJT.simMatch), three of your own and the extra player as
    your four (two riders, two squires, the captain's pick), at an even level, the other side a Knight (tier 2), the
    Lists' ways and powers on. Win rate, the margin, and how often the extra player rides.
  Soccer (issue #122, phase 9): a whole match, Simulate (wSC.simMatch), your own players (W_PCU.minOwn, the extra
    player among them) and call-ups as your eleven and bench, the coach's pick, at an even level, the other side tier 2,
    the Pitch's ways and powers on. Win rate, the margin, and how often the extra player starts.
Writes /tmp/realm_stars_lab.json."""
import asyncio, json, sys, os, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL
from playwright.async_api import async_playwright

N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
PRE = sys.argv[2] if len(sys.argv) > 2 else ''
PARTS = (sys.argv[3] if len(sys.argv) > 3 else 'normal,elite,gf,bd,bk,hk,bl,cr,bx,gl,jt,sc').split(',')

LAB_JS = r"""
window.SLAB = {
  // a fresh journey: n players at lvl, then one more (a superstar's id, or 'ctl' for a league kind the team lacks) who starts
  team(lvl, who, n) {
    LAB = true; wStart(null, { club: pick(CLUB_IDS) });
    const s = who === 'ctl' || who.startsWith('k:') ? null : wStar(who), kind = who.startsWith('k:') ? who.slice(2) : null;
    // (the team's own players: no superstar's kind, and not the extra player's (a redeemed Umbral champion is a league kind))
    const league = () => shuffle(Object.keys(SIG).filter(k => FA_NAMES[k] && !W_STARS.some(s => s.kind === k) && wGF.kinds.includes(k) && k !== (s && s.kind) && !wRoster().some(p => p.kind === k)));
    while (wRoster().length > n) WG.roster.pop();
    wNormalizeLineup(); wSyncParty();
    while (wRoster().length < n) wRecruit({ kind: league()[0], lvl }, 'tavern');
    if (kind) for (const q of wRoster().filter(q => q.kind === kind)) wRelease(q.id);
    const p = s ? wRecruit({ kind: s.kind, n: s.name, lvl, num: s.num, star: s.id }, 'star') : wRecruit({ kind: kind || league()[0], lvl }, 'tavern');
    for (const q of wRoster()) { q.lvl = lvl; q.xp = 0; delete q.gf; delete q.bx; delete q.gl; }
    wMovePlayer(p.id, 0);
    WG.captain = wStarters().find(q => q.id !== p.id).id;
    WG.seven = null; WG.nine = null;
    RUN.gold = 1000; RUN.hp = RUN.maxhp;
    return p;
  },
  card(who, type) {
    SLAB.team(4, who, 3); wSyncParty(); RUN.hp = RUN.maxhp;
    beginFight = enc => { UI.busy = false; startCombat(enc.ids, enc.type, enc.sport, enc.trait); };
    renderPanel = () => { };
    RUN.pending = null; B = null;
    startMatch({ type, tier: 2, world: { kind: 'wild', ref: null, region: 'tide' } });
    const hp0 = RUN.hp; let g = 0;
    while (!B.over && g++ < 80) { REALMBOT({}); if (B.over) break; runSteps(endTurn()); }
    const res = B.over || 'lose', out = { win: res === 'win', lost: hp0 - Math.max(0, RUN.hp), turns: B.turn };
    B.over = res; B.phase = 'done'; finishFight();
    return out;
  },
  gf(who) {
    const p = SLAB.team(3, who, W_GFG.minOwn - 1); for (const q of wRoster()) wGfOf(q); wSevenSync();
    const club = Object.values(WG.rivals)[0]; wGfg().opp = {};
    const opp = wGridOpp(club, 2), sq = wGridSquad(opp);
    const g = wGF.simGame({ teams: [sq.team, opp], skill: wGridSkill(2), powers: true });
    return { win: g.score[0] > g.score[1], tie: g.score[0] === g.score[1], on: sq.team.roster.some(r => r.kind === p.kind), d: g.score[0] - g.score[1] };
  },
  bd(who) {
    const p = SLAB.team(3, who, W_BALL.minOwn - 1); for (const q of wRoster()) wBdOf(q); wNineSync();
    const club = Object.values(WG.rivals)[0], def = wNineDef();
    const opp = wBallOpp(club, 2);
    wBD.sim({ defs: [def, opp], innings: W_BALL.innings, diff: W_BALL.diff[2], rules: W_BALL.rules });
    const [a, h] = wBD.G.teams;
    return { win: a.R > h.R, on: def.roster.some(r => r.kind === p.kind), d: a.R - h.R };
  },
  bk(who) {
    const p = SLAB.team(3, who, 4); for (const q of wRoster()) { delete q.bk; wBkOf(q); } WG.court = null; wCourtSync();
    const club = Object.values(WG.rivals)[0]; wBkg().opp = {};
    const opp = wCourtOpp(club, 2), sq = wCourtSquad(opp);
    const g = wBK.simGame({ teams: [sq.team, opp], skill: wCourtSkill(2), mins: 5, court: true, ordered: [true, false] });
    return { win: g.score[0] > g.score[1], on: sq.team.roster.slice(0, 5).some(r => r.kind === p.kind), d: g.score[0] - g.score[1] };
  },
  // hockey (issue #83, phase 11): a whole game, Simulate, five of your own and the extra player as your six
  hk(who) {
    const p = SLAB.team(3, who, 5); for (const q of wRoster()) { delete q.hk; wHkOf(q); } WG.rink = null; wSixSync();
    const club = Object.values(WG.rivals)[0]; wHkg().opp = {};
    const opp = wRinkOpp(club, 2), sq = wRinkSquad(opp), C = WG.rink, at = wHK.pos.find(k => { const w = wSixWho(C.six[k]); return w && w.kind === p.kind; }) || '';
    const g = wHK.simGame({ teams: [sq.team, opp], skill: wRinkSkill(2), mins: 6, pond: true, ordered: [true, false] });
    return { win: g.win === 0, on: sq.team.roster.slice(0, 6).some(r => r.kind === p.kind), d: g.score[0] - g.score[1], at };
  },
  // bowling (issue #100, phase 11): a whole game, Simulate, four of your own and the extra player as your five
  bl(who) {
    const p = SLAB.team(3, who, 4); for (const q of wRoster()) { delete q.bl; wBlOf(q); } WG.lanes = null; wFiveSync();
    const club = Object.values(WG.rivals)[0]; wLng().opp = {};
    const opp = wLanesOpp(club, 2), sq = wLanesSquad(opp);
    const g = wBL.simGame({ teams: [sq.team, opp], skill: wLanesSkillOf(2), frames: 10, hall: true, powers: true });
    return { win: g.win === 0, on: sq.team.roster.some(r => r.kind === p.kind), d: g.game[0] - g.game[1] };
  },
  // boxing (issue #111, I1): a card of three bouts, Simulate, two of your own and the extra player, the other corner
  // tier 2; the extra player's own bout (win) and the card
  bx(who) {
    const p = SLAB.team(3, who, 2), side = wRingSide(new Set()), i = side.fighters.findIndex(f => f.n === p.n);
    const r = wBX.simCard({ sides: [side, wRingOpp(Object.values(WG.rivals)[0], 2, new Set())], skill: [1, 1], powers: true });
    const b = r.bouts[r.pairs.findIndex(q => q[0] === i)];
    return { win: !!(b && b.over && b.over.win === 0), card: r.result.win === 0 };
  },
  // golf (issue #111, I1): a whole match, Simulate, three of your own and the extra player as your four, the other side
  // tier 2, powers on
  gl(who) {
    SLAB.team(3, who, 3); WG.links = null; wFourSync();
    const opp = wLinksOpp(Object.values(WG.rivals)[0], 2), sq = wLinksSquad(opp);
    const g = wGL.simGame({ teams: [sq.team, opp], skill: wLinksSkill(2), holes: wLinksHoles(), powers: true });
    return { win: g.win === 0 };
  },
  // curling (issue #102, phase 10): a whole game, Simulate, three of your own and the extra player as your four
  cr(who) {
    const p = SLAB.team(3, who, 3); for (const q of wRoster()) { delete q.cr; wCrOf(q); } WG.shed = null; wFourSyncCr();
    const club = Object.values(WG.rivals)[0]; wShg().opp = {};
    const opp = wShedOpp(club, 2), sq = wShedSquad(opp);
    const g = wCR.simGame({ teams: [sq.team, opp], skill: wShedSkillOf(2), ends: 6, hall: true, powers: true, hammer: Math.random() < .5 ? 0 : 1 });
    // (no 'on': a four of four always puts the extra player on the ice)
    return { win: g.win === 0, d: g.tot[0] - g.tot[1] };
  },
  // jousting (issue #117, phase 9): a whole match, Simulate, three of your own and the extra player as your four; on:
  // the extra player rides a heat (else they squire)
  jt(who) {
    const p = SLAB.team(3, who, 3); for (const q of wRoster()) { delete q.jt; wJtOf(q); } WG.lists = null; wListsSync();
    const club = Object.values(WG.rivals)[0]; wJtg().opp = {};
    const opp = wListsOpp(club, 2), sq = wListsSquad(opp);
    const g = wJT.simMatch(Object.assign(wListsOpts(sq.team, opp, 2), { ground: true }));
    return { win: g.win === 0, on: WG.lists.four.slice(0, 2).includes(p.id), d: g.tot[0] - g.tot[1] };
  },
  // soccer (issue #122, phase 9): a whole match, Simulate, your own players and call-ups as the eleven and the bench;
  // on: the extra player starts
  sc(who) {
    const p = SLAB.team(3, who, W_PCU.minOwn - 1); for (const q of wRoster()) { delete q.sc; wScOf(q); if (W_STARS.some(s => s.kind === q.kind)) q.sc.st = 1; } WG.pitch = null; wElevenSync();
    const club = Object.values(WG.rivals)[0]; wScg().opp = {};
    const opp = wPitchOpp(club, 2), sq = wPitchSquad(opp);
    const g = wSC.simMatch({ teams: [sq.team, opp], skill: wPitchSkillOf(2), mins: wPitchMins(), powers: true, ground: true, seed: (Math.random() * 1e9) | 0 });
    return { win: g.win === 0, on: WG.pitch.xi.includes(p.id), d: g.score[0] - g.score[1] };
  }
};
"""

WHO = (sys.argv[4] if len(sys.argv) > 4 else 'ctl,phoenix,kraken,behemoth,djinn,hydra,wyrm').split(',')


def pct(a, b): return f"{100 * a / b:5.1f}%" if b else '   - '


async def batch(pg, n, expr, per=10):
    out = []
    for i in range(0, n, per):
        k = min(per, n - i)
        out += await pg.evaluate(f"(() => {{ const o = []; for (let j = 0; j < {k}; j++) {{ try {{ o.push({expr}); }} catch (e) {{ o.push({{ err: String(e.stack || e) }}); }} }} return o; }})()")
    return out


async def main():
    t0 = time.time()
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(REALM_URL)
        await pg.wait_for_function("typeof wStart === 'function' && typeof W_STARS !== 'undefined'")
        await pg.add_script_tag(path=ROOT + '/test/realm_lab.js')
        await pg.add_script_tag(content=LAB_JS)
        if PRE: await pg.evaluate(PRE + "\n;0")
        res = {}
        for w in WHO:
            run = {'normal': f"SLAB.card('{w}', 'normal')", 'elite': f"SLAB.card('{w}', 'elite')", 'gf': f"SLAB.gf('{w}')", 'bd': f"SLAB.bd('{w}')", 'bk': f"SLAB.bk('{w}')", 'hk': f"SLAB.hk('{w}')", 'bl': f"SLAB.bl('{w}')", 'cr': f"SLAB.cr('{w}')", 'bx': f"SLAB.bx('{w}')", 'gl': f"SLAB.gl('{w}')", 'jt': f"SLAB.jt('{w}')", 'sc': f"SLAB.sc('{w}')"}
            res[w] = {k: (await batch(pg, N, e) if k in PARTS else []) for k, e in run.items()}
            print(f"  {w} done, {time.time() - t0:.0f}s", flush=True)
        await br.close()
    json.dump(res, open('/tmp/realm_stars_lab.json', 'w'))
    bad = [(w, k, r['err']) for w in res for k in res[w] for r in res[w][k] if 'err' in r]
    if bad: print('ERRORS', len(bad), bad[0])
    print(f"\n{N} of each. Card game at level 4, tier 2 (HP lost: in won pickup games). Football, baseball, basketball, hockey, bowling, curling, boxing (the extra player's bout, and the card), golf and jousting at an even level, tier 2.")
    print(f"{'':10} {'pickup win':>10} {'HP lost':>8} {'elite win':>10} {'HP lost':>8} {'football':>9} {'ties':>6} {'started':>8} {'baseball':>9} {'started':>8} {'basketball':>11} {'margin':>7} {'hockey':>8} {'margin':>7} {'in goal':>8} {'bowling':>8} {'margin':>7} {'curling':>8} {'margin':>7} {'bout':>7} {'card':>7} {'golf':>7} {'joust':>7} {'margin':>7} {'rides':>7}")
    for w in WHO:
        R = {k: [r for r in v if 'err' not in r] for k, v in res[w].items()}
        won = [r for r in R['normal'] if r['win']]; wel = [r for r in R['elite'] if r['win']]
        hp = sum(r['lost'] for r in won) / max(1, len(won)); hpe = sum(r['lost'] for r in wel) / max(1, len(wel))
        print(f"{('control' if w == 'ctl' else w):10} {pct(len(won), len(R['normal'])):>10} {hp:8.1f} {pct(len(wel), len(R['elite'])):>10} {hpe:8.1f} "
              f"{pct(sum(r['win'] for r in R['gf']), len(R['gf'])):>9} {pct(sum(r['tie'] for r in R['gf']), len(R['gf'])):>6} {pct(sum(r['on'] for r in R['gf']), len(R['gf'])):>8} "
              f"{pct(sum(r['win'] for r in R['bd']), len(R['bd'])):>9} {pct(sum(r['on'] for r in R['bd']), len(R['bd'])):>8} "
              f"{pct(sum(r['win'] for r in R['bk']), len(R['bk'])):>11} {sum(r['d'] for r in R['bk']) / max(1, len(R['bk'])):7.1f} "
              f"{pct(sum(r['win'] for r in R['hk']), len(R['hk'])):>8} {sum(r['d'] for r in R['hk']) / max(1, len(R['hk'])):7.2f} {pct(sum(r.get('at') == 'G' for r in R['hk']), len(R['hk'])):>8} "
              f"{pct(sum(r['win'] for r in R['bl']), len(R['bl'])):>8} {sum(r['d'] for r in R['bl']) / max(1, len(R['bl'])):7.1f} "
              f"{pct(sum(r['win'] for r in R['cr']), len(R['cr'])):>8} {sum(r['d'] for r in R['cr']) / max(1, len(R['cr'])):7.2f} "
              f"{pct(sum(r['win'] for r in R['bx']), len(R['bx'])):>7} {pct(sum(r['card'] for r in R['bx']), len(R['bx'])):>7} {pct(sum(r['win'] for r in R['gl']), len(R['gl'])):>7} "
              f"{pct(sum(r['win'] for r in R['jt']), len(R['jt'])):>7} {sum(r['d'] for r in R['jt']) / max(1, len(R['jt'])):7.2f} {pct(sum(r['on'] for r in R['jt']), len(R['jt'])):>7}")
    if 'sc' in PARTS:
        print(f"\n{'':10} {'soccer':>8} {'margin':>7} {'started':>8}")
        for w in WHO:
            R = [r for r in res[w]['sc'] if 'err' not in r]
            print(f"{('control' if w == 'ctl' else w):10} {pct(sum(r['win'] for r in R), len(R)):>8} {sum(r['d'] for r in R) / max(1, len(R)):7.2f} {pct(sum(r['on'] for r in R), len(R)):>8}")
    print(f"total {time.time() - t0:.0f}s")
    if errs: print('page errors:', errs[:3])

asyncio.run(main())
