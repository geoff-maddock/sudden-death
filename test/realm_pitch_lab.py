"""Realm soccer balance bot (issue #122, phase 12): headless soccer matches and Frost Boots in dist/realm.html.

  python3 test/realm_pitch_lab.py 200                 200 matches a row in every part
  python3 test/realm_pitch_lab.py 200 'W_SCG.oppBonus = { 1: 0, 2: 1, 3: 1, 4: 2 }'    a tuning override, run in the page first
  python3 test/realm_pitch_lab.py 300 '' tiers,gaps   only some parts (tiers, gaps, skills, powers, forms, tacs, subs, ground,
                                                      kits, callups, cups, exhib, single, umbral)
  python3 test/realm_pitch_lab.py 100 '' single goblin,phoenix   only those kinds' rows of single
  python3 test/realm_pitch_lab.py 400 'PLAB_OFF = 5000' single behemoth   single on another set of seeds
  python3 test/realm_pitch_lab.py 2 '' smoke          two matches of a few parts: a quick look that the lab still runs

Every match is the soccer engine played to a result, headless (wSC.simMatch), as Simulate plays it: the standard match
(4-minute halves, offside on), powers on, your side coached and casting as a Knight, theirs at the CPU skill of the
tier (Squire, Knight, Archmage; the Lich at tier U). No match ends level: extra time (a golden goal), then penalties.
Your side: a fresh journey with eight players at level 3 (the party's most), call-ups filling the eleven and the bench,
as the Pitch fills them; theirs: a rival's eleven and bench. The Pitch's own ways (the snow and the ice) are off as the
Realm's lab sets them (W_SCGND.lab), except in the ground part.
- tiers: by tier as the world sets it (their level yours plus the tier less one, the tier's rating bonus and coach).
- gaps: at your level plus a gap (-1 to +3), each tier in turn; then by tier at an even level.
- skills: their coach at an even level on tier 2 ratings, no bags: Squire, Knight, Archmage and the Lich.
- every match of those three parts goes in the match table: goals, shots a side, on target, saved, yellows, a red,
  penalties, throw-ins, corners, free kicks, how often extra time and a shoot-out come.
- powers: even level, both Knights: both sides' powers, neither, yours only, theirs only.
- forms, tacs: your formation held all match (theirs their own), then your tactic held (both sides held: the lab's
  tacLock; theirs as their coach picks it at kick-off).
- subs: your bench on (your coach's changes) and off (eleven, no bench).
- ground: the Pitch's snow and ice on and off.
- kits: by tier at an even level: plain, their bag only (as Simulate plays it), both bags (yours a full one, given by
  your coach), both bags and your eleven in gear (the mittens on your keeper).
- callups: eight of your own (call-ups fill) against fourteen of your own (no call-ups), even level, tier 2.
- cups: whole Frost Boots at level 3, Simulate every round: each round's win rate (tiers 1, 2, 2) and the cup's.
- exhib: the exhibition's two sides (wPitchTeams), each way, both Knights, powers on and off.
- single: each power alone, even level, both Knights, your side's powers only: a carrier in your eleven (the coach puts
  it where it fits) brings one power (each kind's two attacking, two defending and its ultimate; the superstars' too),
  everyone else none, against the
  same match with the carrier bringing none. Swing in win rate and in goal difference a match.
- umbral: the Rimed Pitch's champion (issue #122, phase 11): the Nadir eleven at your level, the Lich, their full bag,
  no hexes, each hex alone, and as PLAY draws them; the Archmage on the same eleven. Unseeded squads, so a run is
  steady only with enough matches (400 a row or more).
Writes /tmp/realm_pitch_lab.json."""
import asyncio, json, sys, os, time
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL
from playwright.async_api import async_playwright

N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
PRE = sys.argv[2] if len(sys.argv) > 2 else ''
ALL = 'tiers,gaps,skills,powers,forms,tacs,subs,ground,kits,callups,cups,exhib,single,umbral'
PARTS = (sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else ALL).split(',')
ROWS = sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] else None
SMOKE = PARTS == ['smoke']
if SMOKE: PARTS = ['tiers', 'skills', 'cups', 'single', 'umbral', 'exhib']; ROWS = ROWS or ['goblin']

LAB_JS = r"""
window.PLAB = {
  journey(lvl, own) {
    LAB = true; wStart(null, { club: pick(CLUB_IDS) });
    const max0 = W_PARTY.max; W_PARTY.max = Math.max(max0, own || max0);
    const kinds = shuffle(Object.keys(SIG).filter(k => FA_NAMES[k] && wSC.kinds[k] && !W_STARS.some(s => s.kind === k)));
    let i = 0; while (wRoster().length < (own || max0)) { const k = kinds[i++ % kinds.length]; wRecruit({ kind: k, lvl }, 'tavern'); }
    W_PARTY.max = max0;
    for (const p of wRoster()) { p.lvl = lvl; p.xp = 0; delete p.sc; delete p.gear; wScOf(p); }
    WG.pitch = null; wElevenSync(); RUN.gold = 1000;
  },
  // one match: their level is yours plus the gap (null: as the world sets it); tier sets their rating bonus and coach
  game(lvl, gap, tier, o) {
    o = o || {};
    PLAB.journey(lvl, o.own);
    if (o.gear) { const C = wElevenSync(), gk = C.xi[0]; let i = 0; for (const p of wRoster()) p.gear = { pitch: p.id === gk ? 'sc_mittens' : o.gear[i++ % o.gear.length] }; }
    const club = Object.values(WG.rivals)[0], keep = wBallOppLvl;
    if (gap != null) wBallOppLvl = () => Math.max(1, Math.min(W_PARTY.maxLvl, wNineTier() + gap));
    let opp; try { wScg().opp = {}; opp = wPitchOpp(club, tier); } finally { wBallOppLvl = keep; }
    const sk = wPitchSkillOf(tier); if (o.skill != null) sk[1] = o.skill;
    // (a formation as the Pitch tab sets it: the coach places your eleven in it)
    if (o.form) wElevenSetForm(o.form);
    const mine = wPitchSquad(opp).team;
    if (o.nobench) mine.roster = mine.roster.slice(0, 11);
    const bags = o.kit ? [o.kit === 'theirs' ? null : Object.assign({}, KIT_MINE), Object.assign({}, W_PITCH_KIT.opp[tier] || {})] : null;
    const t0 = performance.now();
    const g = wSC.simMatch(Object.assign({ teams: [mine, opp], skill: sk, mins: wSC.rules.mins, offside: true, powers: o.powers == null ? true : o.powers, ground: !!o.ground },
      o.tac ? { tac: [o.tac, null], tacLock: true } : {}, bags ? { bags } : {}));
    return PLAB.row(g, t0, { gap, tier, skill: sk[1], kit: o.kit || 'plain' });
  },
  row(g, t0, extra) {
    const T = g.taken || {};
    return Object.assign({ us: g.score[0], them: g.score[1], win: g.win === 0, et: !!g.et, so: g.by === 'so', gg: g.by === 'golden', ms: performance.now() - t0,
      sh: g.shots[0], shA: g.shots[1], sot: g.sot[0] + g.sot[1], shots: g.shots[0] + g.shots[1], saves: g.saves[0] + g.saves[1], yc: g.yellow[0] + g.yellow[1], red: g.red[0] + g.red[1] > 0,
      pens: T.penalty || 0, throws: T.throw || 0, corners: T.corner || 0, frees: T.free || 0, subs: g.subs ? [0, 1].map(s => (g.subs[s] || 0)) : [0, 0],
      used: [0, 1].map(s => (g.pots || []).filter(x => x.side === s).length), casts: [0, 1].map(s => (g.casts || []).filter(c => c.side === s).length) }, extra || {});
  },
  // the champion's match: the Nadir eleven at your level, the Lich (or skill), their full bag, these hexes ('draw': as PLAY draws them)
  nadir(lvl, hx, skill) {
    PLAB.journey(lvl);
    if (hx === 'draw') WG.umbral = { tries: { pitch: Math.floor(Math.random() * 1e6) }, pieces: [], beaten: {}, need: Object.keys(W_UMB_PIECES) };
    const opp = wUmbScTeam(lvl), hexes = hx === 'draw' ? wUmbScHexes('pitch', W_NADIR.pitch.hexes) : hx || [], sk = wPitchSkillOf(4); if (skill != null) sk[1] = skill;
    const t0 = performance.now();
    const g = wSC.simMatch({ teams: [wPitchSquad(opp).team, opp], skill: sk, mins: wSC.rules.mins, offside: true, powers: true, ground: false, bags: [null, Object.assign({}, W_PITCH_KIT.opp[4])], hexes, hexOn: 0 });
    return PLAB.row(g, t0, { hex: hx === 'draw' ? 'draw' : hexes.join('+') || 'none' });
  },
  cup(lvl) {
    PLAB.journey(lvl);
    const g0 = RUN.gold; const e = wBootEnter(); if (e) return { err: e, rounds: [], champ: false, gold: 0 };
    const D = WG.sccup, rounds = [];
    for (let i = 0; i < 3 && !D.done && !D.out; i++) {
      const r = D.round; wScg().met = {}; const why = wBootPlay('sim'); if (why) return { err: why, rounds, champ: false, gold: 0 }; WG.cardOffer = null;
      const g = (D.games[r] || []).find(x => x.a === 'me');
      if (g) rounds.push({ r, tier: W_FBOOT.tiers[r], win: g.w === 'me', end: g.end || '' });
      wBootCatchUp(); WG.cardOffer = null;
    }
    let k = 0; while (D.pending && k++ < 5) wBootCatchUp();
    return { rounds, champ: D.champ === 'me', gold: RUN.gold - g0 };
  },
  // the exhibition's sides, Rimewatch at home (0) or away (1)
  exhib(i, away, powers) {
    const T = wPitchTeams(), t0 = performance.now(), teams = away ? [T[1], T[0]] : T;
    const g = wSC.simMatch({ teams, skill: [1, 1], mins: wSC.rules.mins, offside: true, powers, ground: false, seed: 50000 + i });
    return Object.assign(PLAB.row(g, t0), { rim: g.win === (away ? 1 : 0), away, powers });
  },
  // each power alone: a carrier of kind k in your eleven (the coach places it; pw: one power, or none), everyone else none; your powers only
  single(i, k, pw) {
    const T = wPitchTeams(), A = JSON.parse(JSON.stringify(T[0])), B = JSON.parse(JSON.stringify(T[1]));
    A.roster.forEach(p => { p.pw = null; }); A.roster[9] = { n: 'Carrier', kind: k, num: 10, pw };
    const t0 = performance.now(), g = wSC.simMatch({ teams: [A, B], skill: [1, 1], mins: wSC.rules.mins, offside: true, powers: [true, false], ground: false, seed: 70000 + (window.PLAB_OFF || 0) + i });
    return PLAB.row(g, t0);
  },
};
// your full bag, and the gear your outfield players wear in the full kit (your keeper wears the mittens)
window.KIT_MINE = { draught: 2, sctonic: 1, sccider: 1, scgrease: 1 };
window.KIT_GEAR = ['sc_spikes', 'sc_laced', 'sc_shins', 'sc_armband', 'sc_scarf'];
"""

def pct(a, b): return f"{100 * a / b:5.1f}%" if b else '   - '

async def batch(pg, n, expr, per=10):
    out = []
    for i in range(0, n, per):
        k = min(per, n - i)
        out += await pg.evaluate(f"(() => {{ const o = []; for (let j = 0; j < {k}; j++) {{ const i = {i} + j; o.push({expr}); }} return o; }})()")
    return out

HEAD = '                                     n    win    goals for-against'
def row(label, rows, extra=''):
    if not rows: return
    n = len(rows); w = sum(g['win'] for g in rows); m = lambda k: sum(g[k] for g in rows) / n
    print(f"  {label:30s} {n:5d}  {pct(w, n)}   {m('us'):.2f}-{m('them'):.2f}{extra}")

def stats(label, rows):
    if not rows: return
    n = len(rows); m = lambda k: sum(g[k] for g in rows) / n; sot = sum(g['sot'] for g in rows); sh = sum(g['shots'] for g in rows)
    print(f"  {label:22s} {n:5d}  {m('us') + m('them'):5.2f}  {(m('sh') + m('shA')) / 2:5.1f}  {100 * sot / max(1, sh):4.0f}%  {100 * sum(g['saves'] for g in rows) / max(1, sot):4.0f}%  {m('yc'):4.2f}  {100 * m('red'):4.1f}%"
          f"  {m('pens'):4.2f}  {m('throws'):5.1f}  {m('corners'):4.1f}  {m('frees'):4.1f}  {100 * m('et'):4.1f}%  {100 * m('so'):4.1f}%")

FORMS = ['4-4-2', '4-3-3', '3-5-2', '5-3-2']
TACS = [('press', 'Press high'), ('deep', 'Sit deep'), ('counter', 'Counter')]

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof wBootEnter === 'function' && typeof wUmbScTeam === 'function'")
        await pg.add_script_tag(content=LAB_JS)
        if PRE: await pg.evaluate(PRE + "\n;0")
        t0 = time.time(); out = {}
        if 'tiers' in PARTS: out['tiers'] = await batch(pg, 3 * N, "PLAB.game(3, null, 1 + i % 3)")
        if 'gaps' in PARTS:
            out['gaps'] = []
            for gap in (-1, 0, 1, 2, 3): out['gaps'] += await batch(pg, N, f"PLAB.game(3, {gap}, 1 + i % 3)")
        if 'skills' in PARTS:
            out['skills'] = []
            for sk in (0, 1, 2, 3): out['skills'] += await batch(pg, N, f"PLAB.game(3, 0, 2, {{ skill: {sk} }})")
        if 'powers' in PARTS:
            out['powers'] = {}
            for k, v in (('both', 'true'), ('neither', 'false'), ('yours', '[true, false]'), ('theirs', '[false, true]')):
                out['powers'][k] = await batch(pg, N, f"PLAB.game(3, 0, 2, {{ skill: 1, powers: {v} }})")
        if 'forms' in PARTS:
            out['forms'] = {f: await batch(pg, N, f"PLAB.game(3, 0, 2, {{ skill: 1, form: '{f}' }})") for f in FORMS}
        if 'tacs' in PARTS:
            out['tacs'] = {t: await batch(pg, N, f"PLAB.game(3, 0, 2, {{ skill: 1, tac: '{t}' }})") for t, _ in TACS}
        if 'subs' in PARTS:
            out['subs'] = {'on': await batch(pg, N, "PLAB.game(3, 0, 2, { skill: 1 })"), 'off': await batch(pg, N, "PLAB.game(3, 0, 2, { skill: 1, nobench: true })")}
        if 'ground' in PARTS:
            out['ground'] = {'off': await batch(pg, N, "PLAB.game(3, 0, 2, { skill: 1 })"), 'on': await batch(pg, N, "PLAB.game(3, 0, 2, { skill: 1, ground: true })")}
        if 'kits' in PARTS:
            out['kits'] = {}
            for t in (1, 2, 3):
                for kit, opt in (('plain', '{}'), ('theirs', "{ kit: 'theirs' }"), ('both', "{ kit: 'both' }"), ('full', "{ kit: 'both', gear: KIT_GEAR }")):
                    out['kits'][f'{t}:{kit}'] = await batch(pg, N, f"PLAB.game(3, 0, {t}, {opt})")
        if 'callups' in PARTS:
            out['callups'] = {'eight': await batch(pg, N, "PLAB.game(3, 0, 2, { own: 8 })"), 'fourteen': await batch(pg, N, "PLAB.game(3, 0, 2, { own: 14 })")}
        if 'cups' in PARTS: out['cups'] = await batch(pg, N, "PLAB.cup(3)", per=5)
        if 'exhib' in PARTS:
            out['exhib'] = []
            for away in (0, 1):
                for pw in ('true', 'false'): out['exhib'] += await batch(pg, N, f"PLAB.exhib(i, {away}, {pw})")
        if 'single' in PARTS:
            kinds = await pg.evaluate("Object.keys(wSC.pows)")
            if ROWS: kinds = [k for k in kinds if k in ROWS]
            out['single'] = {}
            for k in kinds:
                out['single'][k] = {'none': await batch(pg, N, f"PLAB.single(i, '{k}', null)")}
                for nm, pw in (('att0', "{ att: 0, def: 0, only: 'att' }"), ('att1', "{ att: 1, def: 0, only: 'att' }"), ('def0', "{ att: 0, def: 0, only: 'def' }"), ('def1', "{ att: 0, def: 1, only: 'def' }"), ('ult', "{ att: 0, def: 0, only: 'ult' }")):
                    out['single'][k][nm] = await batch(pg, N, f"PLAB.single(i, '{k}', {pw})")
            out['singleNames'] = await pg.evaluate("(() => { const o = {}; for (const k in wSC.pows) o[k] = { att0: wSC.powOf(k, 'att', 0).n, att1: wSC.powOf(k, 'att', 1).n, def0: wSC.powOf(k, 'def', 0).n, def1: wSC.powOf(k, 'def', 1).n, ult: wSC.ultOf(k).n }; return o; })()")
        if 'umbral' in PARTS:
            u = out['umbral'] = {}
            u['arch'] = await batch(pg, N, "PLAB.nadir(3, [], 2)")
            u['none'] = await batch(pg, N, "PLAB.nadir(3, [])")
            for h in await pg.evaluate("Object.keys(wSC.hexes)"): u[h] = await batch(pg, N, f"PLAB.nadir(3, ['{h}'])")
            u['draw'] = await batch(pg, N, "PLAB.nadir(3, 'draw')")
            u['two'] = await batch(pg, N, "PLAB.nadir(3, (() => { const H = Object.keys(wSC.hexes), a = Math.floor(Math.random() * H.length); return [H[a], H[(a + 1 + Math.floor(Math.random() * (H.length - 1))) % H.length]]; })())")
        await br.close()
    json.dump(out, open('/tmp/realm_pitch_lab.json', 'w'))
    allg = [g for k in ('tiers', 'gaps', 'skills') for g in out.get(k, [])]
    print('override', PRE or '(none)', f' {time.time() - t0:.0f}s')
    print('page errors', len(errs), errs[:2])
    if allg:
        print('\nthe match (every match of the tiers, gaps and skills parts)')
        print('                            n  goals  shots  onT   saved  yel   red    pens  throw  corn  free   ET    pens SO')
        stats('all', allg)
        for t in (1, 2, 3): stats(f'tier {t}', [g for g in allg if g.get('tier') == t])
        print(f"  ({sum(g['ms'] for g in allg) / len(allg):.0f} ms a match)")
    if out.get('tiers'):
        print('\nby tier as the world sets it: their level yours plus the tier less one, the tier\'s rating bonus and coach'); print(HEAD)
        for t in (1, 2, 3): row(f"tier {t} (their level +{t - 1})", [g for g in out['tiers'] if g['tier'] == t])
    if out.get('gaps'):
        print('\nby level gap, your side at level 3 (each tier in turn)'); print(HEAD)
        for gap in (-1, 0, 1, 2, 3): row(f"gap {gap:+d} (their level - yours)", [g for g in out['gaps'] if g['gap'] == gap])
        print('by tier at an even level')
        for t in (1, 2, 3): row(f"tier {t}", [g for g in out['gaps'] if g['tier'] == t and g['gap'] == 0])
    if out.get('skills'):
        print('\ntheir coach, even level, tier 2 ratings'); print(HEAD)
        for sk, name in enumerate(['Squire', 'Knight', 'Archmage', 'Lich']): row(name, [g for g in out['skills'] if g['skill'] == sk])
    if out.get('powers'):
        print('\npowers, even level, both Knights'); print(HEAD + '   casts yours-theirs')
        for k, name in (('both', 'both sides'), ('neither', 'neither'), ('yours', 'yours only'), ('theirs', 'theirs only')):
            rs = out['powers'][k]; row(name, rs, f"      {sum(g['casts'][0] for g in rs) / len(rs):.1f}-{sum(g['casts'][1] for g in rs) / len(rs):.1f}")
    if out.get('forms'):
        print('\nyour formation held, even level, both Knights'); print(HEAD + '   shots yours-theirs')
        for f in FORMS: rs = out['forms'][f]; row(f, rs, f"      {sum(g['sh'] for g in rs) / len(rs):.1f}-{sum(g['shA'] for g in rs) / len(rs):.1f}")
    if out.get('tacs'):
        print('\nyour tactic held all match (both held: theirs as their coach picks it at kick-off)'); print(HEAD + '   shots yours-theirs')
        for t, name in TACS: rs = out['tacs'][t]; row(name, rs, f"      {sum(g['sh'] for g in rs) / len(rs):.1f}-{sum(g['shA'] for g in rs) / len(rs):.1f}")
    if out.get('subs'):
        print('\nyour changes, even level, both Knights'); print(HEAD + '   your changes a match')
        for k, name in (('on', 'a bench, your coach changes'), ('off', 'no bench')): rs = out['subs'][k]; row(name, rs, f"      {sum(g['subs'][0] for g in rs) / len(rs):.1f}")
    if out.get('ground'):
        print('\nthe Pitch\'s snow and ice, even level, both Knights'); print(HEAD + '   shots a side')
        for k in ('off', 'on'): rs = out['ground'][k]; row(k, rs, f"      {sum(g['sh'] + g['shA'] for g in rs) / len(rs) / 2:.1f}")
    if out.get('kits'):
        print('\ngear and potions, by tier at an even level'); print(HEAD + '   potions used, yours-theirs')
        for t in (1, 2, 3):
            for kit, name in (('plain', 'plain'), ('theirs', 'their bag only'), ('both', 'both bags'), ('full', 'both bags, you in gear')):
                rs = out['kits'][f'{t}:{kit}']; row(f"tier {t}: {name}", rs, f"      {sum(g['used'][0] for g in rs) / len(rs):.1f}-{sum(g['used'][1] for g in rs) / len(rs):.1f}")
    if out.get('callups'):
        print('\ncall-ups, even level, tier 2'); print(HEAD)
        row('eight of your own, call-ups fill', out['callups']['eight']); row('fourteen of your own', out['callups']['fourteen'])
    if out.get('cups'):
        cups = out['cups']; print('\nFrost Boots, level 3, Simulate every round')
        for k, name in enumerate(['quarter-final (tier 1)', 'semi-final (tier 2)', 'final (tier 2)']):
            pl = [r for c in cups for r in c['rounds'] if r['r'] == k]
            print(f"  {name:24s} played {len(pl):4d}  won {pct(sum(r['win'] for r in pl), len(pl))}")
        print(f"  champion {pct(sum(c['champ'] for c in cups), len(cups))} of {len(cups)} cups; gold a cup {sum(c['gold'] for c in cups) / len(cups):+.0f} (fee and prize)")
    if out.get('exhib'):
        print('\nthe exhibition (wPitchTeams), both Knights: Rimewatch\'s win')
        for away in (0, 1):
            for pw in (True, False):
                rs = [g for g in out['exhib'] if g['away'] == away and g['powers'] == pw]
                print(f"  Rimewatch {'away' if away else 'at home'}, powers {'on' if pw else 'off'}: {pct(sum(g['rim'] for g in rs), len(rs))} of {len(rs)}")
    if out.get('single'):
        print('\neach power alone (your side\'s only; one carrier in your eleven, everyone else none), swing against the carrier bringing none')
        print('  kind       power                         win    swing   goal diff swing')
        names = out['singleNames']
        for k, R in out['single'].items():
            b = R['none']; bw = sum(g['win'] for g in b) / len(b); bd = sum(g['us'] - g['them'] for g in b) / len(b)
            print(f"  {k:10s} {'(none)':28s} {100 * bw:5.1f}%")
            for nm in ('att0', 'att1', 'def0', 'def1', 'ult'):
                rs = R[nm]; w = sum(g['win'] for g in rs) / len(rs); d = sum(g['us'] - g['them'] for g in rs) / len(rs)
                flag = '  <<' if abs(100 * (w - bw)) >= 15 or abs(d - bd) >= .6 else ''
                print(f"  {'':10s} {names[k][nm][:28]:28s} {100 * w:5.1f}%  {100 * (w - bw):+5.1f}   {d - bd:+.2f}{flag}")
    if out.get('umbral'):
        u = out['umbral']; print('\nthe Rimed Pitch\'s champion (tier U): the Nadir eleven at your level, their full bag'); print(HEAD + '   swing')
        w0 = sum(g['win'] for g in u['none']) / len(u['none'])
        for k, name in [('arch', 'an Archmage, no hexes'), ('none', 'the Lich, no hexes')] + [(h, h) for h in u if h not in ('arch', 'none', 'draw', 'two')] + [('draw', 'the champion as played'), ('two', 'two hexes (the finale)')]:
            rs = u[k]; w = sum(g['win'] for g in rs) / len(rs); row(name, rs, '' if k == 'none' else f"   {100 * (w - w0):+5.1f}")
    if SMOKE:
        bad = [k for k in out if not out[k]]
        if errs or bad: print('smoke FAILED', errs[:2], bad); sys.exit(1)
        print('smoke ok')

asyncio.run(main())
