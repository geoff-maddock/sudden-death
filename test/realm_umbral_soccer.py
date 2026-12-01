# Realm: soccer in the Umbral (issue #122, phase 11). Tier U at the Pitch (tier 4: the rating bonus, the Lich coaching
# them, a full bag), soccer's hexes (each does what it says, none changes a match without them), a player's own ultimate
# and a side drawn in shadow (nothing changes a match without them), the Rimed Pitch (the Hoarfrost Pitch's dark mirror,
# with its guards and gate) and its champion end to end: PLAY opens the card with the hexes, the match starts the
# Realm's soccer match at tier U with them (named in the log, at the kick-off, on the pitch and on the bar), the Pitch's
# snow and ice off, always the standard match; it saves and resumes (after a reload too); a win pays the Frozen Whistle
# and a loss counts a try; the toll is paid once, at the kick-off; backing away from the card costs nothing; Simulate
# and LAB settle at once; a finale round plays through the same adapter; a Hardcore journey lost in a finale round ends
# on the end screen with no result card over it. The Seal's count: a new Umbral asks for all eleven pieces; one opened
# after jousting's champion and before soccer's asks for its ten (on it since the unlock), one opened before jousting's
# for the nine (u4j), mid-Seal too, and every word of the count reads its own. The champion's feat, the piece's song,
# the Quick start's row, and the redeemed champion's own ultimate.
# Asserts; exits nonzero on failure.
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
window.__T = (ks, nm, extra) => Object.assign({ name: nm, short: nm.slice(0, 3).toUpperCase(), roster: ks.map((k, i) => ({ n: nm + i, kind: k })) }, extra || {});
window.__KS = ['golem', 'dwarf', 'troll', 'ogre', 'minotaur', 'elf', 'witch', 'vampire', 'gorgon', 'werewolf', 'goblin', 'kobold', 'harpy', 'spider'];
window.__A = () => __T(__KS, 'Mine'); window.__B = () => __T(__KS.slice().reverse(), 'Other');
// run the match on screen to its end (choices and changes taken as they come, a shoot-out kicked)
window.__run = max => { const dt = 1 / 30; for (let t = 0; t < (max || 200000) && wSC.phase !== 'over'; t++) {
    if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); if (wSC.subCard) wSC.subChoose(null); const so = wSC.so; if (so && so.wait) wSC.soPick(so.wait === 'kick' ? { aim: 'left' } : { dive: 'right' });
    wSC.now += dt; wSC.tick(dt); } return wSC.phase === 'over'; };
// the live match into its last seconds, side `lead` five up: whatever happens, it is theirs
window.__last = lead => { const G = wSC.G; G.half = 2; G.clock = G.plen - 1; G.score = lead ? [0, 5] : [5, 0]; wSC.setMode('watch'); wSC.pause(false); return __run(); };
0"""
HEXCAP = "window.__ft = []; const ft = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t) { if (typeof t === 'string' && t.includes('Hex')) window.__ft.push(t); return ft.apply(this, arguments); }; 0"
CLOSE = "document.querySelectorAll('#wPitchOk').forEach(x => x.click())"

async def boot(pg):
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
    await pg.evaluate(HELP)

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1280, 'height': 900})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof wUmbScTeam === 'function'")
        await boot(pg)
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        # (a new Umbral, opened now: SET.pitchMins and offside set away from the standard, to see the champion's match ignore them)
        await pg.evaluate("""wSetFlag('champion'); WG.umbral.seen = WG.dayAbs; RUN.hp = RUN.maxhp = 200; RUN.gold = 500;
          SET.pitchMins = wSC.rules.minsAt.find(m => m !== wSC.rules.mins); SET.pitchOffside = false;
          const ks = ['elf', 'spider', 'gorgon', 'dwarf', 'golem', 'werewolf'].filter(k => !wRoster().some(p => p.kind === k));
          while (wRoster().length < 6 && ks.length) wRecruit({ kind: ks.pop(), lvl: 6 }, 'tavern');
          for (const p of wRoster()) p.lvl = 6; WG.pitch = null; wElevenSync(); wSave()""")

        # ---------- tier U in the tables ----------
        tb = await pg.evaluate("""({ bonus: Object.assign({}, W_SCG.oppBonus), skill: [1, 2, 3, 4].map(t => wPitchSkillOf(t)), name: W_BALL_SKILL[wPitchSkillOf(4)[1]], skills: wSC.skills.length,
          bag: W_PITCH_KIT.opp[4], pots: Object.keys(wSC.potions), tiers: [1, 2, 3].map(t => JSON.stringify(W_PITCH_KIT.opp[t])), need: WG.umbral.need.length, all: Object.keys(W_UMB_PIECES).length })""")
        check(tb['bonus']['1'] == 0 and tb['bonus']['2'] == 4 and tb['bonus']['3'] == 8 and '4' in tb['bonus'] and tb['skill'] == [[1, 0], [1, 1], [1, 2], [1, 3]] and tb['name'] == 'Lich' and tb['skills'] == 3,
              'tier U is a fourth row: its rating bonus, the Lich (skill 3; the exhibition still offers three skills); tiers 1 to 3 as they were', tb)
        check(sorted(tb['bag'].keys()) == sorted(tb['pots']) and all(v >= 1 for v in tb['bag'].values()), 'their bench brings a full bag at tier U', tb)
        check(tb['need'] == 11 and tb['all'] == 11, 'an Umbral opened now asks for all eleven pieces', tb)

        # ---------- the Lich: its own row ----------
        lc = await pg.evaluate("""(() => { const out = {}, J = x => JSON.stringify(x);
          wSC.start({ seed: 7, teams: [__A(), __B()], skill: [1, 3], mode: 'watch' }); wSC.hide(); out.g = { skill: wSC.G.skill.slice(), lich: wSC.G.lich };
          wSC.start({ seed: 7, teams: [__A(), __B()], skill: [1, 2], mode: 'watch' }); wSC.hide(); out.plain = wSC.G.lich === undefined;
          const L = wSC.lich, A = wSC.cpu[2]; out.row = Object.keys(A).every(k => J(L[k]) === J(A[k]));
          wSC.start({ seed: 7, teams: [__A(), __B()], skill: [1, 3], mode: 'watch' }); wSC.hide(); out.fx = { lich: ['aim', 'safe', 'save'].map(k => wSC.fx(1, k)), mine: ['aim', 'safe', 'save'].map(k => wSC.fx(0, k)), want: ['aim', 'safe', 'save'].map(k => L.fx[k] + (wSC.skillFx[2][k] || 0)) };
          out.differ = J(wSC.simMatch({ seed: 31, teams: [__A(), __B()], skill: [1, 3] })) !== J(wSC.simMatch({ seed: 31, teams: [__A(), __B()], skill: [1, 2] }));
          // the Lich's side against a Knight's beats an Archmage's, over the same seeds
          let gl = 0, ga = 0; for (let s = 0; s < 16; s++) { const a = wSC.simMatch({ seed: 500 + s, teams: [__A(), __A()], skill: [1, 3] }), b = wSC.simMatch({ seed: 500 + s, teams: [__A(), __A()], skill: [1, 2] }); gl += a.score[1] - a.score[0]; ga += b.score[1] - b.score[0]; }
          out.gd = [gl, ga]; return out; })()""")
        check(lc['g'] == {'skill': [1, 2], 'lich': [0, 1]} and lc['plain'], 'skill 3 is the Lich: its side reads 2 for every table by skill, marked G.lich; none without it', lc)
        check(lc['row'] and all(abs(a - b) < 1e-9 for a, b in zip(lc['fx']['lich'], lc['fx']['want'])) and lc['fx']['mine'] == [0, 0, 0] and lc['fx']['want'][0] > 0 and lc['fx']['want'][1] < 0 and lc['fx']['want'][2] > 0 and lc['differ'],
              'it chooses as an Archmage does, and its side plays with surer feet and hands all match (shots on target, passes harder to cut out, a surer keeper; yours not): a different match', lc)
        check(lc['gd'][0] > lc['gd'][1], 'over the same sixteen seeds, the Lich does better against a Knight than an Archmage does', lc['gd'])

        # ---------- hexes ----------
        hx = await pg.evaluate("""(() => { const out = {}, J = x => JSON.stringify(x), base = { teams: [__A(), __B()], powers: true, bags: [{ draught: 1 }, { draught: 1, scgrease: 1 }], ground: true, skill: [1, 2] };
          const sim = o => J(wSC.simMatch(Object.assign({}, base, o)));
          out.ids = Object.keys(wSC.hexes);
          out.same = sim({ seed: 21 }) === sim({ seed: 21, hexes: [] }) && sim({ seed: 22 }) === sim({ seed: 22, hexes: ['nothing', 'toString'] });
          const fx = (h, on, pw) => { wSC.start({ seed: 5, mode: 'watch', teams: [__A(), __B()], powers: pw !== false, hexes: [h], hexOn: on }); wSC.hide(); return { me: { tire: wSC.fx(0, 'tire'), foul: wSC.fx(0, 'foul'), save: wSC.fx(0, 'save'), cut: wSC.fx(0, 'cut') }, them: { tire: wSC.fx(1, 'tire'), foul: wSC.fx(1, 'foul'), save: wSC.fx(1, 'save'), cut: wSC.fx(1, 'cut') }, msg: wSC.msg, hex: wSC.hex(), line: wSC.hexLine() }; };
          const H = wSC.hexes; out.H = { tire: H.gravecold.tire, foul: H.blindref.foul, save: H.shroudgoal.save, cut: H.graveturf.cut };
          out.g = fx('gravecold'); out.b = fx('blindref'); out.s = fx('shroudgoal'); out.t = fx('graveturf'); out.g1 = fx('gravecold', 1); out.np = fx('graveturf', 0, false);
          wSC.start({ seed: 5, mode: 'watch', teams: [__A(), __B()] }); wSC.hide(); out.none = { hex: wSC.hex(), tire: wSC.fx(0, 'tire') };
          out.differ = sim({ seed: 23 }) !== sim({ seed: 23, hexes: ['gravecold', 'shroudgoal'] });
          // they act in the play: a side under Grave Cold tires faster; with the Shrouded Goal their keeper keeps out more
          const tired = h => { const s = wSC.simMatch(Object.assign({}, base, { seed: 41, hexes: h ? [h] : [] })); return s; };
          out.cold = [tired(null), tired('gravecold')].map(s => JSON.stringify(s.box && s.box[0] ? s.box[0].map(r => r.sta).filter(x => x != null) : null));
          return out; })()""")
        H = hx['H']
        check(hx['same'] and hx['none']['hex'] is None and hx['none']['tire'] == 1, 'no hexes (or none the engine knows) and the match is the same match, seed for seed', hx['none'])
        check(sorted(hx['ids']) == ['blindref', 'gravecold', 'graveturf', 'shroudgoal'], 'soccer has four hexes', hx['ids'])
        check(abs(hx['g']['me']['tire'] - H['tire']) < 1e-9 and hx['g']['them']['tire'] == 1 and abs(hx['g1']['them']['tire'] - H['tire']) < 1e-9 and hx['g1']['me']['tire'] == 1,
              'Grave Cold: your players tire faster (theirs not); on the other side, the other way', [hx['g']['me'], hx['g1']['me']])
        check(abs(hx['b']['me']['foul'] - H['foul']) < 1e-9 and hx['b']['them']['foul'] == 1, 'The Blind Referee: your tackles are called as fouls more often (theirs not)', hx['b'])
        check(abs(hx['s']['them']['save'] - H['save']) < 1e-9 and hx['s']['me']['save'] == 0, 'The Shrouded Goal: their keeper keeps out more of your shots (yours not)', hx['s'])
        check(abs(hx['t']['them']['cut'] - H['cut']) < 1e-9 and hx['t']['me']['cut'] == 0 and abs(hx['np']['them']['cut'] - H['cut']) < 1e-9, 'The Grave Turf: they cut out more of your passes (and a hex works with powers off too)', [hx['t'], hx['np']['them']])
        check('Hexes on' in hx['g']['msg'] and 'Grave Cold' in hx['g']['msg'] and hx['g']['hex'] == {'ids': ['gravecold'], 'on': 0} and 'Grave Cold' in hx['g']['line'], 'they are named at the kick-off and kept on the match', hx['g'])
        check(hx['differ'], 'a match with hexes is a different match', hx)

        # ---------- the board behind the far touchline: each match's own name, drawn, in one page (phase 11's review) ----------
        bd = await pg.evaluate("""(() => { const seen = [], spy = P => { if (!P) return; const f = P.fillText; P.fillText = function (t) { if (typeof t === 'string' && / PITCH$/.test(t)) seen.push(t); return f.apply(this, arguments); }; };
          spy(CanvasRenderingContext2D.prototype); if (typeof OffscreenCanvasRenderingContext2D !== 'undefined') spy(OffscreenCanvasRenderingContext2D.prototype);
          const draw = o => { seen.length = 0; wSC.start(Object.assign({ seed: 2, mode: 'watch', teams: [__A(), __B()] }, o)); wSC.show(); wSC.render(); wSC.hide(); return seen.slice(-1)[0] || null; };
          return [draw({}), draw({ sign: 'The Rimed Pitch' }), draw({})]; })()""")
        check(bd == ['THE HOARFROST PITCH', 'THE RIMED PITCH', 'THE HOARFROST PITCH'], 'each match draws its own ground on the board: a light match, a Nadir match, then a light one again, in one page', bd)

        # ---------- a player's own ultimate, and a side in shadow ----------
        uo = await pg.evaluate("""(() => { const B = __B(); B.roster[8].ult = 'whiteoutsc'; B.shade = 1; wSC.start({ seed: 3, mode: 'watch', powers: true, teams: [__A(), B] }); wSC.hide(); const G = wSC.G, L = wSC.L;
          const i = L.pl.findIndex(p => p.side === 1 && p.ri === 8), j = L.pl.findIndex(p => p.side === 1 && p.ri !== 8 && !p.off); G.song[1] = 100; G.poss = 1;
          const opts = wSC.ultOpts(1), own = (opts.find(o => o.i === i) || {}).id, other = (opts.find(o => o.i === j) || {}).id, kind = wSC.ultOf(L.pl[j].kind).id;
          const ids = Object.values(wSC.ult).map(u => u.id);
          const out = { own, other, kind, clash: ids.includes('whiteoutsc'), shade: G.teams[1].shade, mine: G.teams[0].shade, n: wSC.ultOwn.whiteoutsc.n };
          for (let t = 0; t < 3000 && wSC.phase !== 'live'; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); } wSC.give(i); G.song[1] = 100; out.cast = wSC.castUlt(1, i); out.fx = [wSC.fx(1, 'shot'), wSC.fx(1, 'blind')];
          const J = x => JSON.stringify(x); out.same = J(wSC.simMatch({ seed: 9, teams: [__A(), __B()], powers: true })) === J(wSC.simMatch({ seed: 9, teams: [__A(), Object.assign(__B(), { shade: 0 })], powers: true }));
          return out; })()""")
        check(uo['own'] == 'whiteoutsc' and uo['other'] == uo['kind'] and not uo['clash'] and uo['n'] == 'The White-Out', 'a player sent with an ultimate of their own casts it (an id no kind has); everyone else their kind\'s', uo)
        check(uo['cast'] == '' and uo['fx'][0] > 0 and uo['fx'][1] < 1, 'the White-Out: their keeper set late, your shots harder to keep out', uo)
        check(uo['shade'] == 1 and uo['mine'] is None and uo['same'], 'a side sent in shadow is kept so (drawn in shadow); the match is the same match', uo)

        # ---------- the champion and the Rimed Pitch ----------
        ch = await pg.evaluate("""(() => { const C = W_NADIR.pitch, ch = DB.chars[C.char], T = wUmbScTeam(6), m = MAPS['u:g_sheet'], F = wSC.forms[T.form];
          const champ = T.roster.findIndex(x => x.ult), k = T.spot.indexOf(champ);
          return { C, greet: ch.greet, play: ch.topics.play.act, map: !!m && m.npcs.some(n => n.id === C.char), mapName: m && m.name, grounds: Object.keys(W_UMB4.grounds).length, inMaps: W_UMB.maps.includes('g_sheet'),
            guards: [0, 1].map(i => !!m && m.npcs.some(n => n.id === wUmbGuardOf('g_sheet', i))), gate: W_UMB4.gate[C.region], wall: !!(m && m.gauntlet), team: T.name, shade: T.shade,
            champ: T.roster.filter(x => x.ult).map(x => [x.n, x.ult]), role: k >= 0 ? F[k][1] : null, n: T.roster.length, gear: T.roster.some(x => x.gear), pts: (() => { const keepR = Math.random, k0 = W_SCG.oppBonus[4], seeded = () => { let a = 777; Math.random = () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; };
              try { seeded(); const A = wUmbScTeam(6); seeded(); W_SCG.oppBonus[4] = 0; const B = wUmbScTeam(6); const sum = r => Object.values(r).reduce((x, y) => x + y, 0);
                return A.roster.map((p, i) => [sum(p.r) - sum(B.roster[i].r), k0, Object.values(p.r).some(v => v >= wSC.cap) ? 1 : 0]); } finally { Math.random = keepR; W_SCG.oppBonus[4] = k0; } })(),
            h1: wUmbScHexes('pitch', 1), h2: wUmbScHexes('pitch', 1), piece: W_UMB_PIECES.soccer, five: W_UMB5.engine.soccer, audit: wAudit(),
            kraken: (ENEMIES.u_kraken || Object.values(ENEMIES).find(e => e.sport === 'soccer' && e.boss) || {}).sport || null, music: W_GRD_MUSIC.pitch.umb ? 1 : 0 }; })()""")
        C = ch['C']
        check(C['ground'] == 'g_sheet' and C['map'] == 'u:g_sheet' and C['region'] == 'rime' and C['engine'] == 'pitch' and C['piece'] == 'soccer' and C['hexes'] in (1, 2) and ch['map'] and ch['five'] == 'pitch',
              'the Rimed Pitch\'s champion holds the Frozen Whistle, stands on the dark ground, and soccer has its way to play in the Seal', ch)
        check(ch['mapName'] == 'The Rimed Pitch' and ch['inMaps'] and ch['grounds'] == 10 and all(ch['guards']) and ch['gate'] == 'frostmint' and ch['wall'],
              'the Hoarfrost Pitch has its dark mirror, the Rimed Pitch: built by the transform, with its two guards, the Rimewatch\'s gate and the bone wall', ch)
        check('PLAY' in ch['greet'] and 'RULES' in ch['greet'] and ch['play'] == 'unadir:pitch' and ch['n'] == 14 and ch['champ'] == [['Ingrid Hale', 'whiteoutsc']] and ch['role'] == 'forward' and ch['shade'] and not ch['gear'],
              'she says PLAY and RULES, and fields the Nadir eleven and a bench in shadow, herself up front with her own ultimate', ch)
        # (the same player with and without tier U's points, under the same seeded random: phase 11's review)
        check(all(d == want or (cap and d < want) for d, want, cap in ch['pts']) and ch['pts'][0][1] >= 1, 'their players are at your level, with tier U\'s points on top', ch['pts'])
        check(ch['piece']['n'] == 'The Frozen Whistle' and ch['h1'] == ch['h2'] and len(ch['h1']) == C['hexes'], 'the piece, and the hexes for a try are fixed (a reload draws the same)', ch)
        check(ch['audit'] == [], 'the audit is clean', ch['audit'])
        check(ch['kraken'] == 'soccer' and ch['music'] == 1, 'the soccer legend of the card game is still there, apart; the ground\'s music knows a Nadir match by the match itself too', ch)

        # PLAY, past the guards and the gate: the card, then the match
        await pg.evaluate("WG.umbral.guards = { 'g_sheet:0': WG.dayAbs, 'g_sheet:1': WG.dayAbs }; WG.umbral.gates = { pitch: WG.dayAbs }; " + HEXCAP + "; wRunAct('unadir:pitch', 'nadir_pitch')")
        await pg.wait_for_function("!!document.querySelector('[data-usc]')")
        cd = await pg.evaluate("""(() => { const t = document.getElementById('modalBox').textContent, hx = wUmbScHexes('pitch', W_NADIR.pitch.hexes);
          return { tierU: t.includes('tier U'), lich: t.includes('Lich'), hexes: hx.every(h => t.includes(wSC.hexes[h].n)), hx, free: t.includes('first match is free'), feat: t.includes('two goals'), halves: t.includes(`two halves of ${wSC.rules.mins} minutes with offside on`), white: t.includes('The White-Out') }; })()""")
        check(cd['tierU'] and cd['lich'] and cd['hexes'] and cd['free'] and cd['feat'] and cd['halves'] and cd['white'], 'PLAY opens the game card: tier U, the Lich, the hexes for this try, the first match free, the feat, the White-Out, always the standard match', cd)
        await pg.click('[data-usc="manage"]')
        await pg.wait_for_function("UI.view === 'pitch' && wPitchLive() && !!WG.scg.live.snap")
        gm = await pg.evaluate("""(() => { wSC.pause(true); const G = wSC.G, W = WG.scg.live.world;
          return { tier: W.tier, kind: W.kind, club: W.club, skill: G.skill, lich: G.lich, hex: wSC.hex(), opp: G.teams[1].name, bag: G.bags[1], ground: G.ground || null, mins: G.mins, offside: G.offside,
            set: [SET.pitchMins, SET.pitchOffside], std: wSC.rules.mins, log: WLOG.slice(-6).map(l => l[0]).join(' | '), champ: G.teams[1].roster.some(m => m.ult === 'whiteoutsc'), shade: !!G.teams[1].shade,
            mine: !!G.teams[0].shade, sign: G.sign || null, note: document.getElementById('wPitchNote').textContent }; })()""")
        check(gm['tier'] == 4 and gm['kind'] == 'unadirsc' and gm['club'] == 'nadir:pitch' and gm['skill'] == [1, 2] and gm['lich'] == [0, 1] and gm['opp'] == 'Rimed Pitch Nadir' and sorted(gm['bag'].keys()) == sorted(tb['pots']) and gm['champ'] and gm['shade'] and not gm['mine'],
              'the match starts the Realm\'s soccer match at tier U against the Nadir eleven, in shadow: the Lich coaching, a full bag, the champion\'s own ultimate', gm)
        check(gm['ground'] is None and gm['mins'] == gm['std'] and gm['offside'] and gm['set'][0] != gm['std'] and gm['set'][1] is False and 'From the next match' not in gm['note'] and 'exhibition' not in gm['note'] and gm['sign'] == 'THE RIMED PITCH',
              'no snow or ice on the Rimed Pitch, its name on the board, and it is always the standard match (Settings left as they were, and no "from the next match" or "exhibition" note)', gm)
        names = await pg.evaluate("wSC.hex() ? wSC.hex().ids.map(h => wSC.hexes[h].n) : []")
        check(gm['hex'] and gm['hex']['ids'] == cd['hx'] and gm['hex']['on'] == 0 and 'draws the hexes' in gm['log'] and 'Hexes' in gm['note'] and 'tier U' in gm['note'] and all(n in gm['note'] for n in names),
              'the drawn hexes are on the match, named in the log and on the bar', [gm['note'][-200:], gm['hex']])
        await pg.evaluate("window.__ft = []; wSC.pause(false)")
        await pg.wait_for_function("window.__ft.some(t => t.startsWith('Hexes on'))")
        ft = await pg.evaluate("window.__ft.filter(t => t.startsWith('Hexes on')).slice(-1)[0]")
        check(all(n in ft for n in names), 'the hexes are on the pitch, under the scoreboard', ft)

        # save and leave, then resume: the hexes and the Lich come back with it
        rs = await pg.evaluate("""(() => { wPitchLeaveGame(); const out = { left: UI.view, live: wPitchLive() }; wResumePitch(); wSC.pause(true); const G = wSC.G;
          return Object.assign(out, { back: UI.view, lich: G.lich, hex: wSC.hex() && wSC.hex().ids, kind: WG.scg.live && WG.scg.live.world.kind, ground: G.ground || null }); })()""")
        check(rs['live'] and rs['left'] != 'pitch' and rs['back'] == 'pitch' and rs['lich'] == [0, 1] and rs['hex'] == cd['hx'] and rs['kind'] == 'unadirsc' and rs['ground'] is None, 'save and leave keeps the match; resumed, it is still tier U with its hexes', rs)
        # ...and after a reload too
        await pg.evaluate("wPitchLeaveGame(); wSave()")
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof wUmbScTeam === 'function'")
        await boot(pg)
        await pg.evaluate("wStart(wLoadSave())"); await pg.wait_for_function("UI.view === 'world' && !!WG")
        await pg.evaluate("for (let i = 0; i < 4 && !document.getElementById('modal').hidden; i++) { const b = [...document.querySelectorAll('#modalBox button')].find(x => /Later|Not now/.test(x.textContent)); if (b) b.click(); else break; }")
        rl = await pg.evaluate("""(() => { const live = wPitchLive(), g0 = RUN.gold; RUN.gold = 0; const why = wNadirMatch('pitch'); const card = !!document.querySelector('[data-usc]'); RUN.gold = g0; wSC.pause(true);
          return { live, why, card, view: UI.view, lich: wSC.G.lich, hex: wSC.hex() && wSC.hex().ids, need: WG.umbral.need.length }; })()""")
        check(rl['live'] and rl['why'] == '' and not rl['card'] and rl['view'] == 'pitch' and rl['lich'] == [0, 1] and rl['hex'] == cd['hx'] and rl['need'] == 11,
              'after a reload the match is waiting: PLAY picks it up (no card, no toll asked), tier U with its hexes; this Umbral still asks for all eleven pieces', rl)

        # a loss (five down in the last second) counts a try, and pays no piece
        ls = await pg.evaluate("(() => { const done = __last(1); " + CLOSE + "; return { done, tries: WG.umbral.tries.pitch || 0, pieces: WG.umbral.pieces.slice(), last: WG.scg.games[0] }; })()")
        check(ls['done'] and ls['tries'] == 1 and 'soccer' not in ls['pieces'] and ls['last']['r'] == 'lose' and ls['last']['tier'] == 4, 'a loss counts a try, and the whistle stays with her', ls)
        await pg.evaluate("wLeavePitch(); wDrain()")

        # backing away from the card costs nothing, even on a retry
        bk = await pg.evaluate("""(() => { RUN.gold = 200; const g0 = RUN.gold; const why = wNadirMatch('pitch'); const card = !!document.querySelector('[data-usc]'); const toll = document.getElementById('modalBox').textContent.includes('toll, 20 gold');
          document.getElementById('wUscNo').click(); return { why, card, toll, back: RUN.gold - g0, live: wPitchLive() }; })()""")
        check(bk['why'] == '' and bk['card'] and bk['toll'] and bk['back'] == 0 and not bk['live'], 'on a retry the card names the toll, and backing away costs nothing', bk)

        # a win pays the Frozen Whistle (and its gold); the toll is paid once, at the kick-off
        await pg.evaluate("RUN.gold = 200; window.__g1 = RUN.gold; window.__l0 = WLOG.length; wNadirMatch('pitch')")
        await pg.wait_for_function("!!document.querySelector('[data-usc]')")
        await pg.click('[data-usc="play"]')
        await pg.wait_for_function("UI.view === 'pitch' && wPitchLive() && wSC.mode === 'play'")
        tl = await pg.evaluate("({ paid: window.__g1 - RUN.gold, lines: WLOG.slice(window.__l0).filter(l => /pay the toll/.test(l[0])).length })")
        wn = await pg.evaluate("(() => { const done = __last(0); " + CLOSE + "; return { done, pieces: WG.umbral.pieces.slice(), beaten: !!WG.umbral.beaten.pitch, gold: RUN.gold - window.__g1, paid: WG.umbral.paid && WG.umbral.paid.pitch, well: !!(WG.umbral.well || {}).soccer, again: wNadirMatch('pitch'), log: WLOG.slice(-12).map(l => l[0]).join(' | ') }; })()")
        check(tl['paid'] == 20 and tl['lines'] == 1 and wn['paid'] == 1, 'the retry\'s toll is paid at the kick-off, once', [tl, wn])
        check(wn['done'] and 'soccer' in wn['pieces'] and wn['beaten'] and wn['gold'] >= 100 - 20 and 'yours' in wn['again'] and '1 of 11 pieces' in wn['log'] and wn['well'],
              'a win pays the Frozen Whistle and the gold (1 of 11), won well by five goals (the feat), and she has nothing left to play for', wn)
        await pg.evaluate("wLeavePitch(); wDrain()")

        sm = await pg.evaluate("""(() => { const U = WG.umbral; U.pieces = []; U.tries = {}; U.paid = {}; delete U.beaten.pitch; wDrain(); const n0 = WG.scg.games.length; const why = wNadirMatch('pitch');
          document.querySelector('[data-usc="sim"]').click(); const g = WG.scg.games[0], card = !!document.getElementById('wPitchOk'); if (card) document.getElementById('wPitchOk').click();
          return { why, played: WG.scg.games.length - n0, live: wPitchLive(), r: g.r, tier: g.tier, card, settled: g.r === 'win' ? U.pieces.includes('soccer') || (U.tries.pitch || 0) === 0 : (U.tries.pitch || 0) === 1 }; })()""")
        check(sm['why'] == '' and sm['played'] == 1 and not sm['live'] and sm['tier'] == 4 and sm['card'] and sm['settled'], 'Simulate plays the champion\'s match at once, shows the final, and settles it', sm)

        lb = await pg.evaluate("""(() => { wDrain(); const U = WG.umbral; U.pieces = []; U.tries = {}; delete U.beaten.pitch; LAB = true; const n0 = WG.scg.games.length; const why = wNadirMatch('pitch'); LAB = false;
          return { why, played: WG.scg.games.length - n0, settled: U.pieces.includes('soccer') || (U.tries.pitch || 0) === 1, ground: null }; })()""")
        check(lb['why'] == '' and lb['played'] == 1 and lb['settled'], 'in LAB mode (the realm bot) PLAY simulates at once', lb)
        # (a clubs' match played while the champion's is being started never takes its hexes: keep: true leaves them)
        kp = await pg.evaluate("""(() => { WU4K.next = ['gravecold']; const s = wSC.simMatch({ seed: 3, keep: true }); const left = WU4K.next; WU4K.next = null; return { left, ground: s.ground || null }; })()""")
        check(kp['left'] == ['gravecold'], 'a match kept apart (keep: true: the clubs\' matches) never takes the champion\'s hexes', kp)

        # the feat, the piece's song, the Quick start and How to play
        ft2 = await pg.evaluate("""(() => { const F = wUmbFeat('pitch'), U = WG.umbral; U.pieces = []; const s0 = wUmbBoon('soccer'); U.pieces = ['soccer']; U.well = {}; const s1 = wUmbBoon('soccer'); U.well = { soccer: 1 }; const s2 = wUmbBoon('soccer');
          const go = () => { LAB = true; RUN.pending = null; try { startMatch({ type: 'normal', tier: 3, world: { kind: 'uguard', ref: { g: 'g_sheet', i: 0 }, region: 'rime', umbral: 1 } }); } finally { LAB = false; } const s = (B && B.P && (B.P.st || {}).str) || 0; RUN.pending = null; B = null; return s; };
          const str = [go()]; U.pieces = []; str.push(go());
          const q = wUmbQuick(), row = q.steps.find(s => /Soccer, at The Rimed Pitch/.test(s.h));
          const h = document.getElementById('wHelpUmbral'); if (h) h.remove(); renderHelp(); const help = (document.getElementById('wHelpUmbPitch') || {}).textContent || '';
          return { F, s: [s0, s1, s2], str, panel: wUmbSealPanel().includes('The Frozen Whistle'), row: row ? row.t : '', help, kinds: W_UMB8J.kinds.includes('unadirsc'), kindOf: W_UMB8H.kindOf.pitch }; })()""")
        check(ft2['F'] and ft2['F']['k'] == 'margin' and ft2['F']['by'] == 2 and ft2['s'] == [0, 1, 2] and ft2['panel'] and ft2['kinds'], 'the champion\'s feat (win by two goals), and the piece sings: a guard\'s match starts with 1 Strength, or 2 won well', ft2)
        check(ft2['str'][0] == ft2['str'][1] + 2, 'held and won well, the Frozen Whistle gives your team 2 Strength against a guard', ft2['str'])
        check(all(n in ft2['row'] for n in ['Grave Cold', 'The Blind Referee', 'The Shrouded Goal', 'The Grave Turf']) and 'Ingrid Hale' in ft2['help'] and 'White-Out' in ft2['help'] and ft2['kindOf'] == 'unadirsc',
              'the Quick start\'s Umbral tab lists soccer\'s hexes, How to play has the Rimed Pitch, and the market knows its saved match', ft2)
        wd = await pg.evaluate("""(() => { const U = WG.umbral; U.ward = 1; U.wardFor = null; const a = wUmbScHexes('pitch', 1).length; U.ward = 0; const b = wUmbScHexes('pitch', 1).length; return [a, b]; })()""")
        check(wd == [0, 1], 'a Hex Ward takes the hex off the champion\'s draw', wd)

        # a finale round through the same adapter, as the realm bot drives it: no piece, no toll, the finale's own count
        fn = await pg.evaluate("""(() => { wDrain(); const U = WG.umbral; U.pieces = Object.keys(W_UMB_PIECES); U.finaleSports = ['soccer', 'baseball', 'football']; U.finale = 0; U.tries = { pitch: 2 }; U.sealed = 0; RUN.gold = 300;
          const g0 = RUN.gold, n0 = WG.scg.games.length, l0 = WLOG.length; LAB = true; let why; try { why = wUmbFinale(); } finally { LAB = false; }
          const F = W_NADIR.finale, g = WG.scg.games[0];
          return { why, engine: F.engine, piece: F.piece, toll: F.toll, played: WG.scg.games.length - n0, tier: g.tier, name: g.name, r: g.r, finale: U.finale, tf: U.tries.finale || 0,
            tolled: WLOG.slice(l0).some(l => /pay the toll/.test(l[0])) }; })()""")
        check(fn['why'] == '' and fn['engine'] == 'pitch' and fn['piece'] is None and fn['toll'] == 0 and fn['played'] == 1 and fn['tier'] == 4 and fn['name'] == 'Nadir Athletic' and not fn['tolled']
              and ((fn['r'] == 'win' and fn['finale'] == 1) or (fn['r'] == 'lose' and fn['finale'] == 0 and fn['tf'] == 1)), 'in LAB a finale round of soccer plays through the real adapter at once: Nadir Athletic, tier U, no toll, and the round is settled', fn)
        fc = await pg.evaluate("""(() => { wDrain(); const U = WG.umbral; U.finale = 0; wUmbFinaleEntry(); const F = W_NADIR.finale, hx = wUmbScHexes('finale', F.hexes); const why = W_UMB4.start.pitch(F, 'finale'); const t = document.getElementById('modalBox').textContent;
          const out = { why, card: !!document.querySelector('[data-usc]'), toll: /toll/.test(t), round: t.includes('the round is yours'), seal: t.includes('The Seal: soccer'), want: F.hexes, drawn: hx.length, named: hx.every(h => t.includes(wSC.hexes[h].n)) };
          const b = document.getElementById('wUscNo'); if (b) b.click(); return out; })()""")
        check(fc['why'] == '' and fc['card'] and not fc['toll'] and fc['round'] and fc['seal'] and fc['drawn'] == fc['want'] and fc['named'], 'the finale\'s card plays for a round of the Seal, names no toll, and draws exactly the round\'s hexes', fc)

        # ---------- the Seal's count: eleven for a new Umbral, ten for one opened before soccer's champion ----------
        sc = await pg.evaluate("""(() => { wDrain(); const U = WG.umbral, out = {}; U.finale = 0; U.finaleSports = null; U.tries = {}; U.sealed = 0;
          U.need = Object.keys(W_UMB_PIECES); U.pieces = W_UMB_TEN.slice(); out.newShort = wUmbFinale(); out.got = wUmbGot();
          // an Umbral opened after jousting's champion and before soccer's: the unlock wrote its ten on it; loaded, it keeps them
          U.need = W_UMB_TEN.slice(); const save = JSON.parse(JSON.stringify({ WG, RUN })); wStart(save); const V = WG.umbral;
          out.need = V.need.slice(); out.journal = W_JTAB_FN.umbral()[0];
          LAB = true; try { out.ten = wUmbFinale(); } finally { LAB = false; }
          out.sports = V.finaleSports; out.engine = W_NADIR.finale.engine;
          // ...mid-Seal too: the round it is on stays the round it was on
          V.finale = 1; V.finaleSports = ['baseball', 'jousting', 'football']; wStart(JSON.parse(JSON.stringify({ WG, RUN })));
          out.mid = { need: WG.umbral.need.length, entry: wUmbFinaleEntry().engine, sports: WG.umbral.finaleSports };
          // its soccer piece can still be won: it sings, and the Seal never counted it
          WG.umbral.pieces = W_UMB_TEN.concat('soccer'); WG.umbral.well = {}; out.got2 = wUmbGot(); out.boon = wUmbBoon('soccer');
          return out; })()""")
        check('10 of the eleven pieces' in sc['newShort'] and 'The Frozen Whistle' in sc['newShort'] and sc['got'] == 10, 'a new Umbral asks for all eleven: with the old ten, Hollow Aurelia names the Frozen Whistle still out', sc)
        check(sc['need'] == ['card', 'baseball', 'basketball', 'golf', 'bowling', 'curling', 'football', 'boxing', 'hockey', 'jousting'] and sc['journal'] == '10/10' and sc['ten'] == '' and 'soccer' not in (sc['sports'] or []),
              'an Umbral opened before soccer\'s champion asks for the ten it opened with: loaded with them, the Seal plays, and never picks soccer for a round', sc)
        check(sc['mid'] == {'need': 10, 'entry': 'lists', 'sports': ['baseball', 'jousting', 'football']} and sc['got2'] == 10 and sc['boon'] == 1,
              'mid-Seal it carries on with the round it was on; its soccer piece, won, sings but isn\'t counted', sc)
        os_ = await pg.evaluate("""(() => { wDrain(); const U = WG.umbral, out = {}; U.pieces = W_UMB_TEN.slice(); U.finale = 0; U.finaleSports = null; U.sealed = 0;
          const say = k => (wSay('uherald', k).text || ''); out.seal = say('seal'); out.pieces = say('pieces');
          out.panel = wUmbSealPanel(); out.out = /Frozen Whistle<\\/b> <small>still out/.test(out.panel); out.rows = (out.panel.match(/<li/g) || []).length;
          U.pieces = W_UMB_TEN.concat('soccer'); const keepEnter = wEnterMap; wEnterMap = () => {}; LAB = true; try { wUmbSeal(); } finally { LAB = false; wEnterMap = keepEnter; }
          out.forged = (WLOG.slice(-6).find(l => /The Seal is forged/.test(l[0])) || [''])[0];
          wUmbSealScene(); out.scene = /Ten pieces, from ten games/.test(document.getElementById('modalBox').textContent); const sb = document.getElementById('wUmbSealed'); if (sb) sb.click();
          U.sealed = 0; U.sealScene = 0; U.finale = 0; U.sealedYear = null; wUmbHeraldSync();
          // and one from before jousting's champion: the herald names both pieces it never needed
          U.need = W_UMB_NINE.slice(); out.nine = say('pieces'); U.need = W_UMB_TEN.slice();
          return out; })()""")
        check(os_['seal'].startswith('The Seal of the Crown. Ten pieces') and os_['pieces'].startswith('Ten.') and 'piece for soccer' in os_['pieces'] and 'before it came' in os_['pieces'] and 'Eleven' not in os_['pieces'],
              'the herald counts the ten an Umbral opened before soccer\'s champion asks for (the SEAL and the PIECES), and says the soccer piece came after', [os_['seal'], os_['pieces']])
        check(os_['nine'].startswith('Nine.') and 'jousting and soccer' in os_['nine'] and 'before they came' in os_['nine'], 'one opened before jousting\'s: the herald names both pieces that came after', os_['nine'])
        check(not os_['out'] and os_['rows'] == 10, 'the Seal panel of an Umbral opened before soccer\'s champion lists its ten, and never the whistle as still out', os_['rows'])
        check('The ten pieces lock together' in os_['forged'] and os_['scene'], 'forged with the whistle won as well, its Seal is ten pieces, in the log and the scene', os_['forged'])

        # every word of the count: the herald's GATE, the opening scene replayed, How to play, Hollow Aurelia and the Journal
        async def words():
            return await pg.evaluate("""(async () => { wDrain(); const out = {}; out.gate = wSay('uherald', 'gate').text || ''; out.aurelia = wSay('nadir_aurelia', 'pieces').text || ''; out.journal = wUmbJournal()[1];
              const keepSp = WUS.speed; WUS.speed = 60; out.opened = wUmbScene(true) !== false;
              for (let i = 0; i < 60 && document.querySelectorAll('#wUmbLines p').length < 5 + W_UMB1.speech.length; i++) await new Promise(r => setTimeout(r, 100));
              WUS.speed = keepSp;
              out.scene = (document.getElementById('wUmbLines') || {}).textContent || ''; const sk = document.getElementById('wUmbSkip'); if (sk) sk.click(); wDrain();
              const h = document.getElementById('wHelpUmbral'); if (h) h.remove(); renderHelp(); out.help = (document.getElementById('wHelpUmbral') || {}).textContent || '';
              return out; })()""")
        ten = await words()
        check('the ten' in ten['gate'] and 'eleven' not in ten['gate'].lower() and 'into ten pieces' in ten['scene'] and 'Ten champions' in ten['scene'] and 'eleven' not in ten['scene'].lower(),
              'an Umbral opened before soccer\'s champion: the GATE and the opening scene count ten', [ten['gate'], ten['scene'][-400:]])
        check('Eleven Nadir champions hold pieces, and your Seal asks for ten of them' in ten['help'] and 'With all ten (your Umbral opened before the Rimed Pitch had its champion' in ten['help'] and ten['aurelia'].startswith('Ten,') and 'into ten pieces, one for every way there was to play when it broke' in ten['journal'],
              'an Umbral opened before soccer\'s champion: How to play, Hollow Aurelia and the Journal count its ten (eleven champions, ten of them its Seal\'s)', [ten['help'][:900], ten['aurelia']])
        await pg.evaluate("(() => { WG.umbral.need = Object.keys(W_UMB_PIECES); })()")
        new = await words()
        check('the eleven' in new['gate'] and 'into eleven pieces' in new['scene'] and 'Eleven champions' in new['scene'] and 'into eleven pieces, one for every way to play' in new['help'] and 'Eleven Nadir champions hold them' in new['help'] and 'With all eleven' in new['help']
              and new['aurelia'].startswith('One for every way to play') and 'into eleven pieces, one for every way to play' in new['journal'],
              'a new Umbral: the GATE, the scene, How to play and the Journal count eleven', [new['gate'], new['help'][:400], new['journal'][:300]])

        # ---------- the redeemed champion ----------
        rd = await pg.evaluate("""(() => { const s = wStar('nadir_pitch'), p = wMakePlayer({ kind: s.kind, n: s.name, num: s.num, lvl: 6, star: s.id }, 'redeemed'), m = wPitchPlayer(p);
          const plain = wPitchPlayer(wMakePlayer({ kind: 'gorgon', lvl: 6 }, 'tavern'));
          const others = { rink: wRinkPlayer(p).ult || null, lists: wListsPlayer(p).ult || null };
          return { s: [s.name, s.kind, s.home, s.ult && s.ult.id, s.num, !!CARDS[s.sig], CARDS[s.sig].sport], ult: m.ult, plain: plain.ult || null, inStars: W_STARS.some(x => x.id === 'nadir_pitch'), others, n: Object.keys(W_UMB9).length }; })()""")
        check(rd['s'] == ['Ingrid Hale', 'gorgon', 'pitch', 'whiteoutsc', 9, True, 'soccer'] and rd['ult'] == 'whiteoutsc' and rd['plain'] is None and not rd['inStars'] and rd['others'] == {'rink': None, 'lists': None} and rd['n'] == 11,
              'redeemed after the Seal, she is a superstar with her own card, and plays for you with her own ultimate at the Pitch (a plain gorgon does not; elsewhere a gorgon)', rd)
        rp = await pg.evaluate("""(() => { const s = wStar('nadir_pitch'), p = wMakePlayer({ kind: s.kind, n: s.name, num: s.num, lvl: 6, star: s.id }, 'redeemed'); const B = { name: 'Mine', short: 'MIN', roster: __A().roster.slice(0, 13).concat([wPitchPlayer(p)]) };
          B.roster[13].pw = { att: 0, def: 0 }; B.spot = [0, 1, 2, 3, 4, 5, 6, 7, 13, 9, 10];
          wSC.start({ seed: 4, mode: 'watch', powers: true, teams: [B, __B()] }); wSC.hide(); wSC.G.song[0] = 100; const i = wSC.L.pl.findIndex(q => q.side === 0 && q.ri === 13); return (wSC.ultOpts(0).find(o => o.i === i) || {}).name || null; })()""")
        check(rp == 'The White-Out', 'in a match, her ultimate on offer is her own', rp)

        # a Hardcore journey lost in a finale round: the end screen, and no result card over it
        hc = await pg.evaluate("""(() => { wDrain(); WG.umbral.need = Object.keys(W_UMB_PIECES); const U = WG.umbral; U.pieces = Object.keys(W_UMB_PIECES); U.finaleSports = ['soccer', 'baseball', 'football']; U.finale = 0; U.sealed = 0; WG.hardcore = true; const keep = wSC.simMatch;
          wSC.simMatch = o => { const g = keep(o); g.win = 1; g.score = [0, 5]; return g; };
          try { wRunAct('ufinale'); document.querySelector('[data-usc="sim"]').click(); } finally { wSC.simMatch = keep; }
          return { screen: UI.screen, card: !!document.getElementById('wPitchOk') && !document.getElementById('modal').hidden, over: !!(RUN && RUN.over) }; })()""")
        check(hc['screen'] == 'end' and not hc['card'], 'a Hardcore journey lost in a finale round ends on the end screen, with no result card over it', hc)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('\n' + ('all ok' if not FAILS else f'{len(FAILS)} failed: ' + '; '.join(FAILS)))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
