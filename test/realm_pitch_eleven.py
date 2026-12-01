# Realm pitch eleven (issue #122, phase 3): soccer ratings by kind, the eleven and the formation, call-ups and the bench.
# Every league kind has a row of nine ratings with a character (an ogre heads and tires, an elf sees every pass, a golem
# keeps goal); every player has p.sc (an older save's players get theirs when it loads), levelled like hockey's. The
# Pitch tab sets the formation (4-4-2, 4-3-3, 3-5-2, 5-3-2), the spots and the bench; call-ups fill a side of five,
# made from their number so they're the same each time, and saved with it. Substitutions: at a stoppage, three a match,
# never for a player sent off; in You play a card offers your tired players. A tired player is slower. Asserts; exits
# nonzero on failure.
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

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1280, 'height': 1000})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"):
            await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")

        # ---------- ratings by kind ----------
        k = await pg.evaluate("""(() => { const K = wSC.kinds, st = wSC.stats, r = k => wSC.rate(k);
          return { n: Object.keys(K).filter(k => k !== '_').length, figs: Object.keys(wSC.kinds).filter(k => k !== '_').every(k => K[k].length === 9 && K[k].every(v => v >= 1 && v <= 12)),
            ogre: [r('ogre').head, r('ogre').stam], elf: [r('elf').vision, r('elf').pass], golem: r('golem').keep, goblin: [r('goblin').pace, wSC.sizes.goblin], zombie: r('zombie').stam,
            size: [wSC.sizes.ogre, wSC.sizes.goblin], nerve: [wSC.nerve('lich'), wSC.nerve('goblin')], forms: Object.keys(wSC.forms), eleven: Object.values(wSC.forms).every(F => F.length === 11 && F[0][1] === 'keeper'),
            fit: [wSC.fit(r('golem'), 'keeper') > wSC.fit(r('elf'), 'keeper'), wSC.fit(r('elf'), 'midfielder') > wSC.fit(r('ogre'), 'midfielder'), wSC.fit(r('troll'), 'defender') > wSC.fit(r('goblin'), 'defender')] }; })()""")
        check(k['n'] >= 18 and k['figs'] and k['eleven'] and k['forms'] == ['4-4-2', '4-3-3', '3-5-2', '5-3-2'], 'every league kind has nine soccer ratings (1 to 12), and four formations of eleven', k)
        check(k['ogre'][0] >= 10 and k['ogre'][1] <= 4 and k['elf'][0] >= 10 and k['golem'] >= 10 and k['goblin'][0] >= 9 and k['goblin'][1] < 1 and k['zombie'] >= 10 and k['size'][0] > k['size'][1] and k['nerve'][0] > k['nerve'][1],
              'each kind has a character: the ogre heads and tires, the elf sees every pass, the golem keeps, the goblin is quick and slight, the zombie runs all day; a lich has nerve, a goblin hasn\'t', k)
        check(all(k['fit']), 'how well ratings suit a role: a golem in goal, an elf in midfield, a troll at the back', k['fit'])
        fe = await pg.evaluate("(() => { const V = wSC.formEdge.vs; return Object.keys(wSC.forms).map(f => [f, Object.values(V[f] || {}).some(v => v > 0), Object.values(V[f] || {}).some(v => v < 0)]); })()")
        check(all(a and b for _, a, b in fe), 'every formation is good against one and weak against another: none beats them all', fe)
        ex = await pg.evaluate("(() => { showPage('help'); showPage('play'); const h = (document.getElementById('wHelpPitchTab') || {}).textContent || '', w = W_PITCH_FORM_WORDS; return { help: /chances/.test(h) && /cuts? out/.test(h), w352: /4-3-3/.test(w['3-5-2']) && /4-4-2/.test(w['3-5-2']), w532: /3-5-2/.test(w['5-3-2']) && /4-3-3/.test(w['5-3-2']) }; })()")
        check(ex['help'] and ex['w352'] and ex['w532'], 'How to play says what the edge does (better chances, more passes cut out), and each formation\'s words match the table (3-5-2 good against 4-4-2, weak against 4-3-3)', ex)

        # ---------- p.sc for every player, old saves included ----------
        o = await pg.evaluate("""(() => { const all = wRoster().every(p => p.sc && p.sc.lv === (p.lvl || 1) && wSC.stats.every(s => p.sc[s] >= 1 && p.sc[s] <= 12));
          const save = JSON.parse(JSON.stringify({ WG, RUN })); for (const q of save.WG.roster) delete q.sc; delete save.WG.pitch;
          wStart(save); const old = wRoster().every(p => p.sc && p.sc.lv === (p.lvl || 1));
          const q = wRoster()[0], lv = q.lvl, before = wSC.stats.reduce((a, s) => a + q.sc[s], 0); q.lvl = lv + 2; wScOf(q); const after = wSC.stats.reduce((a, s) => a + q.sc[s], 0);
          return { all, old, grew: after - before, card: wStatsCard(q).includes('<h5>Soccer</h5>') }; })()""")
        check(o['all'] and o['old'], 'every player has soccer ratings, and an older save\'s players get theirs when it loads', o)
        check(o['grew'] == 2 and o['card'], 'two levels add two points; the stats card has a Soccer block', o)

        # ---------- call-ups fill a side of five, the same each time, and saved ----------
        cu = await pg.evaluate("""(() => { for (const kind of ['golem', 'elf', 'ogre']) if (wRoster().length < 5) wAddPlayer(wMakePlayer({ kind, lvl: 1 })); WG.roster = wRoster().slice(0, 5); WG.pitch = null; const C = wElevenSync();
          const own = C.xi.filter(k => typeof k !== 'string').length, cus = C.xi.filter(k => typeof k === 'string'), names = C.cu.map(c => c.n);
          const C2 = wElevenSync(), same = JSON.stringify(C2.cu.map(c => [c.cid, c.n, c.kind, c.sc.pace])) === JSON.stringify(C.cu.map(c => [c.cid, c.n, c.kind, c.sc.pace]));
          const plain = C.cu.every(c => c.sc.plain && c.sc.pace === c.sc.tackle);
          const mine = wElevenMine(); wSave();
          const back = JSON.parse(localStorage.getItem(pkey('sd-realm')) || '{}');
          const saved = back.WG && back.WG.pitch && back.WG.pitch.cu.map(c => c.n).join() === C.cu.map(c => c.n).join();
          // made from their number: the same cid is the same player
          const again = (() => { const was = WG.pitch; WG.pitch = null; const D = wElevenSync(); const by = new Map(was.cu.map(c => [c.cid, c.n])), both = D.cu.filter(c => by.has(c.cid)); const r = both.length >= 6 && both.every(c => by.get(c.cid) === c.n); WG.pitch = was; return r; })();
          return { own, cu: cus.length, bench: C.bench.length, same, plain, saved, again, roster: mine.roster.length, keys: mine.keys.length, names: names.length, weaker: C.cu.every(c => wScSum(c) < wScSum(wRoster()[0]) + 12) }; })()""")
        check(cu['own'] == 5 and cu['cu'] == 6 and cu['bench'] >= 3 and cu['roster'] == 11 + cu['bench'], 'a side of five: six call-ups fill the eleven, and call-ups make the bench three deep', cu)
        check(cu['same'] and cu['plain'] and cu['saved'] and cu['again'], 'call-ups are plain locals, the same each time (made from their number), and saved with the side', cu)

        # (phase 3's review: once you've changed anything, a new signing takes an outfield call-up's spot, never the keeper's)
        ns = await pg.evaluate("""(() => { const was = JSON.stringify(WG.pitch), keepers = wRoster().filter(q => wScOf(q).keep >= 9); WG.roster = wRoster().filter(q => !keepers.includes(q)); WG.pitch = null; wElevenSync();
          const C = WG.pitch; C.mine = true; const gk = C.xi[0], gkCu = typeof gk === 'string';
          const p = wMakePlayer({ kind: 'ogre', lvl: 1 }); wAddPlayer(p); const D = wElevenSync(), at = D.xi.indexOf(p.id);
          const out = { gkCu, keeper: D.xi[0] === gk, at, bench: D.bench.includes(p.id) };
          WG.roster = WG.roster.filter(q => q.id !== p.id).concat(keepers); WG.pitch = JSON.parse(was); wElevenSync(); return out; })()""")
        check(ns['gkCu'] and ns['keeper'] and (ns['at'] > 0 or ns['bench']), 'a new signing after you\'ve changed the side takes an outfield call-up\'s spot (or the bench): the keeper stays', ns)

        # ---------- the Pitch tab: the formation and the spots ----------
        await pg.evaluate("wOpenCamp('pitch')")
        await pg.wait_for_selector('[data-fform]')
        tab = await pg.evaluate("({ rows: document.querySelectorAll('.wpitchxi [data-fid]').length, bench: document.querySelectorAll('.wpitchbench [data-fid]').length, form: document.querySelector('[data-fform]').value })")
        await pg.select_option('[data-fform]', '3-5-2')
        await pg.wait_for_function("WG.pitch.form === '3-5-2'")
        sp = await pg.evaluate("""(() => { const C = WG.pitch, a = C.xi[2], b = C.xi[9]; return { a, b, first: document.querySelector('.wpitchxi .wno').textContent, spot3: document.querySelectorAll('.wpitchxi .wno')[3].textContent }; })()""")
        sel = f".wpitchxi [data-fid=\"{sp['a']}\"] [data-fspot]"
        await pg.select_option(sel, '9')
        moved = await pg.evaluate("({ xi9: WG.pitch.xi[9], xi2: WG.pitch.xi[2], mine: !!WG.pitch.mine, saved: JSON.parse(localStorage.getItem(pkey('sd-realm'))).WG.pitch.form })")
        check(tab['rows'] == 11 and tab['bench'] >= 3 and tab['form'] == '4-4-2', 'the Pitch tab shows the eleven in the formation and the bench', tab)
        check(sp['first'] == 'GK' and sp['spot3'] == 'RCB' and moved['xi9'] == sp['a'] and moved['xi2'] == sp['b'] and moved['mine'] and moved['saved'] == '3-5-2',
              'the formation is picked on the tab (3-5-2: three centre-backs), and moving a player to a spot swaps them with whoever had it; it is saved', {'sp': sp, 'moved': moved})
        pr = await pg.evaluate("""(() => { document.querySelector('[data-fpractice]').click(); const G = wSC.G; return { view: UI.view, form: G.teams[0].form, n: G.teams[0].roster.length, title: document.getElementById('wPitchTitle').textContent, mine: G.teams[0].roster[G.lineup[0][9]].n === wElevenWho(WG.pitch.xi[9]).n }; })()""")
        check(pr['view'] == 'pitch' and pr['form'] == '3-5-2' and pr['n'] >= 14 and pr['mine'] and 'practice' in pr['title'], 'Practice match plays your eleven in your formation, your bench behind them', pr)
        ag = await pg.evaluate("(() => { document.getElementById('wPitchAgain').click(); return { title: document.getElementById('wPitchTitle').textContent, form: wSC.G.teams[0].form }; })()")
        check('practice' in ag['title'] and ag['form'] == '3-5-2', 'Another match after a practice plays your eleven again', ag)
        bx = await pg.evaluate("""(() => { wSC.pause(true); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); const G = wSC.G, ri = G.lineup[0][9], name = G.teams[0].roster[ri].n;
          G.stat[0][ri].g = 2; G.score[0] += 2; wSC.GD.ph = 'dead'; const why = wSC.sub(0, 9, wSC.bench(0)[0]); wPitchBox();
          const h = document.getElementById('wPitchBox').innerHTML; return { why, has: h.includes(name), off: /off \\d+'|subbed off/.test(h), total: (h.match(/<b>(\\d+)<\\/b>/) || [])[1] }; })()""")
        check(bx['why'] == '' and bx['has'] and bx['off'] and bx['total'] == '2', 'the box score keeps a player subbed off (marked off), and the team\'s goals still add up', bx)
        await pg.evaluate("wLeavePitch()")

        # ---------- substitutions: at a stoppage, three at most, never for a player sent off ----------
        sb = await pg.evaluate("""(() => { const big = ['golem', 'troll', 'dwarf', 'minotaur', 'ogre', 'werewolf', 'vampire', 'witch', 'lich', 'harpy', 'wraith', 'zombie', 'skeleton', 'elf', 'goblin', 'gorgon'];
          wSC.start({ seed: 9, mode: 'watch', teams: [{ name: 'A', kinds: big }, { name: 'B', kinds: big }] }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const G = wSC.G, GD = wSC.GD, b = wSC.bench(0), out = {};
          out.live = wSC.sub(0, 5, b[0]);
          GD.ph = 'dead'; out.ok = [wSC.sub(0, 5, b[0]), wSC.sub(0, 6, b[1]), wSC.sub(0, 7, b[0])];
          out.on = G.teams[0].roster[G.lineup[0][5]].n === G.teams[0].roster[b[0]].n && wSC.L.pl[5].sta === 1;
          // (a real red card, through the rules: the player in the rules' sent-off list can't be replaced)
          wSC.card(0, G.lineup[0][8], 'r'); const sent = 8;
          out.sentOff = wSC.sub(0, sent, b[2]);
          out.third = wSC.sub(0, 7, b[2]); out.fourth = wSC.sub(0, 4, wSC.bench(0)[0] == null ? 99 : wSC.bench(0)[0]);
          out.subs = G.subs[0]; out.back = wSC.sub(1, 3, -1);
          return out; })()""")
        check(sb['live'].startswith('Substitutions are made at a stoppage') and sb['ok'][0] == '' and sb['ok'][1] == '' and 'bench' in sb['ok'][2] and sb['on'],
              'a substitution is made at a stoppage, not in play; the player coming on is fresh; nobody comes on twice', sb)
        check('sent off' in sb['sentOff'] and sb['third'] == '' and 'All 3' in sb['fourth'] and sb['subs'] == 3, 'a player sent off can\'t be replaced, and three substitutions is the most', sb)
        # (phase 3's review: stamina runs down by the match minute, so the subs don't depend on the half's length; every skill subs)
        cpu = await pg.evaluate("""(() => { const out = {}; for (const mins of [3, 4, 6]) for (const sk of [0, 1, 2]) { let n = 0, sta = 0; for (let i = 0; i < 8; i++) { const s = wSC.simMatch({ seed: 40 + i, mins, skill: sk }); n += s.subs[0] + s.subs[1]; sta += s.sta[0] + s.sta[1]; }
            out[mins + ':' + sk] = { subs: n / 16, sta: Math.round(sta / 16 * 100) / 100 }; } return out; })()""")
        check(all(v['subs'] >= .4 and v['subs'] <= 3 for v in cpu.values()), 'the CPU subs at stoppages at every skill and every half length (a side\'s subs a match, 3, 4 and 6 minutes)', cpu)
        check(all(abs(cpu[f'3:{k}']['sta'] - cpu[f'6:{k}']['sta']) < .08 for k in range(3)), 'a match tires players the same whatever the half length (their legs at the end, 3 against 6 minutes)', cpu)
        # in You play the card at a whistle offers your tired players
        card = await pg.evaluate("""(() => { wSC.start({ seed: 9, mode: 'play' }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const G = wSC.G; G.clock = G.plen * 1.2 > 0 ? G.plen * .9 : 0; G.half = 2; for (let k = 1; k < 11; k++) wSC.L.pl[k].sta = .4;
          const B = wSC.L.ball; Object.assign(B, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); wSC.L.last = 1;
          for (let t = 0; t < 10 && !wSC.subCard; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const S = wSC.subCard, hold = (() => { const c = G.clock; for (let t = 0; t < 60; t++) wSC.tick(1 / 30); return wSC.phase === 'dead' && G.clock === c; })();
          const why = S ? wSC.subChoose({ out: S.tired[0][0], in: S.bench[0] }) : 'no card';
          return { S: !!S, n: S && S.tired.length, left: S && S.left, hold, why, subs: G.subs[0] }; })()""")
        check(card['S'] and card['n'] >= 3 and card['left'] == 3 and card['hold'] and card['why'] == '' and card['subs'] == 1,
              'in You play a whistle brings a card with your tired players and your bench; the game waits, and the change is made', card)

        # (phase 3's review: the card offers players to take off; with a pick that isn't one of them nothing changes, never the keeper by default)
        c2 = await pg.evaluate("""(() => { wSC.start({ seed: 9, mode: 'play' }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const G = wSC.G; G.clock = G.plen * .9; G.half = 2; for (let k = 0; k < 11; k++) wSC.L.pl[k].sta = .95; wSC.L.pl[7].sta = .3;
          const B = wSC.L.ball; Object.assign(B, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); wSC.L.last = 1;
          for (let t = 0; t < 10 && !wSC.subCard; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const S = wSC.subCard; if (!S) return { none: true };
          const first = wSC.subChoose({ out: 7, in: S.bench[0] }), after = wSC.subCard, gk = G.lineup[0][0];
          const empty = after ? wSC.subChoose({ out: +'' === 0 ? '' : '', in: after.bench[0] }) : 'closed';
          return { first, after: after && { on: (after.on || after.tired).length }, empty, keeper: G.lineup[0][0] === gk, subs: G.subs[0] }; })()""")
        check(c2.get('first') == '' and (c2['after'] is None or c2['after']['on'] > 0) and c2['empty'] != '' and c2['keeper'] and c2['subs'] == 1,
              'after a change the card closes or still offers players; an empty pick changes nothing (never the keeper)', c2)
        c3 = await pg.evaluate("""(() => { wSC.start({ seed: 9, mode: 'play' }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const G = wSC.G; G.clock = G.plen * .9; G.half = 2; for (let k = 1; k < 11; k++) wSC.L.pl[k].sta = .3;
          const B = wSC.L.ball; Object.assign(B, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); wSC.L.last = 1;
          for (let t = 0; t < 10 && !wSC.subCard; t++) { wSC.now += 1 / 30; wSC.tick(1 / 30); }
          const had = !!wSC.subCard; wSC.setMode('watch'); const card = wSC.subCard; for (let t = 0; t < 120; t++) wSC.tick(1 / 30);
          return { had, card, phase: wSC.phase, subs: G.subs[0] }; })()""")
        check(c3['had'] and c3['card'] is None and c3['phase'] != 'dead' and c3['subs'] >= 1, 'switching to Watch with the card up hands the change to your CPU, and play goes on', c3)

        # ---------- stamina slows a tired player ----------
        tired = await pg.evaluate("""(() => { wSC.start({ seed: 3 }); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const p = wSC.L.pl[6], i = 6; p.sta = 1; const fresh = wSC.top(i); p.sta = .35; const t = wSC.top(i); return { fresh, tired: t }; })()""")
        check(tired['tired'] < tired['fresh'] * .9, 'a tired player is slower', tired)

        # ---------- the Stats view and How to play ----------
        sv = await pg.evaluate("""(() => { WSTAT.view = 'soccer'; const h = wCampStats(); renderHelp(); return { view: h.includes('data-wsview="soccer"'), cols: ['Pac', 'Kee', 'SoT', 'Tk', 'YC'].every(c => h.includes('>' + c + '<')), help: !!document.getElementById('wHelpPitchTab') }; })()""")
        check(sv['view'] and sv['cols'] and sv['help'], 'the Stats tab has a Soccer view (ratings and box lines), and How to play explains the eleven', sv)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
