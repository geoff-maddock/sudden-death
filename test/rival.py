# The run's rival club (issue #127).
# Phase 1: every run is given one rival club, one of the eight and never your own, drawn from the run's seed (so a
# daily gives everyone the same rival). Each act's rival room fields that club: the act's elite in the club's colours
# and under its name, with its captain's line in the log and said once the banner is down. The map legend, the rival
# room's label and the run bar name the club. A run saved before the rival club (no RUN.rival) still loads, at the map
# and mid-fight, and is given one.
# Phase 2: the memory and the words. Three rivalry games played through (a baseball win, a soccer loss on the
# scoreboard, a first-round boxing knockout): each is recorded in RUN.rival.games (act, sport, score, who won the game,
# the player of the game by name, the card that did the most harm); the next game's banner and captain's line say what
# happened, with the record's true names and numbers; the series is counted on the reward panel and in the season log,
# also after a reload mid-run; the words for every other kind of result (draws, golf, bowling, boxing on the cards, a
# score after the whistle); an old rival with no games; the bots record each rivalry game too.
# The Realm, which starts Sudden Death matches with type 'rival' and has no acts, gives none and reads none: a trap on
# RUN.rival counts every read through a whole Realm rival match, and its games carry no series.
# Rooms are entered the ordinary way (enterNode on each act's map); a game's result is set on the scoreboard before the
# last card, which is played. Asserts; exits nonzero on failure.
# Screenshots (looked at, not asserted): /tmp/rival-map.png (the map legend and run bar), /tmp/rival-banner.png (a
# rematch's banner), /tmp/rival-say.png (the captain's line), /tmp/rival-panel.png (the series on the reward panel).
import asyncio, json, sys, subprocess, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.dirname(__file__))
from paths import GAME_URL, REALM_URL, GAME_BUILD, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

# each act's rival room, entered from the map as a player would: who it fields and how
ACTS = """((seed, club) => {
  if (club === 'free') newRun('free', [0, 1, 2], genDraftClass(), 'icepack', seed); else newRun(club, [0, 1, 2], undefined, undefined, seed); RUN.path = []; const rv = RUN.rival && RUN.rival.club, out = { rv, acts: [] };
  for (let a = 0; a < 3; a++) {
    RUN.act = a; RUN.map = genMap(a); RUN.pos = null; B = null;
    const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival');
    if (!n) { out.acts.push(null); continue; }
    enterNode(n.k);
    const e0 = B.enemies[0], say = A.ent[e0.uid] && A.ent[e0.uid].say;
    out.acts.push({ type: B.type, ids: RUN.pending.ids, elite: ENCOUNTERS[a].elite.some(x => x.join() === RUN.pending.ids.join()),
      teams: B.enemies.map(e => e.team && e.team.short), cols: B.enemies.map(e => e.team && e.team.color), names: B.enemies.map(e => e.n),
      log: B.log.map(l => l.t), say: say ? say.text : null, plain: JSON.stringify(JSON.parse(JSON.stringify(B))) === JSON.stringify(B) });
    B.over = 'win'; RUN.pending = null; RUN.battle = null;
  }
  return out;
})"""

# a rivalry game played through: the act's rival room entered from the map in that sport, the score set before the
# last card, a small card then a big one from Horn (Gore, with Strength), then the reward panel
GAME = """// (stand-ins only where the build has none of the words: a build from before them fails these asserts, not the check)
for (const [k, f] of [['rivalLine', () => null], ['rivalLast', () => null], ['rivalBanner', () => ({ t: '', sub: '' })], ['rivalSeries', () => null]]) if (typeof window[k] !== 'function') window[k] = f;
window.RG = (act, sport, us, them) => {
  RUN.act = act; RUN.map = genMap(act); RUN.pos = null; RUN.panel = null; B = null;
  const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'); n.sport = sport; delete n.stakes; enterNode(n.k);
  const pre = { banner: A.banner && { t: A.banner.t, sub: A.banner.sub }, say: A.ent[B.enemies[0].uid].say && A.ent[B.enemies[0].uid].say.text, log: B.log.map(l => l.t).find(t => /captain of the/.test(t)), perk: B.sp ? ' · ' + SPORT_PERKS[B.sp].n : '', why: B.rvWhy || null };
  B.sp = null; B.enemies.forEach(e => { delete e.sp; e.hp = e.max = 40; e.block = 0; e.st = { stun: 1 }; });
  B.sc.us = us; B.sc.them = them; B.energy = 9; B.hand = [];
  const small = mkCard('check'), big = mkCard('min_gore'); B.hand.push(small); playCard(0, 0);
  if (sport !== 'boxing') { B.sc.us = us; B.sc.them = them; }
  B.enemies.forEach((e, i) => { if (i) { e.hp = 0; e.dead = true; } });
  B.hand.push(big); B.energy = 9; B.P.st.str = 80; playCard(B.hand.length - 1, 0); delete B.P.st.str;
  const over = B.over, gold0 = RUN.gold; consumeFx(); finishFight();
  const g = RUN.games[RUN.games.length - 1];
  return { pre, over, g: { us: g.us, them: g.them, won: g.won, mvp: g.mvp, ko: g.ko, turns: g.turns, rv: g.rv, sport: g.sport, act: g.act }, big: big.id,
    mem: (RUN.rival.games || []).slice(-1)[0] || null, n: (RUN.rival.games || []).length, panel: (document.querySelector('#v-panel .series') || {}).textContent || null,
    names: RUN.party.map(p => p.n), line: rivalLine(), gold: RUN.gold - gold0, pennants: RUN.relics.filter(x => x === 'pennant').length, prize: RUN.rival.prize || null,
    prizeLine: (document.querySelector('#v-panel .seriesprize') || {}).textContent || null };
};"""

async def phase2(pg, CLUB_IDS):
    await pg.evaluate("SET.replay = false; localStorage.clear(); newRun('ironmaw', [0, 1, 2], undefined, undefined, 12345); RUN.path = [];" + GAME + "; 0")
    C = await pg.evaluate("(c => ({ id: RUN.rival.club, name: c.name, word: c.name.split(' ')[0], cap: c.roster[0][0] }))(CLUBS[RUN.rival.club])")
    W = C['word']; HORN = 'Horn'; GORE = await pg.evaluate("CARDS.min_gore.n")
    # ---------- game 1: a baseball win ----------
    a = await pg.evaluate("RG(0, 'baseball', 3, 1)")
    first = f'First meeting. {W} will remember this one.'
    check(a['pre']['banner'] and a['pre']['banner']['t'] == f"Rivalry game: {C['name']}" + a['pre']['perk'] and 'First meeting' in a['pre']['banner']['sub'], 'game 1: the banner says a first meeting', a['pre'])
    check(a['pre']['say'] == first and a['pre']['log'] == f'{C["cap"]}, captain of the {C["name"]}: "{first}"', 'game 1: the captain\'s line, said and in the log', a['pre'])
    g, m = a['g'], a['mem'] or {}
    check(a['over'] == 'win' and g['won'] and g['rv'] == C['id'] and a['n'] == 1, 'game 1: a sports win, logged with the club, and recorded', [a['over'], g, a['n']])
    check(m == {'act': 0, 'sport': 'baseball', 'us': g['us'], 'them': g['them'], 'won': 1, 'mvp': HORN, 'card': {'id': 'min_gore', 'up': 0, 'dmg': m.get('card', {}).get('dmg')}} and (m.get('card') or {}).get('dmg', 0) >= 30 and g['mvp'] == 'minotaur',
          'game 1: the record has the act, sport, score, the win, the player of the game (Horn, who did the damage) and the card that did the most harm (Gore)', m)
    check(a['panel'] == f'Series 1–0 against {W}.', 'game 1: the reward panel counts the series', a['panel'])
    line1 = f"Last time you beat us {g['us']}–{g['them']} on the diamond. {HORN} had a big game, and {GORE} hurt us most. Not again."
    check(a['line'] == line1, 'after game 1 the captain\'s line is the win, with its true score, player and card', [a['line'], line1])
    # ---------- game 2: a soccer loss on the scoreboard (the fight won) ----------
    b = await pg.evaluate("RG(1, 'soccer', 0, 2)")
    check(b['pre']['banner'] and b['pre']['banner']['t'] == f"Rematch: {C['name']}" + b['pre']['perk'] and b['pre']['banner']['sub'] == f"Series 1–0 against {W}. Last time you won {g['us']}–{g['them']} at baseball.", 'game 2: the banner is a rematch, with the series and the last game', b['pre']['banner'])
    check(b['pre']['say'] == line1 + (' ' + b['pre']['why'] if b['pre']['why'] else '') and b['pre']['log'] == f'{C["cap"]}, captain of the {C["name"]}: "{line1}"', 'game 2: the captain says what happened last time', b['pre'])
    g2, m2 = b['g'], b['mem'] or {}
    check(b['over'] == 'win' and not g2['won'] and m2.get('won') == 0 and m2.get('us') == 0 and m2.get('them') == 2 and m2.get('sport') == 'soccer' and m2.get('act') == 1 and b['n'] == 2, 'game 2: the fight won but the game lost 0–2, and recorded as a loss', [g2, m2])
    check(b['panel'] == f'Series 1–1 against {W}.', 'game 2: the panel counts it against you', b['panel'])
    line2 = "We won the game last time, 2–0 on the pitch. Your scoreboard still says so."
    check(b['line'] == line2, 'after game 2 the line is their win, 2–0, with no player or card of yours', b['line'])
    # ---------- a reload mid-run, on the reward panel ----------
    await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
    await pg.evaluate("SET.replay = false;" + GAME + "; 0")
    r = await pg.evaluate("""(() => { TIPS_SEEN.push(...Object.keys(TIPS)); SET.replay = false; resumeRun(loadRun());
      const panel = (document.querySelector('#v-panel .series') || {}).textContent || null; document.getElementById('bSeason').click();
      const box = document.getElementById('modalBox'), rows = [...box.querySelectorAll('table.season tbody tr')].map(tr => tr.children[2].querySelector('small').textContent);
      const head = (box.querySelector('.deckbar .series') || {}).textContent || null; document.querySelectorAll('#modalBox [data-close]').forEach(b => b.click());
      return { n: (RUN.rival.games || []).length, panel, rows, head, line: rivalLine() }; })()""")
    check(r['n'] == 2 and r['panel'] == f'Series 1–1 against {W}.' and r['line'] == line2, 'after a reload mid-run the memory, the panel and the line are the same', r)
    check(r['head'] == f'Series 1–1 against {W}' and r['rows'][-2:] == ['Rivalry, series 1–0', 'Rivalry, series 1–1'], 'the season log shows the series, and each rivalry game the count after it', [r['head'], r['rows']])
    # ---------- game 3: a boxing knockout in round 1 ----------
    c = await pg.evaluate("RG(2, 'boxing', 0, 0)")
    check((c['pre']['banner'] or {}).get('sub') == f"Series 1–1 against {W}. Last time they won 2–0 at soccer." and c['pre']['say'] == line2 + (' ' + c['pre']['why'] if c['pre']['why'] else '') and not c['pre']['why'], 'game 3: the banner and the captain speak to the soccer loss', c['pre'])
    g3, m3 = c['g'], c['mem'] or {}
    check(g3['ko'] and m3.get('ko') == 1 and m3.get('rd') == 1 and m3.get('won') == 1 and m3.get('sport') == 'boxing' and m3.get('mvp') == HORN and (m3.get('card') or {}).get('id') == 'min_gore' and c['n'] == 3, 'game 3: a first-round knockout, recorded as one', [g3, m3])
    check(c['panel'] == f'Series won 2–1 against {W}.', 'game 3: the panel says the series is won, 2–1', c['panel'])
    line3 = f"Last time you beat us with a knockout in round 1. {HORN} had a big game, and {GORE} hurt us most. Not again."
    check(c['line'] == line3, 'after game 3 the line is the knockout', c['line'])
    await pg.screenshot(path='/tmp/rival-panel.png')
    # the screenshots of a rematch: the banner, then the captain's line once it is down
    await pg.evaluate("RUN.act = 2; RUN.map = genMap(2); RUN.pos = null; RUN.panel = null; B = null; const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'); enterNode(n.k); window.__t0 = A.t;")
    await pg.wait_for_function("A.t - __t0 > .7"); await pg.screenshot(path='/tmp/rival-banner.png')
    await pg.wait_for_function("A.t - __t0 > 2.8"); await pg.screenshot(path='/tmp/rival-say.png')
    print('screenshots: /tmp/rival-banner.png, /tmp/rival-say.png, /tmp/rival-panel.png')
    # ---------- the words for every other kind of last game ----------
    w = await pg.evaluate("""(() => { const say = m => { RUN.rival.games = [m]; return rivalLine(); }, last = m => { RUN.rival.games = [m]; return rivalLast(m); };
      return [
        say({ act: 0, sport: 'hockey', us: 2, them: 2, won: 0 }), say({ act: 0, sport: 'boxing', us: 1, them: 3, won: 0 }), say({ act: 0, sport: 'boxing', us: 3, them: 1, won: 1, mvp: 'Vexa' }),
        say({ act: 0, sport: 'golf', us: 0, them: 0, won: 1, strokes: 3, par: 4, card: { id: 'check', up: 1, dmg: 9 } }), say({ act: 0, sport: 'golf', us: 0, them: 0, won: 0, strokes: 7, par: 4 }),
        say({ act: 0, sport: 'bowling', us: 0, them: 0, won: 1, strike: 1 }), say({ act: 0, sport: 'bowling', us: 0, them: 0, won: 0, strike: 0 }),
        say({ act: 0, sport: 'hockey', us: 2, them: 1, won: 0 }), last({ act: 0, sport: 'hockey', us: 2, them: 1, won: 0 }), last({ act: 0, sport: 'curling', us: 1, them: 1, won: 0 }) ]; })()""")
    want = ["It finished 2–2 on the ice last time. A draw is no win for you.", "We won on the cards last time, 3–1. Your scoreboard still says so.",
            "Last time you beat us on the cards, 3–1. Vexa had a big game. Not again.",
            "Last time you beat us on the links, 3 strokes on a par 4. Body Check+ hurt us most. Not again.", "We won the game last time: 7 strokes from you on a par 4. Your scoreboard still says so.",
            "Last time you beat us on the lanes with a strike. Not again.", "We won the game last time: no strike from you on the lanes. Your scoreboard still says so.",
            "Your last score came after the whistle last time, so the game was ours. We remember.", "they won at hockey: your last score came after the whistle", "a 1–1 draw at curling"]
    bodyCheck = await pg.evaluate("CARDS.check.n")
    want[3] = want[3].replace('Body Check', bodyCheck)
    for got, exp in zip(w, want): check(got == exp, f'the words: "{exp}"', got)
    # ---------- an old rival with no games kept, and a bot run records its rivalry games ----------
    o = await pg.evaluate("""(() => { newRun('frostfang', [0, 1, 2], undefined, undefined, 2024); RUN.path = []; delete RUN.rival.games; const l = rivalLine(); const b = rivalBanner();
      B = null; const r = RG(0, 'hockey', 0, 0); return { l, b: b.t, n: (RUN.rival.games || []).length, pre: r.pre.say }; })()""")
    check((o['l'] or '').startswith('First meeting') and (o['b'] or '').startswith('Rivalry game') and o['n'] == 1, 'a rival with no games list still speaks (a first meeting) and records its first game', o)

# phase 3: the series prize, paid once on the third game, and the rival's adjustment
async def phase3(pg):
    await pg.evaluate("SET.replay = false;" + GAME + "; 0")
    G = await pg.evaluate("typeof RIVAL_SERIES !== 'undefined' ? RIVAL_SERIES.gold : 60")
    for res, want in [('WWW', 'sweep'), ('WLW', 'win'), ('LWL', 'lost'), ('LLL', 'lost')]:
        await pg.evaluate("localStorage.clear(); B = null; newRun('cragspire', [0, 1, 2], undefined, undefined, 4040); RUN.path = []; 0")
        out = []
        for a, r in enumerate(res):
            out.append(await pg.evaluate("RG(%d, 'soccer', %s)" % (a, '2, 0' if r == 'W' else '0, 2')))
        last = out[-1]
        check([o['g']['won'] for o in out] == [r == 'W' for r in res] and last['prize'] == want, f'series {res}: settled as "{want}" on the third game', [[o['g']['won'] for o in out], last['prize']])
        paid = [(o['gold'], o['pennants']) for o in out]
        if want == 'sweep':
            check(paid == [(0, 0), (0, 0), (0, 1)] and 'Series Pennant is yours' in (last['prizeLine'] or ''), 'a sweep pays the Series Pennant once, on the third panel, and says so', [paid, last['prizeLine']])
        elif want == 'win':
            check(paid == [(0, 0), (0, 0), (G, 0)] and f'Series won 2–1: {G} gold' in (last['prizeLine'] or ''), f'2-1 pays {G} gold once, on the third panel, and says so', [paid, last['prizeLine']])
        else:
            check(all(x == (0, 0) for x in paid) and last['prizeLine'] is None, f'{res.count("W")}-{res.count("L")} pays nothing', [paid, last['prizeLine']])
        if want != 'lost':
            g0 = await pg.evaluate("({ gold: RUN.gold, p: RUN.relics.filter(x => x === 'pennant').length })")
            await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
            await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.replay = false;" + GAME + "; 0")
            g1 = await pg.evaluate("(() => { resumeRun(loadRun()); if (typeof rivalPrize === 'function') rivalPrize(RUN.rival.games[2]); return { gold: RUN.gold, p: RUN.relics.filter(x => x === 'pennant').length, panel: (document.querySelector('#v-panel .seriesprize') || {}).textContent || null }; })()")
            check(g1['gold'] == g0['gold'] and g1['p'] == g0['p'] and g1['panel'], f'a reload on the third panel ({want}) shows the prize and pays nothing more', [g0, g1])
    # the pennant: a score ahead where the sport keeps score, nothing in golf; never offered as a trophy
    pn = await pg.evaluate("""(() => { const at = sp => { newRun('ironmaw', [0, 1, 2]); RUN.path = []; if (RELICS.pennant) RUN.relics.push('pennant'); beginFight({ ids: ['lb'], type: 'normal', sport: sp }); return B.sc.us; };
      const o = { hockey: at('hockey'), football: at('football'), basketball: at('basketball'), golf: at('golf') }; newRun('ironmaw', [0, 1, 2]); o.pool = relicPool().includes('pennant'); o.shop = makeShop().relics.some(r => r.id === 'pennant'); return o; })()""")
    check(pn == {'hockey': 1, 'football': 3, 'basketball': 2, 'golf': 0, 'pool': False, 'shop': False}, 'the Series Pennant opens a game a score ahead (none in golf), and is never offered', pn)
    # (review 3) and it is said: the opening banner, last so nothing covers it, with a perk named when there is one
    pb = await pg.evaluate("""(() => { const at = (sp, odds) => { PERK_ODDS.normal = [odds, odds, odds]; newRun('ironmaw', [0, 1, 2]); RUN.path = []; if (RELICS.pennant) RUN.relics.push('pennant');
        beginFight({ ids: ['lb'], type: 'normal', sport: sp }); return { t: A.banner && A.banner.t, sub: A.banner && A.banner.sub, sp: B.sp || null, us: B.sc.us, them: B.sc.them }; };
      const o = { hockey: at('hockey', 0), football: at('football', 0), perk: at('hockey', 1), golf: at('golf', 0) }; PERK_ODDS.normal = [.12, .2, .26]; return o; })()""")
    check(pb['hockey']['t'] == 'Series Pennant: you start 1 up' and pb['hockey']['sub'] == 'A trophy for sweeping your rival: 1–0 before the first card.'
          and pb['football']['t'] == 'Series Pennant: you start 3 up', 'the Series Pennant says so at the start: "you start 1 up" (3 in football)', pb)
    check(pb['perk']['t'] == 'Series Pennant: you start 1 up' and pb['perk']['sp'] and (': ' + (await pg.evaluate("SPORT_PERKS[%s] ? SPORT_PERKS[%s].n : ''" % (json.dumps(pb['perk']['sp']), json.dumps(pb['perk']['sp']))))) in pb['perk']['sub'],
          'with a sport perk drawn too, the pennant banner still shows and names the perk', pb['perk'])
    check(not (pb['golf']['t'] or '').startswith('Series Pennant'), 'in golf (no score kept) the pennant says nothing', pb['golf'])
    # ---------- they adjust: the perk that answers the last game, and the words ----------
    ADJ = """((m, sport, key) => { PERK_ODDS.rival = [1, 1, 1]; B = null;
      if (key) newDailyRun(key); else newRun('ironmaw', [0, 1, 2], undefined, undefined, 8080); RUN.path = []; RUN.rival.games = m ? [m] : []; RUN.act = 1; RUN.map = genMap(1); RUN.pos = null;
      const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'); n.sport = sport; enterNode(n.k);
      const e = B.enemies.find(e => e.sp), say = A.ent[B.enemies[0].uid].say;
      return { sp: B.sp, why: B.rvWhy || null, who: e && e.n, say: say && say.text, log: B.log.map(l => l.t).filter(t => B.rvWhy && t.includes(B.rvWhy)).length, banner: A.banner.t, club: RUN.rival.club }; })"""
    W = lambda us, them, sp='hockey', **k: dict({'act': 0, 'sport': sp, 'us': us, 'them': them, 'won': 1}, **k)
    cases = [
        (W(1, 0, 'boxing', ko=1, rd=1), 'hockey', 'stopper', 'You knocked us out last time. So we brought a stopper.'),
        (W(5, 1), 'hockey', 'stopper', 'You ran up the score last time. So we brought a stopper.'),
        (W(14, 3, 'football'), 'soccer', 'stopper', 'You ran up the score last time. So we brought a stopper.'),
        (W(2, 0, 'soccer'), 'hockey', 'ace', 'We never got on the board last time. Today every score of ours counts double.'),
        (W(3, 2, 'baseball'), 'basketball', 'headstart', 'You won a close one last time. Today we start a score ahead.'),
        (W(0, 0, 'golf', strokes=3, par=4), 'hockey', 'stopper', 'You beat us last time. So we brought a stopper.'),
        (W(2, 0, 'soccer'), 'boxing', 'stopper', 'We never got on the board last time. So we brought a stopper.'),
        # (review 3) curling scores from Block and never reads Stopper's bars: the answer there is one that works in it
        (W(5, 1), 'curling', 'headstart', 'You ran up the score last time. Today we start a score ahead.'),
        (W(1, 0, 'boxing', ko=1, rd=1), 'curling', 'headstart', 'You knocked us out last time. Today we start a score ahead.'),
        (W(2, 0, 'soccer'), 'curling', 'ace', 'We never got on the board last time. Today every score of ours counts double.'),
        (W(3, 2, 'baseball'), 'curling', 'headstart', 'You won a close one last time. Today we start a score ahead.'),
    ]
    for m, sport, want, why in cases:
        r = await pg.evaluate(ADJ + "(%s, %s, null)" % (json.dumps(m), json.dumps(sport)))
        check(r['sp'] == want and r['why'] == why and why in (r['say'] or '') and r['log'] == 1 and r['banner'].endswith(' · ' + (await pg.evaluate("SPORT_PERKS.%s.n" % want))),
              f'after a {m["sport"]} {"knockout" if m.get("ko") else str(m["us"]) + "-" + str(m["them"])} win, a {sport} rematch brings {want}, and the captain says why', r)
    # (review 3) in bowling no perk does anything: they keep the perk they drew, and the captain says no answer
    for m in [W(5, 1), W(2, 0, 'soccer'), W(3, 2, 'baseball'), W(1, 0, 'boxing', ko=1, rd=1)]:
        on = await pg.evaluate(ADJ + "(%s, 'bowling', null)" % json.dumps(m))
        await pg.evaluate("if (typeof RIVAL_SERIES !== 'undefined') RIVAL_SERIES.adjust = false; 0")  # (the same room with no adjustment: the perk drawn)
        drawn = await pg.evaluate(ADJ + "(%s, 'bowling', null)" % json.dumps(m))
        await pg.evaluate("if (typeof RIVAL_SERIES !== 'undefined') RIVAL_SERIES.adjust = true; 0")
        check(on['why'] is None and on['sp'] == drawn['sp'] and not any(w in (on['say'] or '') for w in ['stopper', 'score ahead', 'counts double']),
              f'a bowling rematch after a {m["sport"]} win: no answer, the drawn perk kept ({on["sp"]}), and no words for one', [on, drawn['sp']])
    r = await pg.evaluate(ADJ + "(%s, 'hockey', null)" % json.dumps(dict(W(0, 2), won=0)))
    check(r['why'] is None and r['sp'], 'after their win they bring whatever perk they draw, with no answer said', r)
    r = await pg.evaluate(ADJ + "(null, 'hockey', null)")
    check(r['why'] is None, 'at a first meeting there is nothing to answer', r)
    d1 = await pg.evaluate(ADJ + "(%s, 'basketball', '2026-05-05')" % json.dumps(W(3, 2, 'baseball')))
    d2 = await pg.evaluate(ADJ + "(%s, 'basketball', '2026-05-05')" % json.dumps(W(3, 2, 'baseball')))
    check(d1 == d2 and d1['sp'] == 'headstart', 'a daily gives everyone the same rival and the same answer to the same last game', [d1, d2])
    await pg.evaluate("PERK_ODDS.rival = [.6, .7, .8]")

# review 2: a late bowling strike, the series in Records, one stroke, a banner with no rivalry game in the season
async def review2(pg):
    await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.replay = false;" + GAME + "; 0")
    # a rival room is one elite (one pin): the kill is always a strike, a win only by frame 4
    BOWL = """(turn => { localStorage.clear(); B = null; newRun('cragspire', [0, 1, 2], undefined, undefined, 5150); RUN.path = []; RUN.act = 0; RUN.map = genMap(0); RUN.pos = null;
      const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'); n.sport = 'bowling'; delete n.stakes; enterNode(n.k);
      B.sp = null; B.enemies.forEach(e => { delete e.sp; e.hp = e.max = 40; e.block = 0; e.st = { stun: 1 }; }); B.turn = turn; B.energy = 9; B.hand = [mkCard('min_gore')]; B.P.st.str = 80; playCard(0, 0); delete B.P.st.str;
      consumeFx(); finishFight(); const g = RUN.games[RUN.games.length - 1], m = RUN.rival.games.slice(-1)[0];
      return { nStart: B.nStart, won: g.won, strike: g.strike, hl: g.hl, m, line: rivalLine(), last: rivalLast(m) }; })"""
    late = await pg.evaluate(BOWL + "(6)")
    check(late['nStart'] == 1 and late['strike'] and not late['won'] and late['m'].get('frame') == 6, 'a rival bowling game struck in frame 6: a strike, a loss, and the frame kept', late)
    check(late['line'] == 'Your strike came too late last time: frame 6. The game was ours.' and late['last'] == 'your strike came too late (frame 6): they won at bowling',
          'and the captain and the banner say the strike came too late, not that there was none', late)
    early = await pg.evaluate(BOWL + "(1)")
    check(early['won'] and early['m'].get('frame') == 1 and early['line'].startswith('Last time you beat us on the lanes with a strike in frame 1.') and early['last'] == 'you bowled a strike',
          'a strike in frame 1 wins, and the words say so', early)
    none = await pg.evaluate("(() => { const m = { act: 0, sport: 'bowling', us: 0, them: 0, won: 0, strike: 0 }; RUN.rival.games = [m]; return [rivalLine(), rivalLast(m)]; })()")
    check(none == ['We won the game last time: no strike from you on the lanes. Your scoreboard still says so.', 'no strike from you: they won at bowling'], 'with no strike at all the words say none', none)
    # one stroke is one stroke
    one = await pg.evaluate("""(() => { const say = m => { RUN.rival.games = [m]; return [rivalLine(), rivalLast(m)]; };
      return [say({ act: 0, sport: 'golf', us: 0, them: 0, won: 1, strokes: 1, par: 3 }), say({ act: 0, sport: 'golf', us: 0, them: 0, won: 0, strokes: 1, par: 3 })]; })()""")
    check(all('1 strokes' not in t and '1 stroke ' in t for pair in one for t in pair), 'a hole in one is "1 stroke", in the line and the banner', one)
    # the banner with a memory but no rivalry game in the season's games (an edited or partial save): no throw, the memory counts
    bn = await pg.evaluate("""(() => { RUN.rival.games = [{ act: 0, sport: 'hockey', us: 3, them: 1, won: 1 }, { act: 1, sport: 'soccer', us: 0, them: 2, won: 0 }]; RUN.games = [];
      try { return rivalBanner(); } catch (e) { return { err: String(e) }; } })()""")
    W = await pg.evaluate("rivalWord(rivalClub())")
    check(not bn.get('err') and bn.get('sub', '').startswith(f'Series 1–1 against {W}. Last time'), 'a banner with no rivalry game in the season counts the series from the memory', bn)
    # an archived run keeps its series: recordRun, then the Records page's season view
    await pg.evaluate("localStorage.clear(); B = null; newRun('cragspire', [0, 1, 2], undefined, undefined, 4040); RUN.path = []; 0")
    for a, (us, them) in enumerate([(2, 0), (0, 2), (2, 0)]): await pg.evaluate("RG(%d, 'soccer', %d, %d)" % (a, us, them))
    live = await pg.evaluate("rivalSeriesText(rivalSeries(RUN.games))")
    rec = await pg.evaluate("""(() => { RUN.panel = null; recordRun('lose'); renderRecords(); document.querySelector('#pg-rec [data-season]').click();
      const md = document.querySelector('.modal, #modal') || document.body; const ser = md.querySelector('.deckbar .series');
      return { series: ser && ser.textContent, rows: [...md.querySelectorAll('td, .ty')].map(x => x.textContent).filter(t => /Rivalry/.test(t)) }; })()""")
    check(rec['series'] == live and len(rec['rows']) == 3 and all('series' in r for r in rec['rows']), f'a past season in Records keeps the series ("{live}") and its rivalry rows', rec)

# the bots (test/lab.js) record each rivalry game they win, as a player's run does
async def lab_records(b):
    pg = await b.new_page(); await pg.add_init_script('window.__SD_LAB = true;')
    await pg.goto(GAME_URL); await pg.add_script_tag(path=ROOT + '/test/lab.js')
    r = await pg.evaluate("""(() => { const out = []; for (let i = 0; i < 6; i++) { const L = LABRUN({ seed: 900 + i * 17 });
      out.push({ fought: L.fights.filter(f => f.type === 'rival' && f.res === 'win').length, rec: RUN.rival.games.length, won: L.fights.filter(f => f.type === 'rival' && f.res === 'win' && f.sw).length, rw: RUN.rival.games.filter(m => m.won).length }); } return out; })()""")
    check(all(x['fought'] == x['rec'] and x['won'] == x['rw'] for x in r) and sum(x['rec'] for x in r) > 0, 'a bot run records every rivalry game it wins, and which games it won', r)
    await pg.close()

async def main():
    subprocess.run(GAME_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        errs = []
        pg = await b.new_page(viewport={'width': 1300, 'height': 950})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        CLUB_IDS = await pg.evaluate("CLUB_IDS")

        # ---------- the club: one of the eight, never yours, from the seed ----------
        r = await pg.evaluate("""(() => {
          const own = [...CLUB_IDS, 'free'], bad = [], seen = {}, again = [];
          for (let s = 1; s <= 40; s++) for (const c of own) {
            newRun(c, [0, 1, 2], c === 'free' ? genDraftClass() : undefined, c === 'free' ? 'icepack' : undefined, s * 7919);
            const rv = RUN.rival && RUN.rival.club; seen[rv] = (seen[rv] || 0) + 1;
            if (!CLUB_IDS.includes(rv) || rv === c || !Array.isArray((RUN.rival || {}).games) || RUN.rival.games.length) bad.push([s, c, RUN.rival]);
            newRun(c, [0, 1, 2], c === 'free' ? genDraftClass() : undefined, c === 'free' ? 'icepack' : undefined, s * 7919);
            const rv2 = (RUN.rival || {}).club; if (rv2 !== rv) again.push([s, c, rv, rv2]);
          }
          newRun('ironmaw', [0, 1, 2]); const unseeded = RUN.rival && RUN.rival.club;
          return { bad, again, seen, unseeded };
        })()""")
        check(not r['bad'], 'every run has a rival club: one of the eight, never your own (40 seeds, all eight clubs and Free Agents)', r['bad'][:5])
        check(not r['again'], 'the same seed and club give the same rival', r['again'][:5])
        check(len(r['seen']) == 8, 'over 40 seeds every one of the eight clubs turns up as somebody\'s rival', r['seen'])
        check(r['unseeded'] in CLUB_IDS and r['unseeded'] != 'ironmaw', 'an unseeded run gets one too (not your own)', r['unseeded'])

        # ---------- a daily gives everyone the same rival ----------
        d = await pg.evaluate("""(() => { const out = [];
          for (const key of ['2026-03-02', '2026-07-18', '2026-11-29']) { const D = dailyOf(key); newDailyRun(key); const a = (RUN.rival || {}).club; newDailyRun(key); out.push({ key, a, b: (RUN.rival || {}).club, club: RUN.club }); }
          return out; })()""")
        check(all(x.get('a') and x['a'] == x.get('b') and x['a'] != x['club'] for x in d), 'a daily gives everyone the same rival, never the day\'s club', d)

        # ---------- each act's rival room fields that club ----------
        for seed, club in [(12345, 'ironmaw'), (777, 'frostfang'), (31337, 'free')]:
            o = await pg.evaluate(ACTS + "(%d, %s)" % (seed, json.dumps(club)))
            if not check(o.get('rv') in CLUB_IDS, f'seed {seed} ({club}): the run has a rival club', o.get('rv')): continue
            C = await pg.evaluate("(id => { const c = CLUBS[id]; return { short: c.short, color: c.color, word: c.name.split(' ')[0], name: c.name, motto: c.motto, cap: c.roster[0][0] }; })(%s)" % json.dumps(o['rv']))
            acts = o['acts']
            check(all(acts), f'seed {seed} ({club}): every act has a rival room', [a is not None for a in acts])
            acts = [a for a in acts if a]
            check(all(a['type'] == 'rival' and a['elite'] for a in acts), f'seed {seed}: each rival room is that act\'s elite pool', [a['ids'] for a in acts])
            check(all(set(a['teams']) == {C['short']} and set(a['cols']) == {C['color']} for a in acts), f'seed {seed}: the club holds across all three acts: {C["name"]} colours on every enemy', [a['teams'] for a in acts])
            check(all(all(n.startswith(C['word'] + ' ') for n in a['names']) for a in acts), f'seed {seed}: every rival enemy plays under the club\'s name ({C["word"]} ...)', [a['names'] for a in acts])
            first = f'First meeting. {C["word"]} will remember this one.'
            check(all(f'{C["cap"]}, captain of the {C["name"]}: "{first}"' in a['log'] for a in acts), f'seed {seed}: the captain\'s line is in each rival game\'s log (no game finished yet: a first meeting)', [a['log'][:2] for a in acts])
            check(all(a['say'] == first for a in acts), f'seed {seed}: the rival says it once the banner is down', [a['say'] for a in acts])
            check(all(a['plain'] for a in acts), f'seed {seed}: the battle state stays plain JSON', None)
        # (review 1) the rivalry banner is the one shown, for its time, in every rival room (a sport perk named in it)
        bn = await pg.evaluate("""(() => { const out = { n: 0, bad: [], perks: 0 };
          for (let s = 1; s <= 30; s++) for (let a = 0; a < 3; a++) {
            newRun(CLUB_IDS[s % 8], [0, 1, 2], undefined, undefined, 6000 + s); RUN.path = []; RUN.act = a; RUN.map = genMap(a); RUN.pos = null; B = null;
            const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'); if (!n) continue; enterNode(n.k); out.n++;
            const want = `Rivalry game: ${CLUBS[RUN.rival.club].name}` + (B.sp ? ` · ${SPORT_PERKS[B.sp].n}` : ''); if (B.sp) out.perks++;
            if (!A.banner || A.banner.t !== want || A.banner.sub.indexOf('First meeting') !== 0 || B.fx.length) out.bad.push([s, a, A.banner && A.banner.t, want, B.fx.length]);
            B.over = 'win'; RUN.pending = null; }
          return out; })()""")
        check(bn['n'] >= 85 and not bn['bad'], f"the rivalry banner is the one up in all {bn['n']} seeded rival rooms ({bn['perks']} with a sport perk, named in it)", bn['bad'][:5])
        await pg.evaluate("newRun('rattlebone', [0, 1, 2], undefined, undefined, 31); RUN.path = []; RUN.map = genMap(0); const n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'); enterNode(n.k); window.__b0 = A.banner; window.__t0 = A.t")
        await pg.wait_for_function("A.t - __t0 > 1.75")
        held = await pg.evaluate("({ same: A.banner === __b0, t: A.banner && A.banner.t, life: __b0.life })")
        check(held['same'] and held['life'] >= 1.8, 'and it stays up for its time (still the same banner 1.75s in)', held)
        # an elite room is untouched: the act's own team, no club name
        el = await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2], undefined, undefined, 99); RUN.path = []; beginFight({ ids: ['gorlak'], type: 'elite', sport: 'baseball' });
          return { team: B.enemies[0].team.short, n: B.enemies[0].n, act: ACTS[0].team.short }; })()""")
        check(el['team'] == el['act'] and el['n'] == 'Gorlak the Fastballer', 'an elite room is as it was: the act\'s team, its own name', el)

        # ---------- the map legend, the rival room's label and the run bar name the club ----------
        m = await pg.evaluate("""(() => { B = null; newRun('ironmaw', [0, 1, 2], undefined, undefined, 12345); RUN.path = []; showView('map'); renderMap(); renderRunBar();
          const c = CLUBS[(RUN.rival || {}).club] || { name: '?', short: '?' }, n = Object.values(RUN.map.nodes).find(n => n.t === 'rival'), g = n && document.querySelector(`[data-node="${n.k}"]`);
          const rb = document.querySelector('#runbar .stat.rival');
          return { name: c.name, short: c.short, legend: document.querySelector('#v-map .legend').textContent, label: g && g.getAttribute('aria-label'), tip: g && g.getAttribute('data-tip'),
            bar: rb && rb.querySelector('small').textContent, barTip: rb && rb.getAttribute('data-tip') }; })()""")
        check(f"your rival this run, the {m['name']}" in m['legend'], 'the map legend names the rival club', m['legend'][:300])
        check(m['label'] and f"against the {m['name']}" in m['label'] and m['tip'] and m['name'] in m['tip'], 'the rival room\'s label and tip name the club', [m['label'], (m['tip'] or '')[:120]])
        check(m['bar'] == 'Act' and m['name'] in (m['barTip'] or ''), 'the run bar names the rival club, in the Act stat\'s tooltip', [m['bar'], m['barTip']])
        # (review 1) and adds nothing to its width: at 1366 wide with the one trophy you start with, the bar is as tall as it is without a rival
        await pg.set_viewport_size({'width': 1366, 'height': 900})
        hh = await pg.evaluate("(() => { const h = () => document.getElementById('runbar').getBoundingClientRect().height; renderRunBar(); const a = h(), rv = RUN.rival; delete RUN.rival; renderRunBar(); const b0 = h(); RUN.rival = rv; renderRunBar(); return { with: a, without: b0, relics: RUN.relics.length }; })()")
        check(hh['with'] == hh['without'] and hh['relics'] == 1, 'at 1366 wide with one trophy, the run bar is one row, as tall as without a rival', hh)
        await pg.set_viewport_size({'width': 1300, 'height': 950})
        # (review 1) How to play's words hold for Free Agents too (whose rival can be any of the eight)
        hp = await pg.evaluate("(() => { renderHelp(); const t = document.getElementById('pg-help').textContent; return { seven: t.includes('other seven'), own: t.includes('one of the eight and never your own') }; })()")
        check(not hp['seven'] and hp['own'], 'How to play says the rival is one of the eight and never your own', hp)
        await pg.screenshot(path='/tmp/rival-map.png')
        print('screenshot: /tmp/rival-map.png (map legend and run bar)')

        # ---------- a run saved before the rival club still loads, and is given one ----------
        o1 = await pg.evaluate("""(() => { newRun('cragspire', [0, 1, 2], undefined, undefined, 4242); RUN.path = []; const want = (RUN.rival || {}).club; delete RUN.rival; saveRun();
          return { want, saved: 'rival' in JSON.parse(localStorage.getItem(pkey('sd-run'))) }; })()""")
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        r1 = await pg.evaluate("""(() => { TIPS_SEEN.push(...Object.keys(TIPS)); const s = loadRun(); const had = !!s && 'rival' in s; resumeRun(s);
          return { had, club: RUN.rival && RUN.rival.club, games: RUN.rival && RUN.rival.games, view: UI.view, legend: document.querySelector('#v-map .legend') ? document.querySelector('#v-map .legend').textContent : '' }; })()""")
        check(not o1['saved'] and not r1['had'] and r1['view'] == 'map', 'an old save (no RUN.rival) loads at the map', [o1, r1['view']])
        check(r1['club'] == o1['want'] and r1['games'] == [] and (await pg.evaluate("(CLUBS[(RUN.rival || {}).club] || {}).name") or '?') in r1['legend'], 'and is given its seed\'s rival club, named in the legend', [r1['club'], o1['want']])
        # unseeded and old: the same club every time it is resumed (from its start time), until it is saved with one
        r2 = await pg.evaluate("""(() => { newRun('mirewood', [0, 1, 2]); RUN.path = []; delete RUN.rival; delete RUN.seed; saveRun(); const raw = localStorage.getItem(pkey('sd-run'));
          const a = (resumeRun(JSON.parse(raw)), (RUN.rival || {}).club), b2 = (resumeRun(JSON.parse(raw)), (RUN.rival || {}).club); return { a, b: b2 }; })()""")
        check(r2.get('a') in CLUB_IDS and r2['a'] == r2.get('b') and r2['a'] != 'mirewood', 'an old unseeded save gets the same rival each time it is resumed', r2)
        # mid-fight: an old save in the middle of a rival game comes back as it was saved
        o3 = await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2], undefined, undefined, 5150); RUN.path = []; delete RUN.rival;
          const enc = rollEncounter('rival', 'hockey'); RUN.pending = enc; beginFight(enc); A.banner = null; const ok = snapBattle();
          return { ok, names: B.enemies.map(e => e.n), hp: B.enemies.map(e => e.hp), turn: B.turn }; })()""")
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        r3 = await pg.evaluate("""(() => { TIPS_SEEN.push(...Object.keys(TIPS)); const s = loadRun(); const had = 'rival' in s; resumeRun(s);
          const hp = B.enemies.map(e => e.hp), names = B.enemies.map(e => e.n), teams = B.enemies.map(e => e.team.short), sum = spawn(B.enemies[0].id);
          return { had, view: UI.view, type: B && B.type, names, hp, turn: B.turn, club: RUN.rival && RUN.rival.club, teams, summon: sum.team.short, act: ACTS[RUN.act].team.short }; })()""")
        check(o3['ok'] and not r3['had'] and r3['view'] == 'fight' and r3['type'] == 'rival' and r3['names'] == o3['names'] and r3['hp'] == o3['hp'],
              'an old save in the middle of a rival game resumes the fight as it was saved', [o3, r3])
        check(set(r3['teams']) == {r3['act']} and r3['summon'] == r3['act'], '(review 1) and a summon in that fight wears the fight\'s own colours, not the new rival club\'s', r3)
        check(all(n.startswith('Rival ') for n in o3['names']) and r3.get('club') in CLUB_IDS, 'that game kept the old look, and the run has a rival club from the next act\'s room on', [o3['names'], r3['club']])
        await phase2(pg, CLUB_IDS)
        await phase3(pg)
        await review2(pg)
        check(not errs, 'no page errors in Sudden Death', errs[:5])
        await pg.close()
        await lab_records(b)

        # ---------- the Realm: no rival club, and none read, through a whole rival match ----------
        rerrs = []
        pg = await b.new_page(viewport={'width': 1280, 'height': 800})
        pg.on('pageerror', lambda e: rerrs.append(str(e)))
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof wStart === 'function' && typeof startMatch === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"):
            await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        st = await pg.evaluate("({ has: 'rival' in RUN, club: RUN.club })")
        check(not st['has'], 'a new Realm journey has no RUN.rival', st)
        club = await pg.evaluate("Object.values(WG.rivals || {})[0] || CLUB_IDS.find(c => c !== RUN.club)")
        await pg.evaluate("""(club) => { window.__rivReads = 0; Object.defineProperty(RUN, 'rival', { get() { window.__rivReads++; return undefined; }, set(v) { window.__rivSet = v; }, configurable: true, enumerable: false });
          WG.grace = 99; startMatch({ type: 'rival', tier: 1, card: false, name: 'Them', world: { kind: 'event', ref: { rival: club }, region: 'plains' } }); }""", club)
        await pg.wait_for_function("UI.view === 'fight' && !!B && !!RUN.pending")
        mid = await pg.evaluate("({ type: B.type, reads: window.__rivReads, set: window.__rivSet === undefined ? null : window.__rivSet, names: B.enemies.map(e => e.n), log: B.log.map(l => l.t).filter(t => /captain of the/.test(t)) })")
        check(mid['type'] == 'rival' and mid['reads'] == 0 and mid['set'] is None, 'a Realm rival match starts without reading or setting RUN.rival', mid)
        await pg.evaluate("RUN.maxhp = Math.max(RUN.maxhp, 400); RUN.hp = 300; for (const e of alive()) e.hp = Math.min(e.hp, 4)")
        over = await pg.evaluate("""(() => { let g = 0; while (B && !B.over && g++ < 60) { let k = 0; while (B.phase === 'player' && !B.over && k++ < 30) { const i = B.hand.findIndex(c => canPlay(c) && def(c).type === 'atk'); if (i < 0) break; playCard(i, B.enemies.indexOf(alive()[0])); } if (B.over) break; runSteps(endTurn()); } return B.over; })()""")
        await pg.evaluate("consumeFx(); renderFightHUD(); finishFight()")
        await pg.wait_for_function("!RPLAY && !!document.getElementById('bCont')", timeout=20000)
        await pg.click('#bCont')
        await pg.wait_for_function("UI.view === 'world' && !RUN.pending")
        end = await pg.evaluate('''(() => { const n = window.__rivReads; delete RUN.rival; saveRun(); const raw = localStorage.getItem(pkey('sd-realm')) || '', sv = JSON.parse(raw || '{}');
          return { reads: n, set: window.__rivSet === undefined ? null : 1, has: 'rival' in RUN, saved: !!(sv.RUN && 'rival' in sv.RUN), savedLen: raw.length, rv: (RUN.games || []).some(g => 'rv' in g), series: typeof rivalSeries === 'function' ? rivalSeries(RUN.games) : null, pennant: relicPool().includes('pennant') || RUN.relics.includes('pennant') }; })()''')
        check(over == 'win' and end['reads'] == 0 and end['set'] is None, 'through the whole Realm rival match and back to the world, RUN.rival is never read or set', [over, end])
        check(not end['has'] and not end['saved'] and end['savedLen'] > 0, 'and the Realm save has no Sudden Death rival club', end)
        check(not end['rv'] and end['series'] is None, 'and its games carry no rival club, so no series', end)
        check(not end['pennant'], 'and the Series Pennant is never offered in the Realm', end)
        check(not rerrs, 'no page errors in the Realm', rerrs[:5])
        await b.close()
    print('FAILS:', len(FAILS))
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
