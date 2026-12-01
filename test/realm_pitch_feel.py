# Realm pitch: the feel of soccer (issue #122, phase 13). Sound at the Pitch, only while the Pitch is on screen, Sound
# effects on and never in LAB: a thump for every pass struck and a harder one for every shot, the swish of the net for
# every goal, the whistle for each foul and offside, two blasts and the abbey bell at half time, three blasts and the
# bell at full time, the terrace's roar for a goal of yours and a groan for theirs, the end's roar. The kick-about wall
# has the kicks and the net, no whistle or terrace. The Pitch's own music (g_sheet) on the Pitch view: fight in a match,
# calm after it, not in the Umbral. Tips for soccer, the Frost Boot and playing a match, each shown once. Medals: soccer
# matches won, Frost Boots, a hat-trick, a clean sheet, a shoot-out won and a goal from a move of ten passes, from
# matches from the world only (not an exhibition, not a conceded match); a goal's log line keeps its move. How to play
# has #wHelpPitchFeel; the Quick start has a Soccer tab with its four pictures and the controls, before the pets' tab,
# and a Quick start button on the Pitch's bar. At phone width no soccer screen scrolls sideways. Asserts; exits nonzero
# on failure.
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

CLOSE_ALL = """(() => { for (let i = 0; i < 12 && !document.getElementById('modal').hidden; i++) {
  const b = document.querySelector('#modalBox [data-close], #modalBox #wPitchOk, #modalBox .btn, #modalBox button'); if (!b) break; b.click(); }
  WG.cardOffer = null; })()"""

HELP = r"""
// (the realm's tone and noise are counted, not played; the checks tick the match themselves, inside one evaluate)
window.__snd = []; tone = (f, d) => __snd.push(['tone', f, d]); noise = (d, v, fq) => __snd.push(['noise', fq, d]); SND.on = true;
window.__count = (a, k, f) => a.filter(x => x[0] === k && x[1] === f).length;
window.__run = (max) => { const dt = 1 / 30; let t = 0; for (; t < (max || 200000) && !(WSC && WSC.over); t++) {
    if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); if (wSC.subCard) wSC.subChoose(null); const so = wSC.so; if (so && so.wait) wSC.soPick(so.wait === 'kick' ? { aim: 'left' } : { dive: 'right' });
    wSC.now += dt; wSC.tick(dt); wPitchKickBeat(); } return t; };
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
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wPitchKickBeat === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.music = false")
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        await pg.evaluate(HELP)

        # ---------- sound: a whole match, watched ----------
        s = await pg.evaluate("""(() => { SET.sfx = true; let crowd = 0; const c0 = sfx.crowd; sfx.crowd = () => { crowd++; };
          W_PITCH_MODE = 'watch'; wPitchGame({ seed: 7, mode: 'watch' }); wSC.pause(false); __snd.length = 0; const ticks = __run(); wSC.pause(true);
          const G = wSC.G, a = __snd.slice(), goals = G.log.filter(e => e.k === 'goal'), fouls = G.fouls[0] + G.fouls[1], offs = G.offs[0] + G.offs[1], breaks = G.log.filter(e => e.k === 'half' || e.k === 'et').length;
          sfx.crowd = c0;
          return { view: UI.view, over: !!G.over, ticks, passes: G.passTry[0] + G.passTry[1], pass: __count(a, 'noise', 220), shots: G.shots[0] + G.shots[1], so: G.so ? 1 : 0, shot: __count(a, 'noise', 260),
            goals: goals.length, mine: goals.filter(e => e.side === 0).length, theirs: goals.filter(e => e.side === 1).length, net: __count(a, 'noise', 3200), groans: __count(a, 'noise', 480),
            whistle: __count(a, 'tone', 2900), fouls, offs, breaks, et: !!G.et || G.half >= 3, bell: __count(a, 'tone', 330), crowd }; })()""")
        check(s['view'] == 'pitch' and s['over'] and s['pass'] >= .8 * s['passes'] and s['pass'] <= s['passes'] and s['passes'] > 40, 'at the Pitch with Sound effects on: a thump for every pass struck', s)
        check(s['shot'] >= s['shots'] and s['net'] == s['goals'], 'a harder thump for every shot (and each kick of a shoot-out), the swish of the net for every goal', s)
        check(s['whistle'] == s['fouls'] + s['offs'] + 2 * (2 if s['et'] else 1) + 3 and s['bell'] == 4, 'the whistle for fouls and offsides, two blasts at half time, three at full time; the abbey bell at half time and at full time', s)
        check(s['groans'] == s['theirs'] and s['crowd'] >= s['mine'] + 1, 'the terrace roars for a goal of yours and groans at theirs, and roars at the end of a match watched', s)
        off = await pg.evaluate("""(() => { const out = {}; SET.sfx = false; wPitchGame({ seed: 8, mode: 'watch' }); wSC.pause(false); __snd.length = 0; __run(4000); out.off = __snd.length;
          SET.sfx = true; LAB = true; wPitchGame({ seed: 8, mode: 'watch' }); wSC.pause(false); __snd.length = 0; __run(4000); out.lab = __snd.length; LAB = false;
          wPitchGame({ seed: 8, mode: 'watch' }); wSC.pause(false); __snd.length = 0; __run(4000); out.on = __snd.length;
          // (off the Pitch view: a match still on the engine, and nothing heard)
          const v0 = UI.view; UI.view = 'world'; __snd.length = 0; __run(4000); wSC.onEv({ k: 'shot' }); wSC.onEv({ k: 'goal', side: 0 }); out.away = __snd.length; UI.view = v0; wSC.pause(true); SET.sfx = false; return out; })()""")
        check(off['off'] == 0 and off['lab'] == 0 and off['on'] > 0 and off['away'] == 0, 'Sound effects off, in LAB (the bots), or off the Pitch view: nothing at all', off)
        yd = await pg.evaluate("""(() => { SET.sfx = true; let crowd = 0; const c0 = sfx.crowd; sfx.crowd = () => { crowd++; }; wPitchPractice(); wSC.pause(true); __snd.length = 0;
          const yard = !!wSC.G.yard; wSC.onEv({ k: 'foul' }); wSC.onEv({ k: 'shot' }); wSC.onEv({ k: 'goal', side: 0 }); const a = __snd.slice(); sfx.crowd = c0; SET.sfx = false; WSC = null; wLeavePitch();
          return { yard, whistle: __count(a, 'tone', 2900), shot: __count(a, 'noise', 260), net: __count(a, 'noise', 3200), crowd }; })()""")
        await pg.wait_for_function("UI.view === 'world'")
        check(yd == {'yard': True, 'whistle': 0, 'shot': 1, 'net': 1, 'crowd': 0}, 'the kick-about wall: the kicks and the net, no whistle and no terrace', yd)

        # ---------- music ----------
        mu = await pg.evaluate("""(() => { const world = musicWanted()[0]; W_PITCH_MODE = 'watch'; wPitchGame({ seed: 4, mode: 'watch' }); wSC.pause(true);
          const inMatch = musicWanted().slice(); wSC.G.lich = [0, 1]; const umbral = musicWanted()[0]; delete wSC.G.lich;
          __run(); const after = musicWanted().slice(); WSC = null; wLeavePitch(); return { world, inMatch, umbral, after, theme: !!THEMES.wg_g_sheet }; })()""")
        check(mu['theme'] and mu['inMatch'][0] == 'wg_g_sheet' and mu['inMatch'][1] in ('fight', 'hype') and mu['after'] == ['wg_g_sheet', 'calm'], 'the Pitch\'s own music on the Pitch view: fight in a match, calm after it', mu)
        check(mu['world'] != 'wg_g_sheet' and mu['umbral'] != 'wg_g_sheet', 'not in the world away from the Pitch, and not in a match against the Nadir', mu)

        # ---------- tips: each shown once ----------
        t = await pg.evaluate("""(() => { const ids = ['w_pitch', 'w_fboot', 'w_pitchplay'], out = { have: ids.every(k => TIPS[k] && TIPS[k][1].length > 40) };
          for (const kind of ['elf', 'werewolf', 'gorgon', 'dwarf', 'golem']) if (wRoster().length < 6) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern'));
          for (const k of ids) { const i = TIPS_SEEN.indexOf(k); if (i >= 0) TIPS_SEEN.splice(i, 1); }
          SET.tips = true; const shown = []; const t0 = showCoach; showCoach = function () { shown.push(tipQ[0]); return t0.apply(this, arguments); };
          wPitchTips(); const b = document.getElementById('cOk'); if (b) b.click(); wPitchTips(); if (document.getElementById('cOk')) document.getElementById('cOk').click(); wPitchTips();
          showCoach = t0; SET.tips = false; out.shown = shown; out.seen = TIPS_SEEN.includes('w_pitch'); return out; })()""")
        check(t['have'] and t['shown'].count('w_pitch') == 1 and t['seen'], 'tips for soccer, the Frost Boot and playing a match; the soccer tip shows once, and not again', t)

        # ---------- medals ----------
        await pg.evaluate(CLOSE_ALL)
        mv = await pg.evaluate("""(() => { const out = { moves: [] }; for (let s = 0; s < 12 && out.moves.length < 6; s++) { const g = wSC.simMatch({ seed: 200 + s, skill: [1, 1] }); for (const e of g.goals) out.moves.push(e.move == null ? 0 : e.move); } return out; })()""")
        check(len(mv['moves']) >= 6 and all(isinstance(m, int) and m >= 0 for m in mv['moves']) and any(m > 0 for m in mv['moves']), 'a goal\'s log line keeps the move it ended (its completed passes)', mv)
        m = await pg.evaluate("""(() => { const st0 = Object.assign({}, ACHS.stats), sim0 = wSC.simMatch, d = k => (ACHS.stats[k] || 0) - (st0[k] || 0);
          // (a 3-0 win: a hat-trick, a clean sheet and a goal from a move of ten passes; then a 1-1 won in the shoot-out)
          // (the hat-trick: one of your own players, by the match's ids; a call-up's three are checked below)
          const own = g => { const ids = WG.scg.live.world.ids; return g.box[0].find(r => typeof ids[r.ri] === 'number'); }, cu = g => { const ids = WG.scg.live.world.ids; return g.box[0].find(r => ids[r.ri] == null); };
          wSC.simMatch = o => { const g = sim0(o); g.win = 0; g.score = [3, 0]; g.by = 'full'; g.box[0].forEach(x => { x.g = 0; }); own(g).g = 3; g.goals = [{ k: 'goal', side: 0, ri: 0, min: 10, move: 11 }, { k: 'goal', side: 0, ri: 0, min: 50, move: 2 }, { k: 'goal', side: 0, ri: 0, min: 80 }]; return g; };
          wScg().met = {}; const r1 = wStartPitch({ club: 'local', how: 'sim' });
          wSC.simMatch = o => { const g = sim0(o); g.win = 0; g.score = [1, 1]; g.by = 'so'; g.so = [4, 3]; g.box[0].forEach(x => { x.g = Math.min(x.g || 0, 1); }); g.goals = [{ k: 'goal', side: 0, ri: 1, min: 20, move: 3 }, { k: 'goal', side: 1, ri: 2, min: 60, move: 12 }]; return g; };
          WG.dayAbs++; wScg().met = {}; const r2 = wStartPitch({ club: 'local', how: 'sim' });
          const hat0 = d('realmScHatTricks'); let hasCu = false;
          wSC.simMatch = o => { const g = sim0(o); g.win = 0; g.score = [3, 1]; g.by = 'full'; g.box[0].forEach(x => { x.g = 0; }); const c = cu(g); hasCu = !!c; if (c) c.g = 3; g.goals = []; return g; };
          WG.dayAbs++; wScg().met = {}; const r3 = wStartPitch({ club: 'local', how: 'sim' }); wSC.simMatch = sim0;
          return { r: [r1, r2, r3], wins: d('realmPitchWins'), hat: hat0, cuHat: d('realmScHatTricks') - hat0, hasCu, clean: d('realmCleanSheets'), ten: d('realmTenPassGoals'), so: d('realmShootouts') }; })()""")
        await pg.evaluate(CLOSE_ALL)
        check(m == {'r': ['', '', ''], 'wins': 3, 'hat': 1, 'cuHat': 0, 'hasCu': True, 'clean': 1, 'ten': 1, 'so': 1}, 'wins from the world: each win, a hat-trick by one of your own (a call-up\'s three earn nothing), a clean sheet, a goal from a move of ten passes (theirs doesn\'t count) and a shoot-out won, each counted', m)
        cd = await pg.evaluate("""(() => { const st0 = Object.assign({}, ACHS.stats), keys = ['realmPitchWins', 'realmScHatTricks', 'realmCleanSheets', 'realmTenPassGoals', 'realmShootouts'];
          WG.dayAbs++; wScg().met = {}; W_PITCH_MODE = 'manage'; wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true);
          const s = wSC.summary(); s.win = 0; s.score = [0, 0]; s.text = 'conceded'; wPitchSettle(s); WSC = null; wLeavePitch();
          const ex = Object.assign({}, ACHS.stats); W_PITCH_MODE = 'watch'; wPitchGame({ seed: 9, mode: 'watch' }); wSC.pause(true); __run(); WSC = null; wLeavePitch();
          return { conceded: keys.map(k => (ex[k] || 0) - (st0[k] || 0)), exhibition: keys.map(k => (ACHS.stats[k] || 0) - (ex[k] || 0)) }; })()""")
        await pg.evaluate(CLOSE_ALL)
        check(cd == {'conceded': [0, 0, 0, 0, 0], 'exhibition': [0, 0, 0, 0, 0]}, 'a conceded match and an exhibition earn no medals', cd)
        bw = await pg.evaluate("""(() => { const g0 = ACHS.stats.realmFrostBoots || 0; WG.sccup = { week: wWeek(), field: ['me'], round: 2, games: [[], [], [{ a: 'me', b: 'local', ra: 2, rb: 1, w: 'me', end: '' }]], done: true, champ: 'me' };
          wBootWon(); return { boots: (ACHS.stats.realmFrostBoots || 0) - g0, ach: ['w_pitch', 'w_fboot', 'w_schat', 'w_scclean', 'w_scpens', 'w_tenpass'].map(id => ACH.filter(a => a.id === id).length) }; })()""")
        await pg.evaluate(CLOSE_ALL)
        check(bw == {'boots': 1, 'ach': [1, 1, 1, 1, 1, 1]}, 'winning the Frost Boot counts a medal; six soccer medals in the record book, each once', bw)

        # ---------- How to play, the Quick start ----------
        await pg.evaluate("showPage('help')")
        h = await pg.evaluate("""(() => { const f = (document.getElementById('wHelpPitchFeel') || {}).textContent || '', Q = W_QUICK.find(q => q.id === 'pitch'), tabs = [...document.querySelectorAll('#wQuick [data-wq]')].map(b => b.dataset.wq), pane = document.querySelector('#wQuick [data-wqp="pitch"]');
          const keys = pane ? [...pane.querySelectorAll('.wqkeys kbd')].map(k => k.textContent) : [];
          return { feel: ['kick', 'net', 'whistle', 'abbey bell', 'terrace', 'own music', 'Frost Boots', 'hat-trick', 'clean sheet', 'shoot-out', 'ten passes'].every(w => f.includes(w)), steps: Q && Q.steps.length,
            imgs: !!Q && Q.steps.every(s => (W_QUICK_IMG[s.img] || '').startsWith('data:image/jpeg')), tab: tabs.includes('pitch'), last: tabs[tabs.length - 1], keys, ten: /Ten sports/.test(document.getElementById('wQuick').textContent) }; })()""")
        check(h['feel'] and h['steps'] == 4 and h['imgs'] and h['tab'] and h['last'] == 'pets' and h['ten'], 'How to play explains the sounds and medals; the Quick start has a Soccer tab, four steps with their pictures, before the pets\' tab', h)
        check(all(k in h['keys'] for k in ['WASD or the arrows', 'J', 'Space', 'L', 'Shift (held)', 'E']), 'the Quick start shows soccer\'s controls', h['keys'])
        await pg.evaluate("showPage('play')")
        qb = await pg.evaluate("""(() => { W_PITCH_MODE = 'watch'; wPitchGame({ seed: 3, mode: 'watch' }); wSC.pause(true); const b = document.getElementById('wQuick_pitch'); if (!b) return { btn: false };
          b.click(); const on = (document.querySelector('#wQuick [data-wq="pitch"]') || {}).classList; const r = { btn: true, page: UI.page || null, tab: !!on && on.contains('on'), pane: !(document.querySelector('#wQuick [data-wqp="pitch"]') || { hidden: true }).hidden };
          showPage('play'); WSC = null; wLeavePitch(); return r; })()""")
        check(qb['btn'] and qb['tab'] and qb['pane'], 'the Pitch\'s bar has a Quick start button that opens How to play on the Soccer tab', qb)

        # ---------- the phone: no soccer screen scrolls sideways ----------
        await pg.set_viewport_size({'width': 390, 'height': 844})
        sw = "document.documentElement.scrollWidth <= innerWidth + 1"
        ph = {}
        ph['match'] = await pg.evaluate(f"(() => {{ W_PITCH_MODE = 'play'; wPitchGame({{ seed: 5, mode: 'play' }}); wSC.pause(true); for (let i = 0; i < 300; i++) {{ wSC.now += 1 / 30; wSC.tick(1 / 30); }} wPitchRows(true); return {sw}; }})()")
        ph['so'] = await pg.evaluate(f"(() => {{ const G = wSC.G; G.half = 3; G.clock = G.etLen - .05; G.score = [1, 1]; for (let i = 0; i < 6000 && !(wSC.so && wSC.so.wait); i++) {{ wSC.now += 1 / 30; wSC.tick(1 / 30); }} wPitchRows(true); const r = !!(wSC.so && wSC.so.wait) && {sw}; WSC = null; wLeavePitch(); return r; }})()")
        ph['tab'] = await pg.evaluate(f"(() => {{ wOpenCamp('pitch'); const r = {sw}; return r; }})()")
        await pg.evaluate(CLOSE_ALL)
        ph['card'] = await pg.evaluate(f"(() => {{ wOpenPitchCard(); const r = !document.getElementById('modal').hidden && {sw}; return r; }})()")
        await pg.evaluate(CLOSE_ALL)
        ph['boot'] = await pg.evaluate(f"(() => {{ wOpenBoot(); const r = !document.getElementById('modal').hidden && {sw}; return r; }})()")
        await pg.evaluate(CLOSE_ALL)
        ph['help'] = await pg.evaluate(f"(() => {{ showPage('help'); wQuickShow('pitch'); const r = {sw}; showPage('play'); return r; }})()")
        check(all(ph.values()), 'at phone width no soccer screen scrolls sideways: the match, the shoot-out\'s card, the Pitch tab, the match card, the Frost Boot, the Quick start', ph)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
