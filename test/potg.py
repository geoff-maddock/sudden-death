# The play of the game (issue #126, phase 1): in each of the ten sports, its best kind of moment, made by a card played
# the ordinary way (playCard, endTurn and the enemy turn's steps), becomes B.sc.potg: a grand slam, a touchdown, a field
# goal (scored at the end of the turn), a goal, a three, a shattered lance, a stone in the house (also at the end of
# the turn), a strike, a round won (boxing) and a hole under par (golf). A card that scores and hits hard keeps its
# score's name. The record keeps the card's id and upgrade, the player, the target and the turn as well as the name,
# a smaller moment later doesn't replace it, and it is plain JSON (B is snapshotted for mid-fight saves).
# Each play of the game is recorded too (phase 2): the field before its card and the events the card made, under the same seq.
# Enemies are stunned and given 500 HP, so nothing but the cards moves the score. Asserts; exits nonzero on failure.
import asyncio, json, sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

# a fight in a sport with no enemy perk, the enemies stunned (they skip their turn) and hard to put down
SETUP = """window.T = (sport, ids, hp) => {
  newRun('ironmaw', [0, 3, 4]); RUN.path = []; beginFight({ ids: ids || ['lb'], type: 'normal', sport }); A.banner = null;
  B.sp = null; B.enemies.forEach(e => { delete e.sp; e.hp = e.max = hp || 500; e.st.stun = 1; });
  B.energy = 9; B.hand = []; B.draw = []; B.discard = [];
};
// play a card from a fresh hand, with the player's Strength (and Dexterity) set first
window.P = (id, o = {}) => { const c = mkCard(id); if (o.up) c.up = 1; if (o.sk) c.sk = 1; B.hand.push(c); B.energy = 9;
  B.P.st.str = o.str || 0; if (!o.str) delete B.P.st.str; if (o.dex) B.P.st.dex = o.dex;
  playCard(B.hand.length - 1, o.ti == null ? 0 : o.ti); return c; };
// end the turn and run the enemy turn flat out, as the lab does
window.E = () => { for (const s of endTurn()) s(); };
window.G = () => B.sc.potg ? Object.assign({}, B.sc.potg) : null;
// the play of the game's recording (phase 2, engine/replay.js): the same card and seq, its field before, its events
window.RC = () => { const g = B.sc.potg, r = recOfPotg(); if (!g || !r) return { ok: false, g: !!g, r: !!r, keys: Object.keys(B.rec || {}) };
  const play = r.ev.find(e => e.k === 'play');
  return { ok: r.seq === g.seq && r.pre.card.id === g.id && r.pre.card.uid === g.uid && r.pre.card.up === g.up && r.pre.turn === g.turn && !!play && play.card === g.id,
    seq: [r.seq, g.seq], card: [r.pre.card.id, g.id], ev: r.ev.map(e => e.k), size: JSON.stringify(r).length, pre: r.pre }; };"""

async def rec(pg, sport):
    # the play of the game's recording is kept, and it is that card's
    r = await pg.evaluate("RC()")
    check(r['ok'], f'{sport}: the play of the game is recorded: the same card and seq, its turn and its play event', {k: r.get(k) for k in ('seq', 'card', 'ev', 'g', 'r', 'keys')})
    return r

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1300, 'height': 950})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS));" + SETUP + "; 0")

        # baseball: a grand slam, by an upgraded card on the second enemy; then a single run doesn't replace it
        r = await pg.evaluate("""(() => { T('baseball', ['skelss', 'lb']); B.sc.bases = [1, 1, 1];
          const c = P('kob_heat', { up: 1, str: 14, ti: 1 }); const g = G();
          B.sc.bases = [0, 0, 1]; P('kob_heat', { ti: 0 }); const after = G();
          let plain = false; try { plain = JSON.stringify(JSON.parse(JSON.stringify(B.sc))) === JSON.stringify(B.sc); } catch (e) {}
          return { g, after, us: B.sc.us, want: { id: 'kob_heat', up: 1, card: cardDef(c).n, who: ownerOf(c), tgt: B.enemies[1].uid, tn: B.enemies[1].n, turn: B.turn }, plain }; })()""")
        g, w = r['g'] or {}, r['want']
        check(g.get('k') == 'run' and g.get('n') == 4 and g.get('what') == 'a grand slam' and g.get('sport') == 'baseball', 'baseball: a grand slam is the play of the game', g)
        check(all(g.get(k) == w[k] for k in w), "the play keeps the card's id and upgrade, its name, the player, the target and the turn", {'got': g, 'want': w})
        check(r['us'] >= 5 and (r['after'] or {}).get('what') == 'a grand slam', 'a single run later in the game does not replace the grand slam', r['after'])
        check(r['plain'], 'the score, with the play of the game, is plain JSON', None)
        r = await rec(pg, 'baseball')
        pre = r.get('pre') or {}
        check(pre.get('sc', {}).get('bases') == [1, 1, 1] and pre.get('sc', {}).get('us') == 0 and pre.get('tgt') == w['tgt'] and [e['hp'] for e in pre.get('enemies', [])] == [500, 500] and 'score' in r.get('ev', []),
              'the recording holds the field before the grand slam (bases loaded, 0 runs, both enemies whole, its target) and the score it made', {'pre': pre, 'ev': r.get('ev')})

        # football: a touchdown
        g = await pg.evaluate("(() => { T('football'); B.yards = 90; P('kob_heat', { str: 5 }); return G(); })()")
        check((g or {}).get('k') == 'touchdown' and g.get('what') == 'a touchdown' and g.get('id') == 'kob_heat', 'football: a touchdown is the play of the game', g)
        await rec(pg, 'football (touchdown)')
        # football: a field goal, kicked at the end of the turn, credited to the card that took the ball past 60 yards
        r = await pg.evaluate("""(() => { T('football'); B.yards = 50; P('hold'); P('kob_heat', { str: 2 }); const y = B.yards; E();
          return { g: G(), y, fg: B.sc.us, turn: B.turn }; })()""")
        g = r['g'] or {}
        check(r['y'] >= 60 and r['fg'] == 3, 'football: the ball is past 60 yards and the field goal is kicked at the end of the turn', r)
        check(g.get('k') == 'field goal' and g.get('what') == 'a field goal' and g.get('id') == 'kob_heat' and g.get('turn') == 1, 'football: a field goal is the play of the game, credited to the card that got it in range, on its turn', r)
        await rec(pg, 'football (field goal)')

        # hockey: a goal, from a hit of 15+ (the card keeps the goal's name)
        g = await pg.evaluate("(() => { T('hockey'); const c = P('kob_heat', { str: 12 }); return G(); })()")
        check((g or {}).get('k') == 'goal' and g.get('what') == 'a goal' and g.get('v', 0) >= 0.25 * 15, 'hockey: a goal is the play of the game, even from a 15+ hit, weighed as the bigger of the two', g)
        await rec(pg, 'hockey')
        # basketball: a three
        g = await pg.evaluate("(() => { T('basketball'); P('kob_heat', { sk: 1, str: 3 }); return G(); })()")
        check((g or {}).get('k') == 'basket' and g.get('n') == 3 and g.get('what') == 'a three from downtown', 'basketball: a three is the play of the game', g)
        await rec(pg, 'basketball')
        # jousting: a shattered lance (the tilt doubles the first Attack, so it is a big hit too)
        g = await pg.evaluate("(() => { T('jousting'); P('kob_heat', { str: 3 }); return G(); })()")
        check((g or {}).get('k') == 'lance' and g.get('what') == 'a shattered lance', 'jousting: a shattered lance is the play of the game', g)
        await rec(pg, 'jousting')
        # curling: a stone in the house at the end of the turn, credited to the card that gave the most Block
        r = await pg.evaluate("""(() => { T('curling'); P('gob_smoke', { dex: 10 }); P('hold', { dex: 10 }); const blk = B.P.block; E();
          return { g: G(), blk, stones: B.sc.stones }; })()""")
        g = r['g'] or {}
        check(r['stones'] == 1, 'curling: 12+ Block at the end of the turn puts a stone in the house', r)
        check(g.get('k') == 'stone' and g.get('what') == 'a stone in the house' and g.get('id') == 'gob_smoke' and g.get('turn') == 1, 'curling: the stone is the play of the game, credited to the card that gave the most Block', r)
        await rec(pg, 'curling')
        # bowling: a strike
        g = await pg.evaluate("(() => { T('bowling', ['lb'], 5); B.nStart = 1; P('wlf_pack'); return G(); })()")
        check((g or {}).get('k') == 'strike' and g.get('what') == 'a strike' and g.get('id') == 'wlf_pack', 'bowling: a strike is the play of the game', g)
        await rec(pg, 'bowling')
        # boxing: a round won (here by 15+: they're rocked), credited to the card that scored the most in it
        r = await pg.evaluate("""(() => { T('boxing'); P('check'); P('kob_heat', { str: 6 }); const rd = B.sc.rd.slice(); E();
          return { g: G(), rd, rounds: B.sc.rounds.slice() }; })()""")
        g = r['g'] or {}
        check(r['rounds'] == [1, 0], 'boxing: the round goes to you', r)
        check(g.get('k') == 'round' and g.get('n') == r['rd'][0] - r['rd'][1] and g.get('what') == 'a round won, and they’re rocked' and g.get('id') == 'kob_heat' and g.get('turn') == 1, 'boxing: the round is the play of the game, credited to its best punch, on its turn, worded as players see it (a 15+ round rocks them)', r)
        await rec(pg, 'boxing')
        # golf: a long drive, then the hole sunk with the next card, both on turn 1 (par 2 against one enemy; the drive is a free
        # stroke, so the game counts 0 strokes): an eagle, as it has always been, with its highlight and the Eagle bonus gold
        r = await pg.evaluate("(() => { T('golf', ['lb'], 200); const par = parFor(); P('kob_heat', { str: 12 }); B.enemies[0].hp = 5; P('kob_heat', { str: 12 }); return { g: G(), par, free: B.sc.free, over: B.over, win: B.sc.win, hl: B.sc.hl.slice(), bonus: combatRewards().golf }; })()")
        g = r['g'] or {}
        check(r['over'] == 'win' and r['win'] and r['par'] == 2 and r['free'] == 1, 'golf: the hole is won on turn 1, after a long drive', r)
        check(g.get('k') == 'hole' and g.get('what') == 'an eagle' and g.get('n') == 2 and g.get('id') == 'kob_heat', 'golf: an eagle is the play of the game', r)
        check(r['hl'] == ['eagle'] and r['bonus'] == 'Eagle! 30 bonus gold', 'golf: the Eagle highlight and the Eagle bonus gold agree with it', r)
        await rec(pg, 'golf')
        # golf: two Mulligans then a hole in one (the game counts -1 strokes): still worded "an eagle", never "3 under par";
        # the highlight and the count are the game's own, and the season log shows the count as 0
        r = await pg.evaluate("(() => { T('golf', ['lb'], 20); P('ply_mulligan'); P('ply_mulligan'); const free = B.sc.free; P('kob_heat', { str: 12 }); logGame(); const lg = RUN.games[RUN.games.length - 1]; return { g: G(), free, win: B.sc.win, hl: B.sc.hl.slice(), strokes: lg.strokes, score: gameScore(lg) }; })()")
        g = r['g'] or {}
        check(r['free'] == 2 and r['win'] and g.get('k') == 'hole' and g.get('what') == 'an eagle' and g.get('n') == 3, 'golf: with two Mulligans, a hole in one on par 2 reads "an eagle" (weighed as 3 under)', r)
        check(r['hl'] == ['eagle'] and r['strokes'] == -1 and r['score'] == '0 strokes, par 2', 'golf: the Eagle highlight and the log\'s count are the game\'s own; the log shows "0 strokes, par 2"', r)
        check(await pg.evaluate("[potgTxt('hole', 2), potgTxt('hole', 3), potgTxt('hole', 5)]") == ['an eagle'] * 3, 'golf: two or more under par is worded "an eagle"', None)
        check(await pg.evaluate("[potgTxt('hole', 0), potgTxt('round', 4), potgTxt('round', 9)]") == ['a hole at par', 'a close round won', 'a round won clearly'], 'the words: a hole at par, a close round won, a round won clearly', await pg.evaluate("[potgTxt('hole', 0), potgTxt('round', 4), potgTxt('round', 9)]"))
        # curling: a stone with no Block card this turn (swept in by the cards left in hand) is credited to no card, not the last one played
        r = await pg.evaluate("""(() => { T('curling'); P('check'); for (let i = 0; i < 6; i++) B.hand.push(mkCard('check')); E();
          return { g: G(), stones: B.sc.stones, rec: !!recOfPotg() }; })()""")
        g = r['g'] or {}
        check(r['stones'] == 1 and g.get('k') == 'stone' and g.get('card') is None and g.get('id') is None and g.get('what') == 'a stone in the house, swept in' and g.get('turn') == 1,
              'curling: a stone with no Block card this turn is credited to no card ("swept in")', r)
        check(r['rec'], 'curling: the swept-in stone has its own recording of the moment, with no card', r)
        # the other side's scoring is never the play of the game
        r = await pg.evaluate("""(() => { T('hockey'); B.enemies.forEach(e => { delete e.st.stun; e.intent = Object.keys(ENEMIES[e.id].moves).find(k => ENEMIES[e.id].moves[k].ops.some(o => o[0] === 'a')); });
          RUN.hp = RUN.maxhp = 400; P('hold'); B.P.block = 0; E(); return { them: B.sc.them, g: G() }; })()""")
        check(r['them'] > 0 and r['g'] is None, 'enemy scoring is never credited as the play of the game', r)
        # soccer: a goal after passes
        g = await pg.evaluate("(() => { T('soccer'); B.sc.passes = 3; P('kob_heat', { str: 2 }); return G(); })()")
        check((g or {}).get('k') == 'goal' and g.get('what') == 'a goal' and g.get('sport') == 'soccer', 'soccer: a goal is the play of the game', g)
        await rec(pg, 'soccer')

        sd = await pg.evaluate('window.__sdErrs')
        check(not errs and not sd, 'no page errors', {'page': errs[:5], 'game': sd})
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
