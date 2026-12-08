# Realm: a trimmed keeper sweep (issue #129, phase 4; from the audit's keeper_sweep). On a new journey, with a squad of
# 3 and again with 8 players and gold, every ground keeper's topic that runs an act is asked on the keeper's own ground.
# Asserts, for each: it opens something (a card, a view or a shop), and when the card shows an alert while any of its
# buttons is enabled, the alert says which offers it is about (a bold "Club games:" or "Friendly and Challenge:"
# first), so it never reads as contradicting a button you can press. Kept quick: one page, no clicks.
# Exits nonzero on failure.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:900]))
    if not ok: FAILS.append(what)
    return ok

CLOSE_ALL = """(() => { for (let i = 0; i < 12 && !document.getElementById('modal').hidden; i++) {
  const b = document.querySelector('#modalBox [data-close]') || document.querySelector('#modalBox button'); if (!b) break; b.click(); }
  WG.cardOffer = null; if (UI.view !== 'world') { UI.view = 'world'; wEnginesShow('world'); } })()"""
SNAP = """(() => { const mb = document.getElementById('modalBox'), open = !document.getElementById('modal').hidden;
  return { view: UI.view, open, h: open ? (mb.querySelector('h3') || {}).textContent : null,
    alerts: open ? [...mb.querySelectorAll('[role="alert"]')].map(e => ({ t: e.textContent.slice(0, 160), label: !!(e.firstElementChild && e.firstElementChild.tagName === 'B' && /:$/.test(e.firstElementChild.textContent.trim()) && e.textContent.trim().startsWith(e.firstElementChild.textContent.trim())) })) : [],
    on: open ? [...mb.querySelectorAll('button')].filter(b => !b.hasAttribute('data-close') && !b.disabled).map(b => b.textContent.trim().slice(0, 30)) : [] }; })()"""

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={'width': 1280, 'height': 800})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()'); await pg.goto(REALM_URL)
        await pg.wait_for_function("typeof UI !== 'undefined' && UI.screen === 'title' && !!document.getElementById('bNew')")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
        await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
        if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
        await pg.wait_for_selector('#wGo'); await pg.click('#wGo'); await pg.wait_for_function("UI.view === 'world' && !!WG")
        await pg.evaluate(CLOSE_ALL)
        T = await pg.evaluate("""(() => { const out = []; for (const id of Object.keys(DB.chars).filter(k => /^gk_/.test(k))) for (const [kw, v] of Object.entries(DB.chars[id].topics)) if (v.act) out.push([id, kw, v.act]); return out; })()""")
        print(f'  {len(T)} keeper topics that run an act, at 3 and at 8 players')
        dead, contra, n = [], [], 0
        for size in (3, 8):
            if size == 8: await pg.evaluate("(() => { for (const kind of ['troll', 'harpy', 'elf', 'goblin', 'dwarf', 'ogre', 'kobold']) if (wRoster().length < 8) wRecruit({ kind, lvl: 3 }, 'tavern'); RUN.gold = 2000; })()")
            for cid, kw, act in T:
                gid = 'g_' + cid[3:]
                await pg.evaluate(f"(() => {{ const m = MAPS['{gid}']; wEnterMap('{gid}', m.spawn[0], m.spawn[1]); }})()"); await pg.evaluate(CLOSE_ALL)
                await pg.evaluate(f"(() => {{ const r = wSay('{cid}', '{kw}'); if (r && r.act) wRunAct(r.act, '{cid}'); wDrain(); }})()")
                s = await pg.evaluate(SNAP); n += 1
                if not (s['open'] or s['view'] != 'world'): dead.append(f'{cid} {kw.upper()} ({act}) with {size}')
                if s['on'] and any(not a['label'] for a in s['alerts']):
                    contra.append(f"{cid} {kw.upper()} ({act}) with {size}: \"{[a['t'] for a in s['alerts'] if not a['label']][0][:110]}\" beside {s['on'][:3]}")
                await pg.evaluate(CLOSE_ALL)
        check(not dead, f'every keeper act topic opens a card, a view or a shop ({n} asked)', dead)
        check(not contra, 'no card shows an alert that reads as contradicting an enabled button (each says which offers it is about)', contra)
        check(not errs, 'no page errors', errs[:5])
        await br.close()
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
