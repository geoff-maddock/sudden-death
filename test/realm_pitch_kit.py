# Realm pitch kit (issue #122, phase 7): soccer gear and potions. The engine: each piece of gear reaches the engine's
# copy of the player as its effects, and the live play reads them (Spiked Boots' grip, a Laced Ball's touch, Keeper's
# Mittens' hands, Shin Guards' shorter knocks, a Captain's Armband's nerve, a Lucky Scarf late on), and never the
# player's own ratings; a match without bags has no potions; the Stamina Draught, a Steadying Tonic, Hogline's Hot
# Cider (at half time only) and Boot Grease, each at a stoppage, one a side a stoppage, and each does what it says; a
# CPU with a bag gives at its skill, with a reason, and never from yours. The Realm: six pieces (three at Sister
# Hogline's stall and the Rimewatch store, three in chests) and three soccer potions on sale; her KIT opens the stall;
# gear can't be changed mid-match; their bag goes in by tier; the Bag row gives from your bag at a stoppage, and the
# saved bag and the saved match agree after a reload; Simulate and Manage never open your bag; an old save, and a match
# saved before bags, are fine; How to play explains it. Asserts; exits nonzero on failure.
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
// a team whose players all wear the piece (or none), and a match held still at the kick-off
window.__T = id => ({ name: 'Us', roster: ['spider', 'golem', 'werewolf', 'kobold', 'vampire', 'gorgon', 'harpy', 'lich', 'troll', 'ogre', 'elf', 'goblin', 'zombie'].map((kind, i) => Object.assign({ n: kind + i, kind, num: i + 1 }, id ? { gear: { id, name: W_GEAR[id].name, fx: JSON.parse(JSON.stringify(W_GEAR[id].fx)) } } : {})) });
window.__go = (o) => { wSC.pause(true); wSC.start(Object.assign({ teams: [__T(null), null], seed: 11, skill: [1, 1], mode: 'watch' }, o || {})); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); return wSC.phase; };
window.__out = () => { const L = wSC.L; Object.assign(L.ball, { st: 'free', h: -1, x: 50, y: 32.4, z: 0, vx: 0, vy: 6, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); L.last = 1; for (let t = 0; t < 10 && wSC.phase === 'live'; t++) wSC.tick(1 / 30); };
window.__put = (i, x, y) => { const p = wSC.L.pl[i]; p.x = x; p.y = y; p.vx = p.vy = 0; p.stun = 0; p.cd = 0; p.act = ''; return p; };
// the same reading of player i (the first outfielder, or the keeper) without the piece and with it
window.__pair = (id, f, gk) => { const out = []; for (const g of [null, id]) { __go({ teams: [__T(g), null] }); const i = gk ? 0 : 1; out.push(f(i)); } return out; };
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
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
        await pg.evaluate(HELP)

        # ---------- gear in the engine ----------
        g = await pg.evaluate("""(() => { const out = {};
          __go({ teams: [__T('sc_spikes'), null] }); out.gx = wSC.G.teams[0].roster[1].gx; out.r = wSC.G.teams[0].roster[1].r; __go(); out.r0 = wSC.G.teams[0].roster[1].r; out.none = wSC.G.teams[0].roster[1].gx || null;
          out.spikes = __pair('sc_spikes', i => wSC.accel(i));
          out.laced = __pair('sc_laced', i => wSC.badTouch(i));
          out.mittens = __pair('sc_mittens', i => wSC.hold(i), true);
          // (the keeper with mittens: a shot at them goes in a little less)
          out.mitQ = [null, 'sc_mittens'].map(gid => { __go({ teams: [null, __T(gid)] }); const j = wSC.L.pl.findIndex(p => p.side === 0 && p.role === 'forward'), gx = wSC.goalX(0), d = wSC.dir(0); __put(j, gx - d * 14, 0); wSC.give(j); return wSC.shotOdds(j).q; });
          // a Captain's Armband: under pressure (behind, late) the wearer feels it less
          out.armband = __pair('sc_armband', i => { const G = wSC.G; G.half = 2; G.clock = G.plen * .97; G.score = [0, 1]; return wSC.pressK(i); });
          // a Lucky Scarf: from the hour on, tiring slower
          out.scarf = __pair('sc_scarf', i => { const G = wSC.G, a = wSC.late(i); G.half = 2; G.clock = G.plen * .4; return [a, wSC.late(i)]; });
          return out; })()""")
        check(g['gx'] == {'grip': 0.08} and g['r'] == g['r0'] and g['none'] is None, "a piece reaches the engine's copy of the player as its effects; the player's own ratings are untouched", g)
        check(abs(g['spikes'][1] / g['spikes'][0] - 1.08) < 1e-9, 'Spiked Boots: they get going a twelfth quicker', g['spikes'])
        check(abs(g['laced'][0] - g['laced'][1] - .03) < 1e-9, 'a Laced Ball: a poor first touch is rarer', g['laced'])
        check(abs(g['mittens'][1] - g['mittens'][0] - .08) < 1e-9 and g['mitQ'][1] < g['mitQ'][0], "Keeper's Mittens: more saves held, and a shot at them goes in a little less", g)
        check(g['armband'][0] > 0 and abs(g['armband'][0] - g['armband'][1] - .3) < 1e-9, "a Captain's Armband: pressure weighs less on them", g['armband'])
        check(g['scarf'][0] == [1, 1] and g['scarf'][1] == [1, 0.8], 'a Lucky Scarf: from the hour on, they tire a fifth slower (and not before)', g['scarf'])
        # Shin Guards: a tackle that wins the ball knocks them down half as long (the same tackle, with and without)
        sh = await pg.evaluate("""(() => { const run = gid => { for (let n = 0; n < 60; n++) { __go({ seed: 300 + n, teams: [__T(gid), null] }); const G = wSC.G, L = wSC.L, i = 3, j = L.pl.findIndex(p => p.side === 1 && p.role === 'defender');
              __put(i, 50, 0); wSC.give(i); __put(j, 50.8, .3); const tk = G.stat[1].reduce((s, x) => s + x.tk, 0);
              for (let t = 0; t < 4 && wSC.phase === 'live'; t++) { wSC.tick(1 / 30); if (G.stat[1].reduce((s, x) => s + x.tk, 0) > tk) return { n, stun: Math.round(L.pl[i].stun * 1000) / 1000 }; } } return null; };
          return { off: run(null), on: run('sc_shins') }; })()""")
        check(sh['off'] and sh['on'] and sh['off']['stun'] == .35 and sh['on']['stun'] == .175, 'Shin Guards: a tackle that wins the ball knocks them down half as long', sh)

        # ---------- potions in the engine ----------
        pt = await pg.evaluate("""(() => { const out = {};
          __go(); out.none = [wSC.potion('draught', 3), wSC.bags];
          const a = wSC.simMatch({ seed: 21, skill: [1, 1] }), b = wSC.simMatch({ seed: 21, skill: [1, 1], bags: [null, null] });
          out.same = JSON.stringify([a.score, a.shots, a.passes, a.poss]) === JSON.stringify([b.score, b.shots, b.passes, b.poss]);
          __go({ bags: [null, null] }); const G = wSC.G, L = wSC.L, me = L.pl.find(p => p.side === 0 && p.role === 'midfielder');
          out.live = wSC.potion('sctonic', -1); __out(); out.ph = wSC.phase;
          me.sta = .4; out.draught = [wSC.potion('draught', me.ri), Math.round(me.sta * 100) / 100]; out.again = wSC.potion('sctonic', -1);
          G.half = 2; G.clock = G.plen * .9; G.score = [0, 1]; const k = L.pl.indexOf(me), p0 = wSC.pressK(k);
          __go({ bags: [null, null] }); const G2 = wSC.G; G2.half = 2; G2.clock = G2.plen * .9; G2.score = [0, 1]; __out(); const k2 = wSC.L.pl.findIndex(p => p.side === 0 && p.role === 'midfielder'), before = wSC.pressK(k2);
          out.tonic = [wSC.potion('sctonic', -1), before, wSC.pressK(k2), wSC.tonic(0)];
          // the cider: at half time only
          __go({ bags: [null, null] }); __out(); const q = wSC.L.pl.find(p => p.side === 0 && p.role === 'forward'); q.sta = .5; out.ciderNo = wSC.potion('sccider', q.ri);
          const G3 = wSC.G; G3.clock = G3.plen - .05; for (let t = 0; t < 600 && wSC.phase !== 'break'; t++) wSC.tick(1 / 30); q.sta = .5; out.cider = [wSC.phase, wSC.potion('sccider', q.ri), q.sta];
          // the grease: a sure first touch for a minute of play
          __go({ bags: [null, null] }); __out(); const gi = wSC.L.pl.findIndex(p => p.side === 0 && p.role === 'forward'), t0 = wSC.badTouch(gi);
          out.grease = [wSC.potion('scgrease', -1), t0, wSC.badTouch(gi), wSC.grease(0)]; wSC.L.t += 61; out.greaseOff = [wSC.grease(0), wSC.badTouch(gi)];
          out.log = wSC.pots.map(x => x.id); return out; })()""")
        check(pt['none'][0] != '' and pt['same'], 'a match without bags has no potions; with empty bags it plays exactly as without', pt)
        check('stoppage' in pt['live'] and pt['ph'] != 'live' and pt['draught'] == ['', 0.8] and 'One potion' in pt['again'], 'potions only at a stoppage, one a side a stoppage; the Stamina Draught gives two fifths of their stamina back', pt)
        check(pt['tonic'][0] == '' and pt['tonic'][1] > 0 and pt['tonic'][2] == 0 and pt['tonic'][3], 'a Steadying Tonic: no pressure on your side while it works', pt['tonic'])
        check('half time' in pt['ciderNo'] and pt['cider'] == ['break', '', 1], "Hogline's Hot Cider: at half time only, one player's legs all back", pt)
        check(pt['grease'][0] == '' and pt['grease'][1] > 0 and pt['grease'][2] == 0 and pt['greaseOff'][0] is False and pt['greaseOff'][1] > 0, 'Boot Grease: a sure first touch for a minute of play, then not', pt)
        # (phase 7's review) the Tonic and the Grease wear off as a shoot-out starts; the Cider is for half time, not the
        # break before extra time; Shin Guards' words are what they do
        rv = await pg.evaluate("""(() => { const out = {}; __go({ bags: [null, null] }); const G = wSC.G; G.half = 3; G.clock = G.etLen * .9; G.score = [1, 1]; __out();
          out.min = wSC.minute(); out.tonic = wSC.potion('sctonic', -1); const k = wSC.L.pl.findIndex(p => p.side === 0 && p.role === 'forward');
          G.clock = G.etLen - .05; for (let t = 0; t < 900 && wSC.phase !== 'so'; t++) { if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); wSC.tick(1 / 30); }
          out.so = [wSC.phase, wSC.tonic(0), wSC.pressK(k) > 0, wSC.grease(0)];
          // the break before extra time: no cider
          __go({ bags: [null, null] }); const H = wSC.G; H.half = 2; H.clock = H.plen - .05; H.score = [0, 0]; for (let t = 0; t < 900 && wSC.phase !== 'break'; t++) wSC.tick(1 / 30);
          const q = wSC.L.pl.find(p => p.side === 0 && p.role === 'forward'); q.sta = .5; out.etBreak = [wSC.phase, wSC.G.half, wSC.potion('sccider', q.ri)];
          out.cpu = (() => { __go({ bags: [null, { sccider: 1 }] }); const J = wSC.G; J.half = 2; J.clock = J.plen - .05; J.score = [0, 0]; for (let t = 0; t < 900 && wSC.phase !== 'break'; t++) wSC.tick(1 / 30); return wSC.pots.filter(x => x.id === 'sccider').length; })();
          out.shins = W_GEAR.sc_shins.desc; return out; })()""")
        check(rv['min'] >= 109 and rv['tonic'] == '' and rv['so'][0] == 'so' and rv['so'][1] is False and rv['so'][2] and rv['so'][3] is False, 'a Steadying Tonic given late in extra time wears off as the shoot-out starts (and so does Boot Grease)', rv)
        check(rv['etBreak'][0] == 'break' and rv['etBreak'][1] == 3 and 'half time' in rv['etBreak'][2] and rv['cpu'] == 0, "Hogline's Hot Cider is for half time only: not the break before extra time, for you or the CPU", rv)
        check('foul' not in rv['shins'], "Shin Guards' words are what they do: a tackle that takes the ball off them", rv['shins'])
        cpu = await pg.evaluate("""(() => { const out = { theirs: 0, mine: 0, why: true, ids: {} };
          for (let i = 0; i < 8; i++) { const s = wSC.simMatch({ seed: 40 + i, skill: [2, 1 + (i % 2)], bags: [null, { draught: 2, sctonic: 1, sccider: 1, scgrease: 1 }] });
            for (const x of s.pots) { if (x.side === 1) out.theirs++; else out.mine++; out.why = out.why && !!x.why; out.ids[x.id] = (out.ids[x.id] || 0) + 1; } }
          return out; })()""")
        check(cpu['theirs'] >= 6 and cpu['mine'] == 0 and cpu['why'] and len(cpu['ids']) >= 3, 'a CPU with a bag gives potions at its skill, each with a reason; a side whose bag is the page\'s never does', cpu)

        # ---------- the Realm ----------
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        await pg.evaluate(HELP)
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); (() => { for (const kind of ['golem', 'elf', 'ogre', 'harpy']) if (wRoster().length < 6) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern')); WG.pitch = null; wElevenSync(); wSave(); })()")
        rg = await pg.evaluate("""(() => { const ids = Object.keys(W_GEAR).filter(k => W_GEAR[k].sport === 'pitch'), store = ['sc_spikes', 'sc_laced', 'sc_shins', 'sctonic', 'sccider', 'scgrease', 'draught'];
          const chest = ['sc_mittens', 'sc_armband', 'sc_scarf'].every(id => Object.values(DB.chests).some(c => c.items && c.items[id]));
          const K = DB.chars.gk_sheet; return { ids, pitch: store.filter(id => !(DB.shops.pitch || {})[id]), rime: store.slice(0, 6).filter(id => !DB.shops.rime[id]), chest, shop: K.shop, kit: K.topics.kit && K.topics.kit.act, job: /KIT/.test(K.topics.job.t),
            items: ['sctonic', 'sccider', 'scgrease'].every(id => DB.items[id] && DB.items[id].price > 0), draught: wPotionSports('draught').includes('pitch') }; })()""")
        check(len(rg['ids']) == 6 and rg['pitch'] == [] and rg['rime'] == [] and rg['chest'] and rg['shop'] == 'pitch' and rg['kit'] == 'shop' and rg['job'] and rg['items'] and rg['draught'],
              "six pieces of soccer gear: three at Sister Hogline's stall (her KIT) and the Rimewatch store, three in chests; the soccer potions on sale", rg)
        # a piece worn reaches the engine (not the ratings); it can't change mid-match
        wr = await pg.evaluate("""(() => { const p = wRoster()[1], before = JSON.stringify(wPitchPlayer(p).r), sc = JSON.stringify(p.sc); wAddItem('sc_spikes', 1); const on = wGearPutOn(p.id, 'sc_spikes'); const m = wPitchPlayer(p);
          WG.dayAbs++; wAddItem('sc_laced', 1); const why = wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); const T = wSC.G.teams[0], ri = WG.scg.live.world.ids.indexOf(p.id);
          const mid = wGearPutOn(p.id, 'sc_laced'), off = wGearTakeOff(p.id, 'pitch'); const bags = wSC.bags;
          return { on, gear: m.gear, same: JSON.stringify(m.r) === before && JSON.stringify(p.sc) === sc, gx: T.roster[ri].gx, mid, off, why, bags, theirs: wPitchBagTheirs(wBallTier('local')) }; })()""")
        check(wr['on'] == '' and wr['gear']['id'] == 'sc_spikes' and wr['same'] and wr['gx'] == {'grip': 0.08}, 'a piece worn reaches the engine as its effects, through the player, and the ratings stay the player\'s own', wr)
        check('match is on' in wr['mid'] and 'match is on' in wr['off'], 'gear can\'t be changed while a soccer match is on', wr)
        check(wr['why'] == '' and wr['bags'][0] is None and wr['bags'][1] == wr['theirs'], 'a real match: their bag by tier goes in, and yours stays your own', wr)
        # Manage never opens your bag; their bench gives with reasons, in This match
        mg = await pg.evaluate("""(() => { wAddItem('draught', 2); wAddItem('sctonic', 1); const before = JSON.stringify(wMatchBag('pitch'));
          for (let t = 0; t < 30 * 1200 && wSC.phase !== 'over'; t++) { wSC.tick(1 / 30); }
          const G = wSC.G, mine = (G.pots || []).filter(x => x.side === 0).length, theirs = (G.pots || []).filter(x => x.side === 1);
          const log = wPitchLogHTML(); document.querySelectorAll('#wPitchOk').forEach(x => x.click()); wLeavePitch();
          return { mine, theirs: theirs.length, why: theirs.every(x => x.why), same: JSON.stringify(wMatchBag('pitch')) === before, log: theirs.length ? log.includes('⚗') : true }; })()""")
        check(mg['mine'] == 0 and mg['same'] and mg['why'] and mg['log'], 'Manage: your coaches never open your bag; theirs gives with its reasons, in This match', mg)
        sm = await pg.evaluate("""(() => { WG.dayAbs++; const before = JSON.stringify(wMatchBag('pitch')); const why = wStartPitch({ club: 'local', how: 'sim' }); document.querySelectorAll('#wPitchOk').forEach(x => x.click());
          return { why, same: JSON.stringify(wMatchBag('pitch')) === before }; })()""")
        check(sm['why'] == '' and sm['same'], 'Simulate leaves your bag alone', sm)

        # the Bag row: Play, at a stoppage, from your bag; then a reload: the saved bag and the saved match agree
        bg = await pg.evaluate("""(() => { WG.dayAbs++; wStartPitch({ club: 'local', how: 'play' }); wSC.pause(true); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30);
          const n0 = WG.items.draught || 0, me = wSC.L.pl.find(p => p.side === 0 && p.role === 'midfielder'); me.sta = .3; wPitchRows(true); const rowLive = !document.getElementById('wPitchBagRow').hidden, dis = document.querySelector('[data-scuse="draught"]').disabled;
          __out(); wPitchRows(true); const sel = document.querySelector('[data-scwho="draught"]'); if (sel) sel.value = String(me.ri); document.querySelector('[data-scuse="draught"]').click();
          return { rowLive, dis, n0, n1: WG.items.draught || 0, sta: Math.round(me.sta * 100) / 100, pots: wSC.pots.length, snapPots: WG.scg.live.snap.G.pots.length }; })()""")
        await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'"); await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
        rl = await pg.evaluate("""(() => { wStart(wLoadSave()); const S = WG.scg.live.snap; return { items: WG.items.draught || 0, pots: S.G.pots.length, sta: Math.round(S.L.pl.find(p => p.side === 0 && p.role === 'midfielder').sta * 100) / 100 }; })()""")
        check(bg['rowLive'] and bg['dis'] and bg['n1'] == bg['n0'] - 1 and bg['sta'] == .7 and bg['pots'] == 1 and bg['snapPots'] == 1, 'the Bag row: shut in play, at a stoppage it gives from your bag (out of the bag, into the match)', bg)
        check(rl['items'] == bg['n1'] and rl['pots'] == 1 and rl['sta'] == .7, 'after a reload, the saved bag and the saved match agree', rl)
        # a match saved before bags came in gets them on Resume
        ob = await pg.evaluate("""(() => { const S = WG.scg.live.snap; delete S.G.bags; delete S.G.pots; wResumePitch(); wSC.pause(true); const b = wSC.bags; const out = { bags: b, pots: wSC.pots.length };
          for (let t = 0; t < 30 * 600 && wSC.phase !== 'over'; t++) { if (wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); if (wSC.subCard) wSC.subChoose(null); const so = wSC.so; if (so && so.wait) wSC.soPick(so.wait === 'kick' ? { aim: 'left' } : { dive: 'right' }); wSC.tick(1 / 30); }
          document.querySelectorAll('#wPitchOk').forEach(x => x.click()); wLeavePitch(); return out; })()""")
        check(ob['bags'] and ob['bags'][0] is None and ob['bags'][1] and ob['pots'] == 0, 'a match saved before bags came in is resumed with them (theirs by tier, yours the page\'s)', ob)
        # an old save: no soccer gear, no soccer items: fine
        os_ = await pg.evaluate("""(() => { const raw = JSON.parse(localStorage.getItem(wSaveKey())); const strip = o => { if (!o || typeof o !== 'object') return; if (Array.isArray(o)) return o.forEach(strip); if (o.gear && o.gear.pitch) delete o.gear.pitch; for (const k in o) strip(o[k]); };
          strip(raw); try { wStart(raw); } catch (e) { return { err: String(e) }; } const p = wRoster()[1]; return { err: '', gear: wGearOf(p, 'pitch'), m: !!wPitchPlayer(p), bag: wMatchBag('pitch').length >= 0 }; })()""")
        check(os_['err'] == '' and os_['gear'] is None and os_['m'], 'an old save without soccer gear loads, and its players play without', os_)

        # How to play
        hp = await pg.evaluate("(() => { renderHelp(); const a = document.getElementById('wPitchHowKit'), b = document.getElementById('wHelpPitchKit'); return [a ? a.textContent : '', b ? b.textContent : '']; })()")
        check(all(w in hp[0] for w in ('Spiked Boots', 'Shin Guards', "Keeper's Mittens", 'Lucky Scarf', 'Steadying Tonic', 'Hot Cider', 'Boot Grease', 'Simulate')) and 'gear' in hp[1] and 'potion' in hp[1], 'How to play: soccer gear and potions in plain words', hp)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
