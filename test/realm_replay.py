# Realm replay (issue #126, phase 4): a won card match in the Realm replays the play of the game before the reward
# panel, as Sudden Death does. Checks: the Settings row "Replay the play of the game" sits with the Realm's own rows
# (Adventure markers after Coach's notes, the music style, the engine game lengths) and appears once; a won match
# replays (the panel waits, marked in the save); a reload during the replay plays it again from Continue and then opens
# the panel; Continue goes back to the world; a loss (a blackout) never replays, even with a play of the game on the
# board; with the setting off a win goes straight to the panel. Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from paths import REALM_URL, REALM_BUILD, ROOT
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

ERRS = []
# plays the match out with the first attack card on the weakest foe, then the final whistle; returns at once (the
# replay, if any, is still playing)
PLAY_OUT = r'''(() => { RUN.maxhp = Math.max(RUN.maxhp, 900); RUN.hp = RUN.maxhp; let g = 0;
  while (B && !B.over && g++ < 160) { let k = 0; while (B.phase === 'player' && !B.over && k++ < 30) { const al = alive(); if (!al.length) break; const t = al.slice().sort((a, b) => a.hp - b.hp)[0];
    const i = B.hand.findIndex(c => canPlay(c) && def(c).type === 'atk'), j = i >= 0 ? i : B.hand.findIndex(c => canPlay(c) && def(c).type !== 'junk' && def(c).type !== 'curse'); if (j < 0) break; playCard(j, B.enemies.indexOf(t)); }
    if (B.over) break; for (const e of alive()) e.hp = Math.max(1, Math.floor(e.hp * .4)); runSteps(endTurn()); }
  consumeFx(); renderFightHUD(); finishFight();
  const P = RUN.panel || {};
  return { rp: !!RPLAY, view: UI.view, wait: !!P.rpWait, potg: !!P.potg, rec: !!(P.replay && P.potg && P.replay.seq === P.potg.seq),
    saved: !!(JSON.parse(localStorage.getItem(wSaveKey()) || '{}').RUN || {}).panel && !!JSON.parse(localStorage.getItem(wSaveKey())).RUN.panel.rpWait }; })()'''
MATCH = "startMatch({ type: 'normal', tier: 1, card: false, ids: ['cheer', 'cheer'], world: { kind: 'wild' } })"
IN_MATCH = "UI.view === 'fight' && B && B.phase === 'player' && !B.over"

async def fresh(ctx):
    pg = await ctx.new_page(); pg.on('pageerror', lambda e: ERRS.append(str(e)))
    await pg.goto(REALM_URL); await pg.wait_for_function("typeof wStart === 'function' && !!document.getElementById('bNew')")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
    return pg

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 860})
        pg = await fresh(ctx)
        await pg.evaluate('localStorage.clear()'); await pg.close()
        pg = await fresh(ctx)
        await pg.click('#bNew'); await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
        await pg.wait_for_function("UI.view === 'world' && !!WG")
        await pg.evaluate("(() => { WG.cardOffer = null; for (let i = 0; i < 8 && !document.getElementById('modal').hidden; i++) { const x = document.querySelector('#modalBox [data-close]') || document.querySelector('#modalBox button'); if (!x) break; x.click(); } })()")

        # ---------- Settings: the row sits with the Realm's own ----------
        await pg.evaluate('showSettings()')
        await pg.wait_for_function("!!document.getElementById('sReplay') && !!document.getElementById('wAdvMarks') && !!document.getElementById('wMstyle')")
        r = await pg.evaluate("""(() => { const g = document.querySelector('#modalBox .setgrid'), rows = [...g.children].map(e => (e.querySelector('input,select') || {}).id || '');
          const ids = [...document.querySelectorAll('#modalBox [id]')].map(e => e.id);
          return { rows, n: document.querySelectorAll('#sReplay').length, on: document.getElementById('sReplay').checked, dup: ids.filter((x, i) => ids.indexOf(x) !== i) }; })()""")
        rows = r['rows']
        check(r['n'] == 1 and r['on'], 'the Realm\'s Settings has one "Replay the play of the game" row, on', r)
        check('sTips' in rows and rows.index('wAdvMarks') == rows.index('sTips') + 1 and rows.index('sReplay') == rows.index('wAdvMarks') + 1,
              'Adventure markers still sits under Coach\'s notes, and the replay row under it', rows)
        check(rows.index('wMstyle') == rows.index('sMvol') + 1 and 'sCourtMins' in rows and 'sRinkMins' in rows and not r['dup'],
              'the music style sits under the music volume, the game lengths are there, and no id appears twice', r)
        # the panel draws itself again on some changes: the rows come back once each
        await pg.click('#sSfx'); await pg.click('#sSfx')
        r = await pg.evaluate("[document.querySelectorAll('#sReplay').length, document.querySelectorAll('#wAdvMarks').length, document.getElementById('sReplay').checked]")
        check(r == [1, 1, True], 'after the panel redraws, each row is there once and the replay is still on', r)
        await pg.evaluate("document.querySelector('#modalBox [data-close]').click()")
        h = await pg.evaluate("(() => { renderHelp(); const m = document.getElementById('wHelpMatch'); return m ? m.textContent : ''; })()")
        check('play of the game again' in h and 'Settings turns it off' in h, 'the Realm\'s How to play (Matches) says a won match replays its play of the game, and how to skip it or turn it off', h[-300:])

        # ---------- a won match replays, and a reload during it plays it again ----------
        await pg.evaluate(MATCH); await pg.wait_for_function(IN_MATCH)
        r = await pg.evaluate(PLAY_OUT)
        check(r['potg'] and r['rec'], 'the won match has a play of the game and its recording', r)
        check(r['rp'] and r['view'] == 'fight' and r['wait'] and r['saved'], 'a won match replays the play of the game first; the panel waits, and the save says so', r)
        r = await pg.evaluate("(() => { const c = document.getElementById('rpcap'); return { shown: !!c && !c.hidden, text: c ? c.textContent : '' }; })()")
        check(r['shown'] and r['text'].startswith('Play of the game'), 'the caption is up', r)
        await pg.close()  # as if the tab were closed during the replay
        pg = await fresh(ctx)
        await pg.click('#bResume')
        await pg.wait_for_function("!!RPLAY || UI.view === 'panel'")
        r = await pg.evaluate("[!!RPLAY, UI.view]")
        check(r == [True, 'fight'], 'Continue plays the waiting replay again', r)
        await pg.wait_for_function("!RPLAY && UI.view === 'panel'", timeout=10000)
        r = await pg.evaluate("[!!document.getElementById('bCont'), !!RUN.panel.rpWait, !!JSON.parse(localStorage.getItem(wSaveKey())).RUN.panel.rpWait]")
        check(r == [True, False, False], 'then the reward panel opens, and the save no longer waits for the replay', r)
        await pg.click('#bCont'); await pg.wait_for_function("UI.view === 'world'")
        check(await pg.evaluate("!RUN.panel && !RPLAY"), 'Continue goes back to the world')

        # ---------- a loss never replays ----------
        await pg.evaluate("(() => { WG.cardOffer = null; for (let i = 0; i < 8 && !document.getElementById('modal').hidden; i++) { const x = document.querySelector('#modalBox [data-close]') || document.querySelector('#modalBox button'); if (!x) break; x.click(); } })()")
        await pg.evaluate(MATCH); await pg.wait_for_function(IN_MATCH)
        r = await pg.evaluate("""(() => { B.sc.potg = { v: 9, k: 'goal', n: 1, card: 'X', what: 'a goal', sport: B.sport, seq: 1 }; B.rec = { 1: { seq: 1, pre: {}, post: {}, ev: [] } };
          B.over = 'lose'; B.phase = 'done'; finishFight(); return { rp: !!RPLAY, view: UI.view, panel: !!(RUN.panel && RUN.panel.t === 'reward'), cap: !!document.querySelector('#rpcap:not([hidden])') }; })()""")
        check(not r['rp'] and not r['panel'] and not r['cap'] and r['view'] != 'fight', 'a loss (a blackout) never replays, even with a play of the game on the board', r)
        await pg.wait_for_function("UI.view === 'world'", timeout=10000)

        # ---------- the setting off: the panel at once ----------
        await pg.evaluate("(() => { WG.cardOffer = null; RUN.hp = RUN.maxhp; for (let i = 0; i < 8 && !document.getElementById('modal').hidden; i++) { const x = document.querySelector('#modalBox [data-close]') || document.querySelector('#modalBox button'); if (!x) break; x.click(); } SET.replay = false; saveSettings(); })()")
        await pg.evaluate(MATCH); await pg.wait_for_function(IN_MATCH)
        r = await pg.evaluate(PLAY_OUT)
        check(not r['rp'] and r['view'] == 'panel' and not r['wait'], 'with the setting off, a won match goes straight to the reward panel', r)
        check(not ERRS, 'no page errors', ERRS)
        await b.close()
    print('FAILED: %d checks' % len(FAILS) if FAILS else 'all passed')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
