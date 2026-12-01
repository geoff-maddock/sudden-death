# Realm pitch stars (issue #122, phase 9): superstars at the Hoarfrost Pitch. Each of the six superstars has a soccer
# kind: ratings of its own (not an average player's), a size and a nerve, two attacking and two defending powers (one
# defending one a curse) and an ultimate, every id its own across soccer and every other engine's powers and stars;
# each works in a match (its power cast, its curse landed, its ultimate on). In the Realm a superstar made now plays as
# its kind (its soccer ratings from its kind, marked), one from an older save is made again from its kind once, and in
# a match it brings its own powers and is drawn as itself; a redeemed Umbral champion plays as its league kind, with
# that kind's powers. How to play has the superstars. Asserts; exits nonzero on failure.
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

STARS = ['phoenix', 'kraken', 'behemoth', 'djinn', 'hydra', 'frostwyrm']
HELP = r"""
// a side with the star at index 1 (a spider in goal), its powers the first of each pair or the second
window.__T = (k, alt) => ({ name: 'Us', roster: ['spider', k, 'werewolf', 'kobold', 'vampire', 'gorgon', 'harpy', 'lich', 'troll', 'ogre', 'elf', 'goblin', 'zombie'].map((kind, i) => ({ n: kind + i, kind, num: i + 1, r: i === 1 ? { keep: 1 } : {}, pw: { att: alt || 0, def: alt || 0 } })) });
window.__go = (o) => { wSC.pause(true); wSC.start(Object.assign({ seed: 11, skill: [1, 0], mode: 'watch', powers: true }, o || {})); for (let t = 0; t < 400 && wSC.phase !== 'live'; t++) wSC.tick(1 / 30); return wSC.phase; };
window.__clear = () => { const G = wSC.G; G.fxs = []; G.curses = []; G.flow = [8, 8]; wSC.fxNow(); };
window.__put = (i, x, y) => { const p = wSC.L.pl[i]; p.x = x; p.y = y; p.vx = p.vy = 0; p.stun = 0; p.cd = 0; p.act = ''; return p; };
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

        # ---------- the tables ----------
        tb = await pg.evaluate(f"""(() => {{ const out = {{}};
          for (const k of {json.dumps(STARS)}) {{ const r = wSC.kinds[k], P = wSC.pows[k], U = wSC.ult[k], ids = P ? P.att.concat(P.def).map(x => x.id).concat(U ? [U.id] : []) : [];
            out[k] = {{ fig: wSC.figKnows(k), row: !!r && r.length === 9 && r.join() !== wSC.kinds._.join(), size: wSC.sizes[k], nerve: wSC.nerves[k], att: P ? P.att.length : 0, def: P ? P.def.length : 0, curses: P ? P.def.filter(x => x.curse).length : 0,
              ult: !!U && !!U.n && !!U.desc, desc: P ? P.att.concat(P.def).every(x => x.n && x.desc && x.cost > 0) : false, sc: ids.every(id => /sc$/.test(id)), star: W_STARS.some(s => s.kind === k) }}; }}
          return out; }})()""")
        for k, v in tb.items():
            check(v['fig'] and v['row'] and v['size'] and v['nerve'] and v['att'] == 2 and v['def'] == 2 and v['curses'] == 1 and v['ult'] and v['desc'] and v['sc'] and v['star'],
                  f'{k}: drawn as itself, a soccer kind of its own (ratings, size, nerve), two attacking and two defending powers (one a curse) and an ultimate, every id ending in sc', v)
        # every id its own: soccer's own powers, ultimates and situation powers, and every other engine's powers and stars
        ids = await pg.evaluate("""(() => { const mine = []; for (const k in wSC.pows) for (const r of ['att', 'def']) for (const P of wSC.pows[k][r]) mine.push(P.id); for (const k in wSC.ult) mine.push(wSC.ult[k].id); mine.push(...Object.keys(wSC.sit));
          const dup = mine.filter((id, i) => mine.indexOf(id) !== i), stars = new Set(); const STAR = new Set(W_STARS.map(s => s.kind)), theirs = new Set(), theirStars = new Set();
          const walk = (o, d, star) => { if (!o || typeof o !== 'object' || d > 5) return; if (Array.isArray(o)) return o.forEach(x => walk(x, d + 1, star)); if (typeof o.id === 'string' && (o.n || o.name) && (o.desc || o.fx)) { theirs.add(o.id); if (star) theirStars.add(o.id); } for (const k in o) if (k !== 'fx') walk(o[k], d + 1, star || STAR.has(k)); };
          for (const [k, E] of Object.entries(W_ENGINES)) { if (k === 'pitch') continue; for (const key of Object.keys(E.api)) { let v; try { v = E.api[key]; } catch (e) { continue; } if (v && typeof v === 'object' && /pow|ult|sit|book|star/i.test(key)) walk(v, 0, false); } }
          const myStars = []; for (const k of STAR) { const P = wSC.pows[k]; if (P) myStars.push(...P.att.concat(P.def).map(x => x.id), wSC.ult[k].id); }
          return { n: mine.length, dup, theirN: theirs.size, starsVsAll: myStars.filter(id => theirs.has(id)), allVsTheirStars: mine.filter(id => theirStars.has(id)) }; })()""")
        check(ids['dup'] == [] and ids['n'] > 100, "every soccer power, ultimate and situation id is its own", ids)
        check(ids['theirN'] > 300 and ids['starsVsAll'] == [] and ids['allVsTheirStars'] == [], "no soccer superstar id is any other engine's power, and no soccer id is any other engine's superstar power", ids)

        # ---------- each works in a match: its power, its curse, its ultimate ----------
        wk = await pg.evaluate(f"""(() => {{ const out = {{}};
          for (const k of {json.dumps(STARS)}) {{ const o = out[k] = {{}};
            __go({{ teams: [__T(k), null] }}); __clear(); const G = wSC.G, L = wSC.L, i = L.pl.findIndex(p => p.side === 0 && p.kind === k);
            // (its ratings are its own kind's: the keeping set down to 1 by the test's side, so it stays out of goal)
            const rr = Object.assign({{}}, G.teams[0].roster[L.pl[i].ri].r), rk = Object.assign(wSC.rate(k), {{ keep: 1 }}); o.r = JSON.stringify(rr) === JSON.stringify(rk);
            __put(i, 50, 0); wSC.give(i); const P = wSC.pows[k].att[0]; o.att = wSC.cast(0, i); o.fx = G.fxs.map(e => e.id);
            o.changed = ['shot', 'aim', 'spd', 'guard', 'touch', 'head', 'reach', 'leech'].some(f => wSC.fxOf(i, f) !== wSC.fx0[f]) || ['safe', 'blind', 'slow', 'tire', 'head', 'aim', 'cut', 'tk', 'wild', 'save'].some(f => wSC.fx(0, f) !== wSC.fx0[f]);
            // the curse: their player with the ball beside the star (the star's side defending)
            __clear(); const d = wSC.pows[k].def.findIndex(x => x.curse); __go({{ teams: [__T(k, d), null] }}); __clear(); const L2 = wSC.L, i2 = L2.pl.findIndex(p => p.side === 0 && p.kind === k), j = L2.pl.findIndex(p => p.side === 1 && p.role === 'forward');
            __put(i2, 40, 0); __put(j, 42, 0); wSC.give(j); o.curse = wSC.cast(0, i2); o.cursed = (wSC.curses[0] || {{}}).w || '';
            // the ultimate
            const G2 = wSC.G; G2.fxs = []; G2.song[0] = 100; G2.ultUsed[0] = false; o.ult = wSC.castUlt(0, i2); o.ultOn = G2.fxs.some(e => e.k === 'ult' && e.id === wSC.ult[k].id);
            // and a whole match, powers on, with the star in it
            const s = wSC.simMatch({{ seed: 70, skill: [1, 1], powers: true, teams: [__T(k), null] }}); o.played = !!s && s.box[0].some(b => b.n === k + '1');
          }}
          return out; }})()""")
        for k, o in wk.items():
            check(o['r'] and o['att'] == '' and o['changed'] and o['curse'] == '' and o['cursed'] and o['ult'] == '' and o['ultOn'] and o['played'],
                  f'{k}: in a match its attacking power works, its curse lands on the player it marks, its ultimate goes on, and it plays a whole match', o)

        # ---------- the Realm ----------
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
        await pg.evaluate(HELP)
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); (() => { for (const kind of ['golem', 'elf', 'ogre', 'harpy']) if (wRoster().length < 6) wAddPlayer(wMakePlayer({ kind, lvl: 2 }, 'tavern')); wSave(); })()")
        # a superstar made now: soccer ratings from its kind, marked; on your eleven it plays as its kind, with its powers, drawn as itself
        st = await pg.evaluate("""(() => { const p = wMakePlayer({ kind: 'phoenix', lvl: 2 }, 'tavern'); wAddPlayer(p); WG.pitch = null; wElevenSync(); const C = WG.pitch, inXi = C.xi.includes(p.id);
          if (!inXi) { const k = C.xi.findIndex((x, i) => i > 0); wElevenSetSpot(p.id, String(k > 0 ? k : 9)); } const b = p.sc, row = wSC.rate('phoenix');
          WG.dayAbs++; const why = wStartPitch({ club: 'local', how: 'manage' }); wSC.pause(true); const G = wSC.G, ri = WG.scg.live.world.ids.indexOf(p.id), i = wSC.L.pl.findIndex(q => q.side === 0 && q.ri === ri);
          const m = G.teams[0].roster[ri], opt = i >= 0 ? wSC.powOpt(0, i) : null; let drawn = true; try { wSC.render(); } catch (e) { drawn = String(e); }
          const out = { st: b.st, shoot: b.shoot, rowShoot: row.shoot, why, kind: m && m.kind, mr: m && m.r.shoot, onPitch: i >= 0, pow: opt && opt.id, ult: wSC.ultOpts(0).some(o => o.i === i && o.id === wSC.ult.phoenix.id), drawn };
          wPitchLeaveGame(); return out; })()""")
        check(st['st'] == 1 and abs(st['shoot'] - st['rowShoot']) <= 2, 'a superstar made now gets soccer ratings from its own kind (marked as made)', st)
        check(st['why'] == '' and st['kind'] == 'phoenix' and st['onPitch'] and st['mr'] == st['shoot'] and st['pow'] in ('flameshotsc', 'ashcloudsc') and st['ult'] and st['drawn'] is True,
              'on your eleven a superstar plays as its kind: its ratings, its own powers and ultimate, drawn as itself', st)
        # an older save: a superstar seeded as an average player is made again from its kind, once
        old = await pg.evaluate("""(() => { const p = wRoster().find(q => q.kind === 'phoenix'); p.sc = { lv: 1, got: {} }; for (const s of wSC.stats) p.sc[s] = 6; WG.pitch.mine = true; const xi = JSON.stringify(WG.pitch.xi); wSave();
          wStart(wLoadSave()); const q = wRoster().find(x => x.kind === 'phoenix'), a = JSON.stringify(q.sc), mine = JSON.stringify(WG.pitch.xi) === xi; wSave(); wStart(wLoadSave()); const r = wRoster().find(x => x.kind === 'phoenix');
          return { st: q.sc.st, shoot: q.sc.shoot, pace: q.sc.pace, again: JSON.stringify(r.sc) === a, mine }; })()""")
        check(old['st'] == 1 and old['shoot'] >= 9 and old['pace'] >= 8 and old['again'] and old['mine'], "a superstar from an older save (an average player's ratings) is made again from its kind, once, and an eleven you set yourself is left alone", old)
        # a redeemed Umbral champion plays as its league kind, with that kind's powers
        rd = await pg.evaluate("""(() => { const champ = Object.keys(W_UMB9).find(c => W_UMB9[c].home === 'rink'), p = wUmbStarMake(champ, 2); if (!p) return { none: true }; wAddPlayer(p);
          const m = wPitchPlayer(p); return { star: p.star, kind: p.kind, league: Object.keys(wSC.kinds).includes(p.kind) && !W_STARS.some(s => s.kind === p.kind), pw: m.pw, pows: !!wSC.pows[p.kind], ult: wSC.ult[p.kind] && wSC.ult[p.kind].id }; })()""")
        check(not rd.get('none') and rd['star'] and rd['league'] and rd['pw'] and rd['pows'] and rd['ult'], "a redeemed Umbral champion plays at the Pitch as its league kind, with that kind's powers and ultimate", rd)

        # (phase 9's rework) the coach weighs each spot by how much it moves results: a Kraken (the best keeper there is, its
        # keeping set to the cap so a golem's random point can't tie it)
        # goes in goal; a power that cuts by half is strong, not total (a straight scale had clipped it to nothing: legs
        # that never tired, a keeper never set, and those outweighed every superstar)
        rw = await pg.evaluate("""(() => { const p = wMakePlayer({ kind: 'kraken', lvl: 2 }, 'tavern'); while (wRoster().length >= W_PARTY.max) wRelease(wRoster().find(q => q.kind !== 'phoenix').id); wAddPlayer(p); p.sc.keep = wScCap(); for (const q of wRoster()) if (q !== p && q.sc && q.sc.keep >= p.sc.keep) q.sc.keep = p.sc.keep - 1; WG.pitch = null; wElevenSync(); const gk = WG.pitch.xi[0] === p.id;
          wSC.start({ seed: 3, powers: true }); const G = wSC.G; G.fxs = [{ side: 0, k: 'pow', id: 'regenerate', n: 'Regenerate', i: -1, ri: -1, t: 9 }]; wSC.fxNow(); const tire = wSC.fx(0, 'tire');
          G.fxs = [{ side: 0, k: 'pow', id: 'stare', n: 'Stare', i: -1, ri: -1, t: 9 }]; wSC.fxNow(); const blind = wSC.fx(0, 'blind'); return { gk, tire, blind }; })()""")
        check(rw['gk'], 'the coach puts a Kraken in goal: the keeper\'s spot is weighed by how much it moves results', rw)
        # (phase 9's review) a superstar's power stays within the shared rules: Fire Wings is hard to tackle, not untouchable,
        # and fast, not twice as fast; a big boost is capped (Venom Spit's tiring, Three Heads' headers); a star's defending
        # power lasts half as long again and runs down while its side has the ball too; "in open play" leaves a direct
        # free kick alone
        rv = await pg.evaluate("""(() => { const out = {};
          __go({ teams: [__T('phoenix', 1), null] }); __clear(); let L = wSC.L, i = L.pl.findIndex(p => p.side === 0 && p.kind === 'phoenix'); __put(i, 50, 0); wSC.give(i); wSC.cast(0, i); out.fire = [wSC.fxOf(i, 'guard'), wSC.fxOf(i, 'spd')];
          __go({ teams: [__T('hydra'), null] }); __clear(); L = wSC.L; i = L.pl.findIndex(p => p.side === 0 && p.kind === 'hydra'); __put(i, 50, 0); wSC.give(i); wSC.cast(0, i); out.heads = wSC.fx(0, 'head');
          __go({ teams: [__T('hydra'), null] }); __clear(); L = wSC.L; i = L.pl.findIndex(p => p.side === 0 && p.kind === 'hydra'); let j = L.pl.findIndex(p => p.side === 1 && p.role === 'forward'); __put(i, 40, 0); __put(j, 42, 0); wSC.give(j);
          wSC.cast(0, wSC.L.pl.findIndex(p => p.side === 0 && p.kind === 'hydra')); const t = (wSC.curses[0] || {}).i; out.venom = t != null ? wSC.fxOf(t, 'tire') : null;
          __go({ teams: [__T('kraken'), null] }); __clear(); L = wSC.L; i = L.pl.findIndex(p => p.side === 0 && p.kind === 'kraken'); j = L.pl.findIndex(p => p.side === 1 && p.role === 'forward'); wSC.give(j); wSC.cast(0, i); const e = wSC.G.fxs[0] || {}; out.t0 = e.t;
          wSC.give(L.pl.findIndex(p => p.side === 0 && p.role === 'midfielder')); for (let n = 0; n < 30 && wSC.phase === 'live'; n++) wSC.tick(1 / 30); out.t1 = (wSC.G.fxs[0] || {}).t;
          __go({ teams: [__T('lich'), null] }); __clear(); const G = wSC.G; L = wSC.L; j = L.pl.findIndex(p => p.side === 1 && p.role === 'forward'); __put(j, wSC.goalX(1) - wSC.dir(1) * 20, 0); wSC.give(j);
          G.poss = 0; G.song[0] = 100; G.ultUsed[0] = false; wSC.castUlt(0, L.pl.findIndex(p => p.side === 0 && p.kind === 'lich')); out.wall = [wSC.shotOdds(j, 'shot').q, wSC.shotOdds(j, 'fk').q];
          return out; })()""")
        check(rv['fire'][0] > -1 and rv['fire'][1] <= 1.35, 'Fire Wings: hard to knock off the ball, not untouchable, and fast within reason', rv)
        check(rv['heads'] <= 2.5 and rv['venom'] is not None and rv['venom'] <= 2.2, 'a big boost is capped: Three Heads\' headers, Venom Spit\'s tiring', rv)
        check(abs(rv['t0'] - 24) < 1e-6 and rv['t1'] < rv['t0'] - .5, "a superstar's defending power lasts half as long again, and runs down while its side has the ball too", rv)
        check(rv['wall'][0] < .03 and rv['wall'][1] > .03, '"in open play": Grave Wall stops shots, not a direct free kick', rv)
        check(.1 < rw['tire'] < .3 and .07 < rw['blind'] < .2, 'a power that halves the tiring, or a stare, is strong but not total (a multiplied effect grows to a power, not to the floor)', rw)
        hp = await pg.evaluate("(() => { renderHelp(); const a = document.getElementById('wPitchHowStars'), b = document.getElementById('wHelpPitchStars'); return [a ? a.textContent : '', b ? b.textContent : '']; })()")
        check(all(w in hp[0] for w in ('Phoenix', 'Kraken', 'Behemoth', 'Djinn', 'Hydra', 'Rebirth', 'Blizzard')) and 'Superstars' in hp[1], "How to play: each superstar's game at the Pitch", hp)
        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
