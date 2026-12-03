# Pause and mid-fight save/resume: Escape pauses an elite fight mid-turn; save and quit shows the run on the title; a
# fresh page resumes the same fight exactly (turn, energy, hand, piles, enemies with their intents and statuses, score,
# HP, sport, clock), and it plays on. Then a tab closed mid-turn, with no pause, resumes exactly too.
# Screenshots: /tmp/pause.png, /tmp/resumed.png. Asserts; exits nonzero on failure.
import asyncio, os, json, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

STATE = """JSON.stringify({ turn: B.turn, energy: B.energy, hand: B.hand.map(c => c.id + (c.up ? '+' : '')), draw: B.draw.length, disc: B.discard.length,
  foes: B.enemies.map(e => [e.id, e.hp, e.block, e.intent, JSON.stringify(e.st)]), sc: [B.sc.us, B.sc.them], hp: RUN.hp, sport: B.sport, clock: RUN.clock })"""
READY = "UI.view === 'fight' && !!B && (B.over || (B.phase === 'player' && !UI.busy))"
PLAY = "(() => { const i = B.hand.findIndex(c => canPlay(c)); if (i >= 0) playCard(i, alive()[0].uid); renderFightHUD(); return i; })()"

def diff(a, c): return {k: [a[k], c[k]] for k in a if a[k] != c.get(k)}

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width':1300,'height':950})
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('gallowmere',[0,1,2]); RUN.path=[]; const enc = rollEncounter('elite'); enc.trait = 'armored'; RUN.pending = enc; beginFight(enc);")
        await pg.wait_for_function(READY)
        # play a card, then end the turn and let the enemy act, then play another
        await pg.evaluate(PLAY)
        await pg.evaluate("doEndTurn()"); await pg.wait_for_function(READY + " && (B.over || B.turn === 2)", timeout=20000)
        await pg.evaluate(PLAY)
        check(await pg.evaluate("!B.over && B.turn === 2"), 'the fight is on, in its second turn', await pg.evaluate("[B.turn, B.over]"))
        # pause with Escape and save-and-quit
        await pg.keyboard.press('Escape'); await pg.wait_for_function("!document.getElementById('pause').hidden")
        before = await pg.evaluate(STATE)
        shown = await pg.evaluate("!document.getElementById('pause').hidden && document.getElementById('pauseH').textContent")
        check(shown == 'Paused', 'Escape opens the pause menu', shown)
        await pg.screenshot(path='/tmp/pause.png')
        await pg.click('#pSave'); await pg.wait_for_function("UI.screen === 'title' && !!document.getElementById('bResume')")
        title = await pg.evaluate("document.getElementById('bResume').closest('*').parentElement.textContent")
        check('Run in progress' in title and 'Paused mid-fight: turn 2' in title, 'save and quit shows the run on the title, paused mid-fight in turn 2', title[:220])
        # a fresh page, as if coming back tomorrow
        pg2 = await ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        await pg2.goto(GAME_URL); await pg2.wait_for_selector('#bResume')
        await pg2.click('#bResume'); await pg2.wait_for_function(READY)
        after = await pg2.evaluate(STATE)
        a, c = json.loads(before), json.loads(after)
        check(a == c, 'a fresh page resumes the same fight exactly', diff(a, c))
        # the restored fight keeps playing: end turn, enemy acts, no errors
        await pg2.evaluate("doEndTurn()"); await pg2.wait_for_function(READY + " && (B.over || B.turn === 3)", timeout=20000)
        r = await pg2.evaluate("[B.turn, B.phase, B.over || 'on']")
        check(r == [3, 'player', 'on'] or r[2] in ('win', 'lose'), 'the resumed fight plays on: the enemy acts and it\'s your turn 3', r)
        await pg2.screenshot(path='/tmp/resumed.png', clip={'x':0,'y':150,'width':1300,'height':700})
        check(not errs, 'no page errors', errs[:10])
        await b.close()

async def closed_tab():
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(viewport={'width':1300,'height':950})
        pg = await ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof beginFight === 'function'")
        await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); newRun('ironmaw',[0,1,2]); RUN.path=[]; const enc = rollEncounter('normal'); RUN.pending = enc; beginFight(enc);")
        await pg.wait_for_function(READY)
        i = await pg.evaluate(PLAY)
        check(i >= 0, 'a card is played mid-turn', i)
        # (the game snapshots a fight in play on its own, a moment after each card)
        await pg.wait_for_function(READY + " && !!RUN.battle && RUN.battle.turn === B.turn && RUN.battle.cardsThisTurn === B.cardsThisTurn", timeout=10000)
        before = await pg.evaluate(STATE); await pg.close()
        pg2 = await ctx.new_page(); pg2.on('pageerror', lambda e: errs.append(str(e)))
        await pg2.goto(GAME_URL); await pg2.wait_for_selector('#bResume')
        await pg2.click('#bResume'); await pg2.wait_for_function(READY)
        a, c = json.loads(before), json.loads(await pg2.evaluate(STATE))
        check(a == c, 'a tab closed mid-turn resumes the same fight exactly', diff(a, c))
        check(not errs, 'no page errors (closed tab)', errs[:10])
        await b.close()

asyncio.run(main())
asyncio.run(closed_tab())
print('errors:', FAILS)
sys.exit(1 if FAILS else 0)
