# The play of the game's recording (issue #126, phase 2; engine/replay.js): a fight won by clicking a card keeps the
# play of the game's recording in RUN.panel.replay (the same seq and card as RUN.panel.potg), and it outlasts a reload
# between the final whistle and the panel; a recording made mid-fight survives a mid-fight save and resume exactly
# (snapBattle empties every key named fx: the recording has none); a long combo stays under REC_CAP, keeping the card's
# play event and its last events; only the recordings that can still be the play of the game are kept; and LAB mode
# records nothing. Asserts; exits nonzero on failure.
import asyncio, json, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

# a fight with no enemy perk; o.hp sets the enemies' HP, o.stun stuns them
SETUP = """window.T = (sport, ids, o = {}) => {
  beginFight({ ids: ids || ['lb'], type: 'normal', sport }); A.banner = null;
  B.sp = null; B.enemies.forEach(e => { delete e.sp; if (o.hp) e.hp = e.max = o.hp; if (o.stun) e.st.stun = 1; });
  B.energy = 9; B.hand = []; B.draw = []; B.discard = [];
};
// no key named fx anywhere inside
window.NOFX = o => { let ok = true; JSON.stringify(o, (k, v) => { if (k === 'fx') ok = false; return v; }); return ok; };
0"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 1300, 'height': 950})
        pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('ironmaw', [0, 3, 4]); RUN.path = [];" + SETUP)

        # a won fight: a grand slam clicked from the hand ends it, and the scene opens the reward panel
        await pg.evaluate("""(() => { T('baseball', ['lb'], { hp: 12 }); RUN.pending = { ids: ['lb'], type: 'normal', sport: 'baseball' };
          B.sc.bases = [1, 1, 1]; const c = mkCard('kob_heat'); B.hand = [c]; B.P.st.str = 14; renderFightHUD(); selectCard(0); })()""")
        await pg.wait_for_function("!!RUN.panel && RUN.panel.t === 'reward'", timeout=10000)
        r = await pg.evaluate("[RUN.panel.potg, RUN.panel.replay, NOFX(RUN.panel.replay)]")
        g, rp = r[0] or {}, r[1] or {}
        play = next((e for e in rp.get('ev', []) if e.get('k') == 'play'), None)
        check(g.get('what') == 'a grand slam', 'the fight is won, and the play of the game is the grand slam', g)
        check(bool(rp) and rp.get('seq') == g.get('seq') and rp['pre']['card']['id'] == g.get('id') and rp['pre']['card']['uid'] == g.get('uid') and play and play.get('card') == g.get('id'),
              "the reward panel keeps the play of the game's recording: the same seq and card, with its play event", {'potg': g, 'replay': {k: rp.get(k) for k in ('seq', 'cut')}, 'ev': [e.get('k') for e in rp.get('ev', [])]})
        check(rp.get('pre', {}).get('sc', {}).get('bases') == [1, 1, 1] and [e['hp'] for e in rp.get('pre', {}).get('enemies', [])] == [12] and 'score' in [e.get('k') for e in rp.get('ev', [])],
              'it holds the field before the play (bases loaded, the enemy whole) and the score it made', rp.get('pre'))
        check(r[2], 'the recording has no key named fx', None)
        # a reload between the final whistle and the panel: a fresh page continues the run on the same panel and recording
        pg2 = await ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        await pg2.goto(GAME_URL); await pg2.wait_for_selector('#bResume'); await pg2.click('#bResume')
        await pg2.wait_for_function("!!RUN && !!RUN.panel && RUN.panel.t === 'reward'")
        r2 = await pg2.evaluate("[RUN.panel.potg, RUN.panel.replay]")
        check(r2[0] == r[0] and r2[1] == r[1], 'after a reload the reward panel has the same play of the game and recording', {'before': (r[1] or {}).get('seq'), 'after': (r2[1] or {}).get('seq')})
        await pg2.close()

        # a mid-fight save: the play of the game on turn 1, saved at the top of turn 2, resumed on a fresh page exactly
        await pg.evaluate("""(() => { RUN.panel = null; RUN.battle = null; T('hockey', ['lb'], { stun: 1 }); RUN.pending = { ids: ['lb'], type: 'normal', sport: 'hockey' };
          const c = mkCard('kob_heat'); B.hand = [c, mkCard('hold')]; B.P.st.str = 6; playCard(0, 0); playCard(0, 0);
          for (const s of endTurn()) s(); consumeFx(); renderFightHUD(); })()""")
        await pg.wait_for_function("B.turn === 2 && B.phase === 'player' && !UI.busy")
        s = await pg.evaluate("[snapBattle(), JSON.stringify(B.rec), JSON.stringify(B.sc), !!recOfPotg(), JSON.stringify(RUN.battle.rec), NOFX(B.rec), ['seq', 'last', 'pk', 'potg'].every(k => B.sc[k] != null)]")
        check(s[0] and s[3] and s[1] == s[4], 'the recording is saved with the fight, whole (snapBattle empties no part of it)', {'saved': s[0], 'has': s[3]})
        check(s[5], 'the fight\'s recordings have no key named fx', None)
        check(s[6], 'the score carries its play-of-the-game keys (seq, last, pk, potg) into the save', None)
        pg3 = await ctx.new_page(); pg3.on('pageerror', lambda e: errs.append(str(e)))
        await pg3.goto(GAME_URL); await pg3.wait_for_selector('#bResume'); await pg3.click('#bResume')
        await pg3.wait_for_function("UI.view === 'fight' && !!B && B.phase === 'player' && B.turn === 2")
        s3 = await pg3.evaluate("[JSON.stringify(B.rec), JSON.stringify(B.sc), !!recOfPotg()]")
        check(s3[0] == s[1] and s3[1] == s[2] and s3[2], 'a fresh page resumes the fight with the same recordings and the same score, every play-of-the-game key with it', {'sc': [s[2][:300], s3[1][:300]]})
        await pg3.close()

        # a long combo: one card, 40 hits on each of three enemies, stays under the cap and keeps its play and last events
        r = await pg.evaluate("""(() => { RUN.battle = null; if (!CARDS.t_combo) K('t_combo', 'Test Combo', 'any', 'atk', 0, 's', 'all', [['d', 1, 40, 'all'], ['s', 'weak', 1, 'all']]);
          T('hockey', ['skelss', 'lb', 'lb'], { hp: 500, stun: 1 }); B.P.st.str = 3; B.hand = [mkCard('t_combo')]; let n = 0; const f0 = fx; fx = ev => { n++; f0(ev); };
          try { playCard(0, 0); } finally { fx = f0; }
          const g = B.sc.potg, rc = recOfPotg();
          return { n, g, size: rc && JSON.stringify(rc).length, len: rc && rc.ev.length, cut: rc && rc.cut, first: rc && rc.ev.find(e => e.k === 'play'), last: rc && rc.ev[rc.ev.length - 1].k, cap: REC_CAP, lastFx: B.fx.length && B.fx[B.fx.length - 1].k }; })()""")
        check(r['n'] > r['cap']['ev'] and r['g'] and r['size'] and r['size'] <= r['cap']['bytes'] and r['len'] <= r['cap']['ev'] and r['cut'] > 0,
              f"a long combo ({r['n']} events) is recorded under the cap ({r['len']} events, {r['size']} bytes of {r['cap']['bytes']})", r)
        check(bool(r['first']) and r['first'].get('card') == 't_combo' and r['last'] == r['lastFx'], "the trimmed recording keeps the card's play event and its last event", r)
        # only what can still be the play of the game is kept: after ten small cards in hockey (no field goal, stone or
        # round to credit later), exactly two recordings: the combo's (the play of the game) and the last card's
        r = await pg.evaluate("""(() => { const top = String(B.sc.seq); let last = null; for (let i = 0; i < 10; i++) { B.hand = [mkCard(i % 2 ? 'check' : 'hold')]; B.energy = 9; playCard(0, 0); last = String(B.sc.seq); }
          return { keys: Object.keys(B.rec).sort(), want: [top, last].sort(), potg: String(B.sc.potg.seq) === top }; })()""")
        check(r['keys'] == r['want'] and r['potg'], 'only the recordings that can still be the play of the game are kept: the play of the game and the last card', r)
        # outside LAB nothing is left open after a card, even one whose toll ends the fight
        r = await pg.evaluate("""(() => { B.hand = [mkCard('check')]; B.energy = 9; playCard(0, 0); const a = REC === null;
          if (!CARDS.t_toll) K('t_toll', 'Test Toll', 'any', 'atk', 0, 's', 'one', [['d', 1]], { toll: 999 });
          const hp = RUN.hp; B.hand = [mkCard('t_toll')]; playCard(0, 0); const b = REC === null, over = B.over; RUN.hp = hp; return [LAB, a, b, over]; })()""")
        check(r[:3] == [False, True, True] and r[3] == 'lose', 'outside LAB no recording is left open after a card, nor after a card whose toll ends the fight', r)
        # a play event that isn't first (a foul's banner and score come before it) survives trimming, even to four events
        r = await pg.evaluate("""(() => { if (!CARDS.t_foul) K('t_foul', 'Test Foul', 'any', 'atk', 0, 's', 'all', [['d', 1, 20, 'all']], { foul: 1 });
          T('hockey', ['skelss', 'lb'], { hp: 500, stun: 1 }); B.P.st.str = 3; B.hand = [mkCard('t_foul')]; const cap = REC_CAP.ev; REC_CAP.ev = 4;
          try { playCard(0, 0); } finally { REC_CAP.ev = cap; }
          const rc = B.rec[B.sc.last.seq]; return { ev: rc.ev.map(e => e.k), cut: rc.cut }; })()""")
        check(len(r['ev']) <= 4 and 'play' in r['ev'] and r['ev'][0] != 'play' and r['cut'] > 0, "a play event that isn't the first event survives trimming", r)
        # the field as the replay draws it: each enemy's team, number, perk, intent and boss phase, as they are in the fight
        r = await pg.evaluate("""(() => { beginFight({ ids: ['skelss', 'lb'], type: 'elite', sport: 'hockey' }); A.banner = null; B.energy = 9; B.enemies[1].sp = B.enemies[1].sp || Object.keys(SPORT_PERKS)[0];
          const live = B.enemies.map(e => ({ uid: e.uid, team: e.team || null, num: e.num || 0, sp: e.sp || null, intent: e.intent || null, phase: e.phase || 0 }));
          B.hand = [mkCard('check')]; playCard(0, 0); const pre = B.rec[B.sc.last.seq].pre.enemies.map(e => ({ uid: e.uid, team: e.team, num: e.num, sp: e.sp, intent: e.intent, phase: e.phase }));
          return { live, pre }; })()""")
        check(r['pre'] == r['live'] and any(e['team'] for e in r['pre']) and any(e['sp'] for e in r['pre']), "the recording keeps what the scene draws of each enemy (team, number, perk, intent, phase)", r)
        check(not errs and not await pg.evaluate('window.__sdErrs'), 'no page errors', errs[:5])
        await ctx.close()

        # LAB mode records nothing: the same grand slam, and a whole bot run
        lab = await b.new_page(); lerrs = []; lab.on('pageerror', lambda e: lerrs.append(str(e)))
        await lab.add_init_script('window.__SD_LAB = true;')
        await lab.goto(GAME_URL); await lab.wait_for_function("typeof beginFight === 'function'")
        await lab.evaluate("LAB = true; newRun('ironmaw', [0, 3, 4]); RUN.path = [];" + SETUP)  # (as test/lab.js does)
        r = await lab.evaluate("""(() => { T('baseball', ['lb'], { hp: 500, stun: 1 }); B.sc.bases = [1, 1, 1]; B.hand = [mkCard('kob_heat')]; B.P.st.str = 14; playCard(0, 0);
          return { lab: LAB, potg: B.sc.potg && B.sc.potg.what, rec: B.rec === undefined, open: REC === null }; })()""")
        check(r['lab'] and r['potg'] == 'a grand slam' and r['rec'] and r['open'], 'in LAB mode the play of the game is still picked, but nothing is recorded', r)
        await lab.add_script_tag(path=ROOT + '/test/lab.js')
        r = await lab.evaluate("(() => { const out = LABRUN(); return { result: out.result, fights: out.fights.length, rec: !B || B.rec === undefined }; })()")
        check(r['rec'] and r['fights'] > 0, f"a bot run records nothing ({r['fights']} fights, {r['result']})", r)
        check(not lerrs, 'no page errors in LAB mode', lerrs[:5])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
