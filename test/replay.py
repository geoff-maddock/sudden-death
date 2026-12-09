# The replay of the play of the game (issue #126, phase 3; ui/fight/replay-view.js). A fight won by clicking a card
# plays the replay before the reward panel (the panel waits, saved with rpWait), with its caption, then opens the panel;
# the live B and RUN are the same after it as before, and B is the live fight's between frames. A click, Space and Esc
# each skip it (Esc doesn't pause); the pause menu (P or the Pause button) and a coach's note keep their own keys and
# clicks, the replay standing still while paused; the animation state comes back with exactly the keys it had. A reload during it plays it again on the fresh page, then the panel. In each of the
# ten sports the play of the game replays, 3 to 5 seconds long, the late moments (a field goal, a stone, a round, a
# hole) shown from the record, with no page errors; enemies that join during the card (the cube's split) are drawn. With SET.replay false there is no replay, and LAB never replays.
# Screenshots (looked at, not asserted): /tmp/rp_<sport>.png mid-play at desktop width, /tmp/rp_phone_<sport>.png at
# phone width, /tmp/rp_pre.png the field before the play. Wall-clock length is printed, not asserted (frame timing);
# the replay's set length is asserted. Asserts; exits nonzero on failure.
import asyncio, json, sys, os, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

SETUP = """window.T = (sport, ids, hp) => {
  newRun('ironmaw', [0, 3, 4]); RUN.path = []; beginFight({ ids: ids || ['lb'], type: 'normal', sport }); A.banner = null;
  B.sp = null; B.enemies.forEach(e => { delete e.sp; e.hp = e.max = hp || 500; e.st.stun = 1; });
  B.energy = 9; B.hand = []; B.draw = []; B.discard = [];
};
window.P = (id, o = {}) => { const c = mkCard(id); if (o.up) c.up = 1; if (o.sk) c.sk = 1; B.hand.push(c); B.energy = 9;
  B.P.st.str = o.str || 0; if (!o.str) delete B.P.st.str; if (o.dex) B.P.st.dex = o.dex;
  playCard(B.hand.length - 1, o.ti == null ? 0 : o.ti); return c; };
window.E = () => { for (const s of endTurn()) s(); };
// the final whistle, as the scene would reach it: the rest of the enemies down, then finishFight
window.WIN = () => { B.enemies.forEach(e => { if (!e.dead) { e.hp = 0; e.dead = true; } }); if (!B.over) { B.over = 'win'; B.phase = 'done'; sportFinal(); } consumeFx(); renderFightHUD(); finishFight(); };
// the live state, without its animation queue
window.LIVE = () => JSON.stringify([JSON.parse(JSON.stringify(B, (k, v) => k === 'fx' ? undefined : v)), JSON.parse(JSON.stringify(RUN, (k, v) => k === 'rpWait' ? undefined : v))]);
0"""
# each sport's play of the game (as test/potg.py plays them); late: scored after its card
SPORTS = [
    ('baseball', "T('baseball', ['skelss', 'lb']); B.sc.bases = [1, 1, 1]; P('kob_heat', { up: 1, str: 14, ti: 1 });", False),
    ('football', "T('football'); B.yards = 50; P('hold'); P('kob_heat', { str: 2 }); E();", True),
    ('hockey', "T('hockey'); P('kob_heat', { str: 12 });", False),
    ('basketball', "T('basketball'); P('kob_heat', { sk: 1, str: 3 });", False),
    ('jousting', "T('jousting'); P('kob_heat', { str: 3 });", False),
    ('curling', "T('curling'); P('gob_smoke', { dex: 10 }); P('hold', { dex: 10 }); E();", True),
    ('bowling', "T('bowling', ['lb'], 5); B.nStart = 1; P('wlf_pack');", False),
    ('boxing', "T('boxing'); P('check'); P('kob_heat', { str: 6 }); E();", True),
    ('golf', "T('golf', ['lb'], 20); P('kob_heat', { str: 12 });", True),
    ('soccer', "T('soccer'); B.sc.passes = 3; P('kob_heat', { str: 2 });", False),
]
PANEL = "!RPLAY && UI.view === 'panel' && !!document.querySelector('#v-panel .potg')"

async def new_page(ctx, errs):
    pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.replay = true;" + SETUP)
    return pg

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width': 1300, 'height': 950})
        errs = []; pg = await new_page(ctx, errs)

        # a won fight, by clicking the card: the replay plays, then the panel opens
        await pg.evaluate("""(() => { T('baseball', ['lb'], 12); B.enemies[0].st = {}; RUN.pending = { ids: ['lb'], type: 'normal', sport: 'baseball' };
          B.sc.bases = [1, 1, 1]; B.hand = [mkCard('kob_heat')]; B.P.st.str = 14; renderFightHUD(); selectCard(0); })()""")
        await pg.wait_for_function("!!RPLAY", timeout=10000)
        t0 = time.time()
        r = await pg.evaluate("""(() => { window.__liveB = B; window.__live = LIVE(); const cap = document.getElementById('rpcap');
          return { wait: RUN.panel && RUN.panel.rpWait, panelHidden: document.getElementById('v-panel').hidden, view: UI.view, cap: cap && !cap.hidden && cap.textContent,
            card: RUN.panel.potg.card, len: RPLAY.len, dock: getComputedStyle(document.querySelector('#v-fight .dock')).visibility }; })()""")
        check(r['wait'] == 1 and r['panelHidden'] and r['view'] == 'fight', 'after the final whistle the replay plays on the field, and the saved panel waits for it', r)
        check(bool(r['cap']) and 'Play of the game' in r['cap'] and r['card'] in r['cap'] and 'a grand slam' in r['cap'], 'the caption names the play of the game, its card and what it did', r['cap'])
        check(r['dock'] == 'hidden', 'the hand and controls are out of the way during the replay', r['dock'])
        rc = await pg.evaluate("(() => { const c = document.getElementById('rpcap').getBoundingClientRect(), s = document.getElementById('cv').getBoundingClientRect(); return { under: c.top >= s.bottom - 1, cap: [Math.round(c.top), Math.round(c.bottom)], field: [Math.round(s.top), Math.round(s.bottom)] }; })()")
        check(rc['under'], 'the caption sits under the field, covering no player or HP bar', rc)
        await pg.wait_for_function("RPLAY && A.t - RPLAY.t0 > .4"); await pg.screenshot(path='/tmp/rp_pre.png')
        await pg.wait_for_function("RPLAY && RPLAY.step === 1")
        mid = await pg.evaluate("[B === window.__liveB, RPLAY.b !== B, RPLAY.b.enemies[0].dead]")
        check(mid[0] and mid[1], 'between frames B is the live fight; the replay draws its own state', mid)
        await pg.wait_for_function(PANEL, timeout=10000)
        took = time.time() - t0
        after = await pg.evaluate("[LIVE() === window.__live, RUN.panel.rpWait, B === window.__liveB]")
        print(f'  (the replay took {took:.1f} s of wall time, set to {r["len"]} s)')
        check(after[0] and after[2], 'the live B and RUN are the same after the replay as before it', after)
        check(after[1] is None, 'then the reward panel opens, and it no longer waits', after)

        # skipping: a click, Space and Esc (which doesn't open the pause menu)
        for how in ['click', 'Space', 'Escape']:
            await pg.evaluate("RUN && (RUN.panel = null); " + SPORTS[2][1] + " WIN();")
            await pg.wait_for_function("!!RPLAY && RPLAY.step === 0")
            if how == 'click': await pg.mouse.click(650, 300)
            else: await pg.keyboard.press(how)
            await pg.wait_for_function(PANEL, timeout=3000)
            r = await pg.evaluate("[!!RPLAY, UI.view, !!(document.getElementById('pause') && !document.getElementById('pause').hidden), UI.paused || false, RUN.panel.rpWait]")
            check(r == [False, 'panel', False, False, None], f'{how} skips the replay straight to the reward panel' + (' (and does not pause)' if how == 'Escape' else ''), r)

        # the pause menu works during a replay: P pauses it (frozen), and Esc or Resume close the pause without skipping it
        FRAMES = "new Promise(r => { let n = 0; const f = () => ++n >= 12 ? r() : requestAnimationFrame(f); requestAnimationFrame(f); })"
        await pg.evaluate("RUN && (RUN.panel = null); " + SPORTS[2][1] + " WIN();")
        await pg.wait_for_function("!!RPLAY && RPLAY.step === 0")
        for close in ['Escape', '#pResume']:
            if close == 'Escape': await pg.keyboard.press('p')
            else: await pg.click('#bPause')
            await pg.wait_for_function("UI.paused === true && !document.getElementById('pause').hidden")
            t1 = await pg.evaluate("A.t - RPLAY.t0"); await pg.evaluate(FRAMES); t2 = await pg.evaluate("A.t - RPLAY.t0")
            check(t1 == t2, ('P' if close == 'Escape' else 'The Pause button') + ' pauses during the replay, and the replay stands still', [t1, t2])
            if close == 'Escape': await pg.keyboard.press('Escape')
            else: await pg.click(close)
            await pg.wait_for_function("UI.paused === false")
            r = await pg.evaluate("[!!RPLAY, UI.view, document.getElementById('pause').hidden, document.getElementById('v-panel').hidden]")
            check(r == [True, 'fight', True, True], f'{"Esc" if close == "Escape" else "Resume"} closes the pause menu and the replay carries on (not skipped)', r)
        await pg.wait_for_function(PANEL, timeout=10000)
        check(await pg.evaluate("!UI.paused && document.getElementById('pause').hidden"), 'the replay ends on the reward panel, with no pause menu left open')
        # a coach's note up during the replay: "Got it" closes the note and doesn't skip
        await pg.evaluate("RUN && (RUN.panel = null); " + SPORTS[2][1] + " WIN(); SET.tips = true; const id = Object.keys(TIPS)[0]; TIPS_SEEN.splice(TIPS_SEEN.indexOf(id), 1); tip(id);")
        await pg.wait_for_function("!!RPLAY && !document.getElementById('coach').hidden")
        await pg.click('#cOk')
        r = await pg.evaluate("[document.getElementById('coach').hidden, !!RPLAY, UI.view]")
        check(r == [True, True, 'fight'], '"Got it" on a coach\'s note closes the note, and the replay carries on', r)
        await pg.wait_for_function(PANEL, timeout=10000)
        # the animation state comes back as it was: keys it didn't have before are gone again
        # (the keys made as they're needed, taken away just before the final whistle; A.runs and A.vfx always exist)
        await pg.evaluate("RUN && (RUN.panel = null); " + SPORTS[2][1] + " B.enemies.forEach(e => { e.hp = 0; e.dead = true; }); B.over = 'win'; B.phase = 'done'; sportFinal(); consumeFx(); renderFightHUD();"
                          + " for (const k of ['lamp', 'momX', 'momT', 'momUp', 'scoreFlash', 'crowd', 'spops', 'skyT']) delete A[k]; window.__akeys = Object.keys(A).filter(k => k !== 't' && k !== 'swirl').sort(); finishFight();")
        await pg.wait_for_function("!!RPLAY"); await pg.wait_for_function(PANEL, timeout=10000)
        r = await pg.evaluate("(() => { const now = Object.keys(A).filter(k => k !== 't' && k !== 'swirl').sort(); return { extra: now.filter(k => !__akeys.includes(k)), gone: __akeys.filter(k => !now.includes(k)) }; })()")
        check(not r['extra'] and not r['gone'], 'after the replay the animation state has the keys it had before, no more', r)

        # every sport's play of the game replays, with no page errors; screenshots mid-play
        for sport, js, late in SPORTS:
            n0 = len(errs)
            await pg.evaluate("RUN && (RUN.panel = null); " + js + " WIN();")
            ok = await pg.evaluate("!!RPLAY")
            r = await pg.evaluate("RPLAY ? { len: RPLAY.len, late: !!RPLAY.late, k: RPLAY.g.k, seq: [RPLAY.rec.seq, RPLAY.g.seq] } : null") if ok else None
            check(bool(r) and 3 <= r['len'] <= 5 and r['late'] == late and r['seq'][0] == r['seq'][1], f'{sport}: the play of the game replays ({r and r["k"]}), {r and r["len"]} s' + (', its score shown after the card' if late else ''), r)
            if not r: continue
            at = (r['len'] - 0.6) if late else 1.5
            # (what the replay shows is read in the same moment the wait sees it, before it can end)
            h = await pg.wait_for_function(f"RPLAY && A.t - RPLAY.t0 > {at} ? {{ step: RPLAY.step, pip: RPLAY.b.enemies[1] ? RPLAY.b.hits[RPLAY.b.enemies[1].uid] || 0 : 0 }} : null")
            seen = await h.json_value(); await pg.screenshot(path=f'/tmp/rp_{sport}.png')
            if late: check(seen['step'] == 2, f'{sport}: the late moment is shown from the record', seen)
            if sport == 'baseball': check(seen['step'] == 1 and seen['pip'] == 1, "baseball: the hit pips show the play's hit in the replay", seen)
            await pg.wait_for_function(PANEL, timeout=10000)
            sd = await pg.evaluate("window.__sdErrs.length")
            check(len(errs) == n0 and sd == 0, f'{sport}: the replay ends on the reward panel, with no page errors', {'errs': errs[n0:n0 + 3], 'sd': await pg.evaluate("window.__sdErrs.slice(0, 2)")})

        # a moment no card made (a stone swept in): the replay shows its score with the caption only, and the panel names the moment
        await pg.evaluate("RUN && (RUN.panel = null); T('curling'); P('check'); for (let i = 0; i < 6; i++) B.hand.push(mkCard('check')); E(); WIN();")
        await pg.wait_for_function("RPLAY && RPLAY.step === 2")
        r = await pg.evaluate("({ cap: document.getElementById('rpcap').textContent, card: RPLAY.g.card, us: RPLAY.b.sc.us, pre: RPLAY.rec.pre.sc.us, stones: RPLAY.b.sc.stones, len: RPLAY.len, at: A.t - RPLAY.t0 })")
        check(r['card'] is None and 'A stone in the house, swept in' in r['cap'] and 'Body Check' not in r['cap'] and r['pre'] == 0 and r['us'] == 1 and r['stones'] == 1,
              'a stone swept in replays its score with the caption only, naming no card (the field before it shows 0, then 1)', r)
        check(r['len'] <= 3, 'a swept-in stone replays in about 3 seconds, without a long still field before it', r)
        await pg.wait_for_function(PANEL, timeout=10000)
        r = await pg.evaluate("[...document.querySelectorAll('#v-panel .potg')].map(e => e.textContent).find(t => t.includes('Play of the game')) || [...document.querySelectorAll('#v-panel .potg')].map(e => e.textContent).join(' | ')")
        check(r == 'Play of the gameA stone in the house, swept in', 'the reward panel names the swept-in stone without a card', r)

        # enemies that join during the card are drawn: a hit that splits the cube shows its two halves in the replay
        await pg.evaluate("RUN && (RUN.panel = null); T('hockey', ['cube'], 500); B.enemies[0].hp = 260; P('kob_heat', { str: 12 }); WIN();")
        await pg.wait_for_function("RPLAY && RPLAY.step === 1 && A.t - RPLAY.t0 > 1.2")
        r = await pg.evaluate("""(() => { const pre = RPLAY.rec.pre.enemies.map(e => e.id), now = RPLAY.b.enemies.filter(e => e.id === 'cubelet');
          return { pre, halves: now.length, drawn: now.every(e => A.ent[e.uid] && A.ent[e.uid].x != null), alive: now.every(e => !e.dead) }; })()""")
        await pg.screenshot(path='/tmp/rp_split.png')
        check(r['pre'] == ['cube'] and r['halves'] == 2 and r['drawn'] and r['alive'], "enemies that join during the card (the cube's two halves) are drawn in the replay", r)
        await pg.wait_for_function(PANEL, timeout=10000)

        # a reload during the replay: the fresh page plays it again, then the panel
        await pg.evaluate("RUN && (RUN.panel = null); " + SPORTS[2][1] + " WIN();")
        await pg.wait_for_function("!!RPLAY")
        pg2 = await ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        await pg2.goto(GAME_URL); await pg2.wait_for_selector('#bResume'); await pg2.click('#bResume')
        await pg2.wait_for_function("!!RPLAY", timeout=5000)
        await pg2.wait_for_function("RPLAY && RPLAY.step === 1")
        r = await pg2.evaluate("[RUN.panel.rpWait, RPLAY.g.what, UI.view, B === null, RPLAY.b.enemies.length]")
        check(r == [1, 'a goal', 'fight', True, 1], 'a reload during the replay plays it again on the fresh page, drawn from the recording alone (no live fight)', r)
        await pg2.wait_for_function(PANEL, timeout=10000)
        check(await pg2.evaluate("RUN.panel.rpWait === undefined && JSON.parse(localStorage.getItem(pkey('sd-run')) || 'null') !== null"), 'then its reward panel opens', None)
        await pg2.close()
        # (the first tab's replay ran behind the second, where Chromium can pause its frames: bring it back to finish it)
        await pg.bring_to_front()
        await pg.wait_for_function(PANEL, timeout=15000)

        # Settings: the row is on by default; turning it off saves, and a fresh page keeps it off
        r = await pg.evaluate("(() => { localStorage.removeItem('sd-settings'); return null; })()")
        pg4 = await ctx.new_page(); pg4.on('pageerror', lambda e: errs.append(str(e)))
        await pg4.goto(GAME_URL); await pg4.wait_for_function("typeof showSettings === 'function'")
        await pg4.evaluate("showSettings()"); await pg4.wait_for_selector('#sReplay')
        r = await pg4.evaluate("[SET.replay, document.getElementById('sReplay').checked, document.getElementById('sReplay').closest('label').textContent]")
        check(r[0] is True and r[1] and r[2].startswith('Replay the play of the game'), 'Settings has "Replay the play of the game", on by default', r)
        await pg4.click('#sReplay')
        r = await pg4.evaluate("[SET.replay, JSON.parse(localStorage.getItem('sd-settings')).replay]")
        check(r == [False, False], 'turning it off saves the setting', r)
        await pg4.close()
        pg5 = await ctx.new_page(); pg5.on('pageerror', lambda e: errs.append(str(e)))
        await pg5.goto(GAME_URL); await pg5.wait_for_function("typeof beginFight === 'function'")
        await pg5.evaluate("TIPS_SEEN.push(...Object.keys(TIPS));" + SETUP)
        await pg5.evaluate(SPORTS[2][1] + " WIN();")
        r = await pg5.evaluate("[SET.replay, !!RPLAY, UI.view, !!RUN.panel.replay]")
        check(r == [False, False, 'panel', True], 'on a fresh page the saved setting holds: a win goes straight to the reward panel', r)
        await pg5.close()
        await pg.bring_to_front()  # (its later replays need its frames running)
        # How to play explains it next to the play of the game
        h = await pg.evaluate("(() => { renderHelp(); const t = document.getElementById('pg-help').textContent; const i = t.indexOf('play of the game'); return t.slice(i, i + 400); })()")
        check('plays again on the field' in h and 'Replay the play of the game' in h and 'Esc' in h, 'How to play explains the replay next to the play of the game, and the setting', h[:300])

        # Settings off: no replay, the panel at once
        await pg.evaluate("RUN && (RUN.panel = null); SET.replay = false; " + SPORTS[2][1] + " WIN();")
        r = await pg.evaluate("[!!RPLAY, UI.view, RUN.panel.rpWait, !!RUN.panel.replay]")
        check(r == [False, 'panel', None, True], 'with replays off, the reward panel opens at once (the recording is still kept)', r)
        # LAB never replays
        r = await pg.evaluate("(() => { SET.replay = true; const P = RUN.panel, on = replayOn(P); LAB = true; const lab = replayOn(P); LAB = false; return [on, lab]; })()")
        check(r == [True, False], 'LAB never replays', r)
        check(not errs and not await pg.evaluate('window.__sdErrs.length'), 'no page errors', {'page': errs[:5], 'game': await pg.evaluate('window.__sdErrs.slice(0, 3)')})
        await ctx.close()

        # phone width: the replay and its caption fit
        perrs = []; ph = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg = await new_page(ph, perrs)
        for sport, js, late in [SPORTS[0], SPORTS[1], SPORTS[7]]:
            await pg.evaluate("RUN && (RUN.panel = null); " + js + " WIN();")
            await pg.wait_for_function(f"RPLAY && A.t - RPLAY.t0 > {3.4 if late else 1.5}")
            r = await pg.evaluate("""(() => { const c = document.getElementById('rpcap').getBoundingClientRect(), s = document.getElementById('cv').getBoundingClientRect();
              return { under: c.top >= s.bottom - 1, inside: c.left >= -1 && c.right <= window.innerWidth + 1, shown: c.height > 0, wide: document.documentElement.scrollWidth <= window.innerWidth, cap: [Math.round(c.top), Math.round(c.height)], stage: [Math.round(s.top), Math.round(s.bottom)] }; })()""")
            await pg.screenshot(path=f'/tmp/rp_phone_{sport}.png')
            check(r['under'] and r['inside'] and r['shown'] and r['wide'], f'phone width, {sport}: the caption sits under the field (covering no player or HP bar), on the page, and nothing scrolls sideways', r)
            await pg.wait_for_function(PANEL, timeout=10000)
        check(not perrs and not await pg.evaluate('window.__sdErrs.length'), 'no page errors at phone width', perrs[:5])
        # a short phone, after a reload: the page starts at the top, and the replay brings its caption into view
        sh = await b.new_context(viewport={'width': 375, 'height': 560}, device_scale_factor=2)
        serrs = []; pg = await new_page(sh, serrs)
        await pg.evaluate("RUN && (RUN.panel = null); " + SPORTS[2][1] + " WIN();"); await pg.wait_for_function("!!RPLAY")
        pg2 = await sh.new_page(); pg2.on('pageerror', lambda e: serrs.append(str(e)))
        await pg2.goto(GAME_URL); await pg2.wait_for_selector('#bResume')
        await pg2.evaluate("window.scrollTo(0, 0); document.getElementById('bResume').click()")
        h = await pg2.wait_for_function("RPLAY && document.getElementById('rpcap') ? (() => { const c = document.getElementById('rpcap').getBoundingClientRect(); return { top: Math.round(c.top), bottom: Math.round(c.bottom), vh: innerHeight, y: Math.round(scrollY) }; })() : null")
        r = await h.json_value(); await pg2.screenshot(path='/tmp/rp_short_phone.png')
        check(r['top'] >= 0 and r['bottom'] <= r['vh'], 'a short phone (375x560), after a reload: the replay scrolls its caption into view', r)
        await pg2.wait_for_function(PANEL, timeout=10000)
        check(not serrs, 'no page errors on the short phone', serrs[:5])
        await b.close()
    print('errors:', FAILS)
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
