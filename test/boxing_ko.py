# Boxing's knockout (issue #133). A card that drops the last of them is a knockout: its points count in the round it
# lands in (the final whistle used to score that round before the card's points were added, so a first-turn
# knockout finished 0-0, a sports loss), the round is yours whatever the margin, and so is the game, even when you
# are behind on rounds. A fight that ends any other way (the last of them runs, or falls to poison on their turn) is
# decided on the judges' cards as before. The knockout card is the play of the game ("a knockout"), the season log
# says KO, and the score stays plain JSON (B is snapshotted for mid-fight saves).
# The second case sets the judges' cards by hand (behind on rounds, and behind on points in the round: an enemy that
# hits back during your turn can do that); everything else is played the ordinary way (playCard, endTurn and the
# enemy turn's steps). Asserts; exits nonzero on failure.
import asyncio, json, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL, REALM_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

# a boxing fight with no enemy perk; the enemies stunned unless asked (so only the cards move the judges' cards)
SETUP = """window.T = (hp, o = {}) => {
  newRun('ironmaw', [0, 3, 4]); RUN.path = []; beginFight({ ids: ['lb'], type: o.type || 'normal', sport: 'boxing' }); A.banner = null;
  B.sp = null; B.enemies.forEach(e => { delete e.sp; e.hp = e.max = hp; e.block = 0; if (!o.awake) e.st.stun = 1; });
  B.energy = 9; B.hand = []; B.draw = []; B.discard = [];
};
window.P = id => { const c = mkCard(id); B.hand.push(c); B.energy = 9; delete B.P.st.str; playCard(B.hand.length - 1, 0); return c; };
window.E = () => { for (const s of endTurn()) s(); };
// what the test reads after the fight: the result, the judges' cards, the play of the game, the season log's line
window.KO = () => { const S = B.sc; let plain = false; try { plain = JSON.stringify(JSON.parse(JSON.stringify(B))) === JSON.stringify(B); } catch (e) {}
  logGame(false); const g = RUN.games[RUN.games.length - 1];
  return { over: B.over, win: S.win, ko: !!S.ko, rounds: S.rounds.slice(), rd: S.rd.slice(), hl: S.hl.slice(), turn: B.turn, cd: B.cd,
    potg: S.potg ? { k: S.potg.k, id: S.potg.id, what: S.potg.what, turn: S.potg.turn } : null, score: gameScore(g), won: g.won, plain }; };"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1300, 'height': 950})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS));" + SETUP + "; 0")

        # 1. a first-turn knockout: the punch's points are in the round, the round and the game are yours
        r = await pg.evaluate("(() => { T(5); P('kob_heat'); return KO(); })()")
        check(r['over'] == 'win' and r['turn'] == 1, 'a first-turn knockout ends the fight on turn 1', r)
        check(r['win'] is True and r['won'] is True, 'a first-turn knockout is a sports win (it was 0-0, a loss)', r)
        check(r['rounds'] == [1, 0] and r['rd'][0] > 0, "the knockout punch's points count in its round, and the round is yours: 1-0", r)
        check(r['ko'], 'the score says it was a knockout', r)
        check((r['potg'] or {}).get('k') == 'ko' and r['potg'].get('id') == 'kob_heat' and r['potg'].get('what') == 'a knockout' and r['potg'].get('turn') == 1,
              'the knockout card is the play of the game, "a knockout", on its turn', r['potg'])
        check(r['score'] == 'Cards 1–0, KO', 'the season log says the cards and KO', r['score'])
        check(r['cd'] is None and r['plain'], 'the fight is plain JSON after the knockout (nothing left of the card in play)', r)

        # 2. a knockout when behind on rounds (0-2) and behind on points in the round (5 to 40): the round and the game are yours
        r = await pg.evaluate("""(() => { T(500); B.turn = 4; B.sc.rounds = [0, 2]; B.sc.rd = [5, 40];
          B.enemies[0].hp = 5; P('kob_heat'); return KO(); })()""")
        check(r['over'] == 'win' and r['rd'][0] > 5 and r['rd'][0] < r['rd'][1], "the knockout punch's points count, and the round is still theirs on points", r)
        check(r['rounds'] == [1, 2], 'a knockout wins the round it lands in, even one you were losing on points', r)
        check(r['win'] is True and r['ko'], 'a knockout wins the game outright, even behind on rounds', r)
        check(r['score'] == 'Cards 1–2, KO' and not r['hl'], 'the season log says Cards 1–2, KO (no Knockout highlight: an ordinary fight in round 4)', r)

        # 3. points decisions, unchanged: the last of them runs, or falls to poison on their turn
        r = await pg.evaluate("""(() => { T(500); B.turn = 3; B.sc.rounds = [0, 1]; B.sc.rd = [5, 0];
          const e = B.enemies[0]; e.fled = true; checkWin(); return KO(); })()""")
        check(r['over'] == 'win' and not r['ko'] and r['rounds'] == [1, 1] and r['win'] is False and r['score'] == 'Cards 1–1',
              'the last of them runs: the round goes on points (yours), the game on the cards (1-1 is no sports win), no KO', r)
        r = await pg.evaluate("""(() => { T(500); B.turn = 3; B.sc.rounds = [2, 1]; B.sc.rd = [0, 0];
          const e = B.enemies[0]; e.fled = true; checkWin(); return KO(); })()""")
        check(r['over'] == 'win' and not r['ko'] and r['rounds'] == [2, 1] and r['win'] is True, 'the last of them runs when you lead 2-1: a sports win on the cards', r)
        r = await pg.evaluate("""(() => { T(500, { awake: true }); B.turn = 3; B.sc.rounds = [0, 2]; B.sc.rd = [0, 0];
          const e = B.enemies[0]; e.hp = 3; e.st.psn = 5; E(); return KO(); })()""")
        check(r['over'] == 'win' and not r['ko'] and r['rounds'] == [0, 2] and r['win'] is False and r['score'] == 'Cards 0–2',
              'the last of them falls to poison on their turn: no knockout, the cards decide (0-2, no sports win)', r)

        # 4. the Knockout highlight: a knockout in the first two rounds of an elite fight, as before
        r = await pg.evaluate("(() => { T(5, { type: 'elite' }); P('kob_heat'); return KO(); })()")
        check(r['win'] is True and r['hl'] == ['ko'] and r['score'] == 'Cards 1–0, KO', 'a first-turn knockout in an elite fight is the Knockout highlight', r)
        r = await pg.evaluate("(() => { T(5, { type: 'elite' }); B.turn = 3; P('kob_heat'); return KO(); })()")
        check(r['win'] is True and r['hl'] == [], 'a knockout in round 3 is no highlight (the first two rounds only)', r)
        r = await pg.evaluate("SPORTS.boxing.desc")
        check('first two rounds of an elite, rival or boss fight' in r and 'three rounds' not in r and 'whatever the judges say' in r,
              "the boxing rule says what the code does: the highlight is a knockout in the first two rounds of an elite, rival or boss fight; the judges' cards aren't called cards", r)

        # 5. the knockout card's recording is kept for the replay, and the reward panel says it was a knockout
        r = await pg.evaluate("""(() => { T(5); P('kob_heat'); const g = B.sc.potg, rc = recOfPotg();
          const late = g && RP_LATE[g.k] ? RP_LATE[g.k](g) : null;
          SET.replay = false; finishFight(); const txt = ($('v-panel') || {}).innerText || '';
          // (after a reload the fight is gone and the panel is drawn from the run: B is null)
          const B0 = B; B = null; let again = ''; try { renderPanel(); again = ($('v-panel') || {}).innerText || ''; } catch (e) { again = 'threw: ' + e; } B = B0;
          return { rec: !!rc && rc.seq === g.seq && rc.pre.card.id === 'kob_heat' && rc.post.sc.rounds[0] === 1, late: late && late.t, panel: txt.slice(0, 600), again: again.slice(0, 600) }; })()""")
        check(r['rec'] and r['late'] == 'Knockout', "the knockout card's recording is kept (the round counted in the field after it) and the replay calls it a Knockout", r)
        check('Sports win' in r['panel'] and 'Knockout in round 1' in r['panel'], 'the reward panel: a sports win, a knockout in round 1', r['panel'])
        check('Knockout in round 1' in r['again'], 'the reward panel says the same when drawn again with the fight gone (after a reload)', r['again'])
        r = await pg.evaluate("""(() => { T(500); B.turn = 3; B.sc.rounds = [0, 1]; B.sc.rd = [5, 0]; B.enemies[0].fled = true; checkWin();
          SET.replay = false; finishFight(); return ($('v-panel') || {}).innerText.slice(0, 600); })()""")
        check('game lost on the cards, 1–1' in r and 'Sports win' not in r, 'the reward panel after a points loss: the game lost on the cards, 1–1', r)

        sd = await pg.evaluate('window.__sdErrs')
        check(not errs and not sd, 'no page errors', {'page': errs[:5], 'game': sd})

        # 6. the Realm's Crown record keeps the knockout too (Records shows a knockout from behind as one, not "Cards 2-3")
        rg = await b.new_page(); rg.on('pageerror', lambda e: errs.append(str(e)))
        await rg.goto(REALM_URL); await rg.wait_for_function("typeof wStart === 'function' && !!document.getElementById('bNew')")
        await rg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); localStorage.clear()")
        await rg.click('#bNew'); await rg.wait_for_selector('#wGo'); await rg.click('#wGo')
        await rg.wait_for_function("UI.view === 'world' && !!WG")
        r = await rg.evaluate("""(() => { RUN.games = RUN.games || []; RUN.games.push({ act: 0, sport: 'boxing', type: 'normal', us: 2, them: 3, opp: 'X', won: true, ko: true, turns: 3, hl: [] });
          const e = wRecordCrown(); const g = e && e.games[e.games.length - 1]; return { ko: g && g.ko, txt: g ? gameScore(unpackGame(g)) : '' }; })()""")
        check(r['ko'] == 1 and 'KO' in r['txt'], "the Realm's Crown record keeps the knockout, and Records shows it ('Cards 2–3, KO')", r)
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
