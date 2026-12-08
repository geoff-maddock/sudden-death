# Realm: rewards that were lost or never paid (issue #129, phase 2).
#   - "The bell's answer" (rq_aur2): striking the Frozen Chapel bell after dark, once Halvard has given the rod, brings
#     a player down out of the lights who joins at the team's level as a quest recruit; with a full roster their card
#     comes up, and passing leaves them waiting at camp, where they can be signed later. Striking again brings nobody.
#   - A hatched rare-egg prospect, with a full roster: the card says they hatched (not "from the team you just beat"),
#     and passing leaves them waiting at camp (the egg is used up and there is one a journey); signed from camp they
#     keep where they hatched and bring their own card.
# Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:700]))
    if not ok: FAILS.append(what)
    return ok

async def new_journey(pg):
    await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()'); await pg.goto(REALM_URL)
    await pg.wait_for_function("typeof UI !== 'undefined' && UI.screen === 'title' && !!document.getElementById('bNew')")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
    await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
    if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
    await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
    await pg.wait_for_function("UI.view === 'world' && !!WG")

# fill the roster to the top with level-4 players, and clear anything waiting
FILL = """(() => { const kinds = ['goblin', 'dwarf', 'ogre', 'elf', 'zombie', 'troll', 'skeleton', 'gorgon']; let i = 0;
  while (wRoster().length < W_PARTY.max) wRecruit({ kind: kinds[i % kinds.length], n: 'Filler ' + (i++), lvl: 4 }, 'tavern');
  for (const p of wRoster()) p.lvl = 4; WG.wwait = []; WG.wprompts = []; return wRoster().length; })()"""

# strike the chapel bell after dark, rod in hand, once rq_aur1 is done
BELL = """(() => { WG.flags.rq_aur1 = 1; wAddItem('tuningrod', 1);
  const m = MAPS.frozenchapel; let at = null; for (const k in m.meta) if (m.meta[k].ring) at = k.split(',').map(Number);
  wEnterMap('frozenchapel', m.spawn[0], m.spawn[1]); WG.min = 23 * 60; const n = WLOG.length, r0 = wRoster().length;
  wUse(at[0], at[1]); wDrain();
  return { flag: wFlag('rq_aur2'), log: WLOG.slice(n).map(l => l[0]), joined: wRoster().slice(r0).map(p => ({ n: p.n, kind: p.kind, lvl: p.lvl, from: p.from })),
    card: !!document.getElementById('wSign'), lede: (document.querySelector('.wrecwho') || {}).textContent || '' }; })()"""

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={'width': 1300, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))

        # ---------- the bell, with room on the team ----------
        await new_journey(pg)
        lvl = await pg.evaluate("(() => { for (const p of wRoster()) p.lvl = 5; return wStarLvl(); })()")
        b = await pg.evaluate(BELL)
        check(b['flag'] and len(b['joined']) == 1, 'striking the bell after dark sets rq_aur2 and someone joins', b)
        j = b['joined'][0] if b['joined'] else {}
        check(j.get('lvl') == lvl and j.get('from') == 'quest', f'they join as a quest recruit at the team\'s level ({lvl})', j)
        check(not any('Nothing comes down' in l for l in b['log']) and any(j.get('n', '?') in l for l in b['log']), 'the log says who came down, not "Nothing comes down"', b['log'])
        again = await pg.evaluate("(() => { const r0 = wRoster().length, m = MAPS.frozenchapel; let at = null; for (const k in m.meta) if (m.meta[k].ring) at = k.split(',').map(Number); const n = WLOG.length; wUse(at[0], at[1]); return { more: wRoster().length - r0, log: WLOG.slice(n).map(l => l[0]) }; })()")
        check(again['more'] == 0 and any('Nothing comes down' in l for l in again['log']), 'striking it again brings nobody', again)
        pay = await pg.evaluate("DB.sideplots.find(s => s.id === 'rq_aur2').pay")
        check(j.get('n', '?') in pay, 'the journal says who the bell pays', pay)

        # ---------- the bell, with a full roster: the card, then camp ----------
        await new_journey(pg)
        await pg.evaluate(FILL)
        b = await pg.evaluate(BELL)
        check(b['flag'] and not b['joined'] and b['card'], 'with a full roster the newcomer\'s card comes up', b)
        if b['card']:
            await pg.click('#wPass')
        w = await pg.evaluate("(WG.wwait || []).map(p => ({ n: p.n, lvl: p.lvl, kind: p.kind }))")
        check(len(w) == 1 and w[0]['lvl'] == 4, 'passing leaves them waiting at camp, at the team\'s level', w)
        s = await pg.evaluate("(() => { wRelease(wRoster()[7].id); wSignWaiting(0); wDrain(); return { roster: wRoster().map(p => p.n), wait: WG.wwait.length }; })()")
        check(w and w[0]['n'] in s['roster'] and s['wait'] == 0, 'signed from camp once there is room', s)

        # ---------- a hatched prospect, with a full roster ----------
        await new_journey(pg)
        await pg.evaluate(FILL)
        h = await pg.evaluate("(() => { WG.incu = { egg: 'hatchery', due: WG.dayAbs }; wHatchEgg(); return { card: !!document.getElementById('wSign'), lede: (document.querySelector('.wrecwho') || {}).textContent || '' }; })()")
        check(h['card'] and 'team you just beat' not in h['lede'], 'the hatched prospect\'s card does not say they come from a beaten team', h)
        if h['card']:
            await pg.click('#wPass')
        w = await pg.evaluate("(WG.wwait || []).map(p => ({ n: p.n, hatched: p.hatched }))")
        check(len(w) == 1 and w[0]['hatched'] == 'hatchery', 'passing on a hatched prospect leaves them waiting at camp, not gone', w)
        s = await pg.evaluate("""(() => { wRelease(wRoster()[7].id); wSignWaiting(0); wDrain(); const p = wRoster().find(x => x.hatched);
          return { p: p && { n: p.n, hatched: p.hatched, from: p.from }, own: !!p && RUN.deck.some(c => c.id === DB.rareEggs.hatchery.card && c.wp === p.id), wait: WG.wwait.length }; })()""")
        check(s['p'] and s['p']['hatched'] == 'hatchery' and s['own'] and s['wait'] == 0, 'signed from camp, the prospect keeps where they hatched and brings their own card', s)
        check(s['p'] and s['p']['from'] == 'hatched', 'and is still a hatched player, not a quest recruit', s)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
