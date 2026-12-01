# Realm pitch hands (issue #122, phase 2): the Hoarfrost Pitch on show, and played by hand. Sister Hogline's GAME card
# has the real thing at the top (Watch or You play), with the card match still below it. In You play the keys work
# through the page: J passes (a tap to feet, held a through ball further the longer it's held), Space shoots (held to
# wind up, the way you steer picks the corner), J tackles and E switches without the ball; leave the keys and your
# player plays on. A set piece of yours waits on a card until you pick, and the pick is what's taken. In the shoot-out
# your kick is a side and a power and their kick is your dive, on the card or with a swipe on the pitch. At phone
# width the pad (a stick and buttons) is there and nothing scrolls sideways. Asserts; exits nonzero on failure.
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

HELP = r"""
// the frame loop held still: the test moves the match on itself, and the hands' clock with it
window.__run = s => { const dt = 1 / 30; for (let t = 0; t < s - 1e-9; t += dt) { wSC.now += dt; wSC.tick(dt); } };
// on until the ball is in play (a budget of seconds)
window.__live = (max) => { for (let t = 0; t < (max || 30) && wSC.phase !== 'live'; t += .1) __run(.1); return wSC.phase === 'live'; };
// a player of side s by spot index (0 the keeper, 6 a centre midfielder, 10 a forward), placed at (x, y), standing
window.__put = (s, k, x, y) => { const i = s * 11 + k, p = wSC.L.pl[i]; p.x = x; p.y = y; p.vx = p.vy = 0; p.stun = 0; p.cd = 0; return i; };
0"""

async def key(pg, k, hold_s=0):
    await pg.keyboard.down(k)
    if hold_s: await pg.evaluate(f"__run({hold_s})")
    await pg.keyboard.up(k)

async def new_world(pg):
    await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()')
    await pg.goto(REALM_URL); await pg.wait_for_function("typeof W_ENGINES !== 'undefined' && typeof wSC !== 'undefined'")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS)); SET.sfx = false; SET.music = false")
    await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
    if await pg.evaluate("!!document.getElementById('cfYes')"):
        await pg.click('#cfYes')
    await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
    await pg.wait_for_function("UI.view === 'world' && !!WG && document.getElementById('modal').hidden")
    await pg.evaluate(HELP)

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, capture_output=True)
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pg = await br.new_page(viewport={'width': 1280, 'height': 1000})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        await new_world(pg)

        # ---------- Sister Hogline's GAME: the real thing at the top of her card, the card match below ----------
        for mode in ('watch', 'play'):
            await pg.evaluate("wOpenGrdCard('g_sheet')")
            await pg.wait_for_selector('#wPitchCardGo')
            card = await pg.evaluate("({ go: [...document.querySelectorAll('[data-pgo]')].map(b => b.dataset.pgo), cards: document.querySelectorAll('[data-gplay]').length, topic: DB.chars.gk_sheet.topics.game.act })")
            await pg.click(f'[data-pgo="{mode}"]')
            await pg.wait_for_function("UI.view === 'pitch' && document.getElementById('modal').hidden")
            v = await pg.evaluate("({ mode: wSC.mode, on: wSC.on, shown: !document.getElementById('v-pitch').hidden && document.getElementById('v-pitch').offsetParent !== null, bar: !document.getElementById('wPitchBar').hidden, pad: !document.getElementById('wPitchPad').hidden, phase: wSC.phase })")
            check(card['go'] == ['watch', 'play'] and card['cards'] >= 1 and card['topic'] == 'gmatch' and v['mode'] == mode and v['on'] and v['shown'] and v['bar'] and v['pad'] == (mode == 'play'),
                  f'GAME at the Hoarfrost Pitch opens the Pitch view in {mode} (the card match still on the card)', {'card': card, 'view': v})
            await pg.evaluate("wLeavePitch()")
            await pg.wait_for_function("UI.view === 'world'")

        # ---------- by hand: a pass, a through ball, a shot ----------
        await pg.evaluate("wPitchGame({ mode: 'play', seed: 41 }); wSC.pause(true)")
        ok = await pg.evaluate("__live(20)")
        check(ok, 'the kick-off is taken and the ball is in play')
        r = await pg.evaluate("""(() => { const i = __put(0, 6, 40, 0); __put(0, 7, 52, 8); __put(0, 10, 60, -4); wSC.give(i); return { me: wSC.me, i }; })()""")
        await key(pg, 'j')
        ps = await pg.evaluate("({ rel: wSC.rel, k: wSC.L.ball.k, from: wSC.L.ball.from, to: wSC.L.ball.to, toSide: wSC.L.ball.to >= 0 ? wSC.L.pl[wSC.L.ball.to].side : null })")
        check(r['me'] == r['i'] and ps['rel'] and ps['rel']['kind'] == 'pass' and ps['k'] == 'pass' and ps['from'] == r['i'] and ps['toSide'] == 0, 'J tapped passes to a teammate\'s feet (you play whoever has the ball)', {'r': r, 'pass': ps})
        leads = []
        for hold in (.3, .85):
            await pg.evaluate("__live(10); (() => { const i = __put(0, 6, 40, 0); __put(0, 10, 55, -4); wSC.give(i); })()")
            await key(pg, 'j', hold)
            leads.append(await pg.evaluate("({ rel: wSC.rel, k: wSC.L.ball.k, tx: wSC.L.ball.tx })"))
        check(all(x['rel'] and x['rel']['kind'] == 'through' and x['k'] == 'pass' for x in leads) and leads[1]['rel']['lead'] > leads[0]['rel']['lead'],
              'J held plays a through ball into space, further the longer it is held', leads)
        await pg.evaluate("__live(10); (() => { const i = __put(0, 10, 84, 2); wSC.give(i); window.__sh = wSC.G.shots[0]; })()")
        await pg.keyboard.down('w'); await pg.keyboard.down(' '); await pg.evaluate("__run(.5)"); await pg.keyboard.up(' '); await pg.keyboard.up('w')
        sh = await pg.evaluate("({ rel: wSC.rel, k: wSC.L.ball.k, shots: wSC.G.shots[0] - __sh, shot: wSC.L.ball.shot })")
        check(sh['rel'] and sh['rel']['kind'] == 'shot' and sh['rel']['aim'] == -1 and .4 < sh['rel']['pow'] < .8 and sh['shots'] == 1 and (sh['k'] == 'shot' or sh['shot'] is None),
              'Space held winds up a shot; steering up the screen as it goes picks that corner', sh)

        # ---------- without the ball: a tackle, a switch; idle play takes over ----------
        await pg.evaluate("__live(12)")
        tk = await pg.evaluate("""(() => { const c = __put(1, 6, 50, 0), m = __put(0, 6, 50.9, .3); for (let k = 1; k < 11; k++) if (k !== 6) __put(0, k, 20 + k, -25 + k * 4); wSC.give(c); const me = wSC.me; return { c, m, me }; })()""")
        await key(pg, 'j')
        t2 = await pg.evaluate(f"({{ act: wSC.L.pl[{tk['m']}].act, cd: wSC.L.pl[{tk['m']}].cd, hand: wSC.L.ball.st === 'feet' ? wSC.L.ball.h : -1, phase: wSC.phase, tackles: wSC.G.stat[0][wSC.L.pl[{tk['m']}].ri].tk }})")
        check(tk['me'] == tk['m'] and (t2['act'] == 'tackle' or t2['phase'] != 'live' or t2['hand'] != tk['c']) and t2['cd'] > 0,
              'J without the ball is a standing tackle by your player, the one nearest the ball', {'setup': tk, 'after': t2})
        await pg.evaluate("__live(12); (() => { const c = __put(1, 6, 60, 0); __put(0, 6, 58, 2); __put(0, 7, 50, 10); wSC.give(c); })()")
        a = await pg.evaluate("wSC.me")
        await key(pg, 'e')
        b = await pg.evaluate("wSC.me")
        check(a >= 0 and b >= 0 and a != b and b < 11, 'E switches to the next of your players nearest the ball', [a, b])
        await pg.evaluate("__live(12); (() => { const i = __put(0, 6, 40, 0); wSC.give(i); })()")
        await key(pg, 'd', .2)
        idle = await pg.evaluate("""(() => { const me = wSC.me, now = wSC.yoursNow(me); __run(2.6); const later = wSC.yoursNow(me); return { me, now, later, mine: wSC.me }; })()""")
        check(idle['now'] is True and idle['later'] is False, 'leave the keys and your player plays on by themselves (the CPU takes over until you press again)', idle)

        # ---------- a set piece of yours waits for your pick, and the pick is taken ----------
        await pg.evaluate("__live(12); (() => { const B = wSC.L.ball; Object.assign(B, { st: 'free', h: -1, x: 99.6, y: 20, z: 0, vx: 8, vy: 0, vz: 0, k: 'loose', from: -1, to: -1, skip: -1 }); wSC.L.last = 1; })()")
        await pg.evaluate("__run(3)")
        await pg.evaluate("wSC.pause(false)"); await pg.wait_for_selector('#wPitchCard:not([hidden]) [data-ppick="far"]'); await pg.evaluate("wSC.pause(true)")
        hold = await pg.evaluate("(() => { const c0 = wSC.G.clock, ph = wSC.phase, ch = wSC.choice; __run(3); return { ch, ph, still: wSC.phase === 'take' && wSC.G.clock === c0 && !!wSC.choice, card: document.getElementById('wPitchCardL').textContent }; })()")
        check(hold['ch'] and hold['ch']['k'] == 'corner' and hold['ch']['opts'] == ['near', 'far', 'short'] and hold['still'] and hold['card'] == 'Your corner',
              'a corner of yours stops the game on a card (near post, far post, short), and the game holds still, clock too, until you pick', hold)
        await pg.click('#wPitchCardB [data-ppick="far"]')
        far = await pg.evaluate("({ picked: wSC.picked, choice: wSC.choice, k: wSC.L.ball.k, cross: !!wSC.L.ball.cross, ty: wSC.L.ball.ty, phase: wSC.phase, card: document.getElementById('wPitchCard').hidden, taken: wSC.G.taken.corner })")
        check(far['picked'] == {'k': 'corner', 'pick': 'far', 'pow': 'placed'} and far['choice'] is None and far['k'] == 'pass' and far['cross'] and far['ty'] < 0 and far['phase'] == 'live' and far['taken'] >= 1,
              'Far post is what is taken: a cross to the far post (the other side of the goal from the corner)', far)
        # a penalty of yours: the side and the power you pick
        pen = await pg.evaluate("""(() => { __live(12); const F = wSC.model.fouls, was = { stand: F.stand, slide: F.slide, box: F.box }; Object.assign(F, { stand: .99, slide: .99, box: 1 });
          for (let n = 0; n < 600 && wSC.phase === 'live'; n++) { const c = __put(0, 10, 92, 3), d = wSC.L.pl[14]; d.x = 92.6; d.y = 3.3; d.cd = 0; d.stun = 0; if (!(wSC.L.ball.st === 'feet' && wSC.L.ball.h === c)) wSC.give(c); wSC.input({ steer: [0, 0] }); __run(1 / 30); }
          Object.assign(F, was); for (let t = 0; t < 6 && !wSC.choice; t += .1) __run(.1); return { choice: wSC.choice, restart: wSC.G.restart }; })()""")
        if pen['choice'] and pen['choice']['k'] == 'penalty':
            why = await pg.evaluate("wSC.choose({ pick: 'right', pow: 'blast' })")
            pk = await pg.evaluate("({ picked: wSC.picked, k: wSC.L.ball.k, ty: wSC.L.ball.shot && wSC.L.ball.shot.res })")
            check(why == '' and pk['picked'] == {'k': 'penalty', 'pick': 'right', 'pow': 'blast'} and pk['k'] == 'shot', 'a penalty of yours: the side and power you pick are what is struck', pk)
        else:
            check(pen['choice'] is not None, 'a foul by them in their box gives you a penalty on a card (or another restart of yours on its card)', pen)

        # ---------- the shoot-out by hand: your kick by the card, their kick by a swipe ----------
        so = await pg.evaluate("""(() => { for (let n = 0; n < 4000 && wSC.phase !== 'so' && wSC.phase !== 'over'; n++) { wSC.G.score[0] = wSC.G.score[1] = 0; if (wSC.phase === 'take' && wSC.choice) wSC.choose({ pick: wSC.choice.opts[0] }); wSC.run(1e6); __run(.1); }
          for (let t = 0; t < 4 && !(wSC.so && wSC.so.wait); t += .1) __run(.1); return { phase: wSC.phase, so: wSC.so }; })()""")
        check(so['phase'] == 'so' and so['so']['wait'] == 'kick', 'level after extra time: the shoot-out, and your first kick waits for you', so)
        await pg.evaluate("wSC.pause(false)"); await pg.wait_for_selector('#wPitchCard:not([hidden]) [data-psoaim="right"]'); await pg.evaluate("wSC.pause(true)")
        await pg.click('#wPitchCardB [data-ppow="blast"]'); await pg.click('#wPitchCardB [data-psoaim="right"]')
        k1 = await pg.evaluate("(() => { __run(1); return { last: wSC.so.last, cur: wSC.so.cur && wSC.so.cur.st }; })()")
        check(k1['last'] and k1['last']['side'] == 0 and k1['last']['aim'] == 'right' and k1['last']['pow'] == 'blast' and k1['last']['res'] in ('goal', 'save', 'miss') and k1['cur'] == 'kick',
              'your kick: the side and power picked on the card are struck, and it plays out', k1)
        dv = await pg.evaluate("(() => { for (let t = 0; t < 6 && !(wSC.so && wSC.so.wait === 'dive'); t += .1) __run(.1); return wSC.so; })()")
        box = await pg.evaluate("(() => { document.querySelector('#v-pitch canvas').scrollIntoView({ block: 'end' }); const r = document.querySelector('#v-pitch canvas').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, k: r.width / 960 }; })()")
        await pg.mouse.move(box['x'], box['y']); await pg.mouse.down(); await pg.mouse.move(box['x'] + 20 * box['k'], box['y'] - 200 * box['k'], steps=4); await pg.mouse.up()
        k2 = await pg.evaluate("(() => { const pick = wSC.so.cur && wSC.so.cur.pick; __run(1.5); return { pick, last: wSC.so.last }; })()")
        check(dv and dv['wait'] == 'dive' and k2['last'] and k2['last']['side'] == 1 and k2['last']['dive'] == 'left' and k2['last']['early'] is True,
              'their kick: a long swipe up the pitch is an early dive to the left, and the keeper goes that way', {'wait': dv, 'kick': k2['last']})

        # ---------- at phone width: the pad's stick and buttons, and nothing scrolls sideways ----------
        ph = await br.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
        ph.on('pageerror', lambda e: errs.append('phone: ' + str(e)))
        await new_world(ph)
        await ph.evaluate("wPitchGame({ mode: 'play', seed: 5 })")
        await ph.wait_for_function("wSC.phase === 'live'", timeout=20000)
        lay = await ph.evaluate("""(() => { const vis = el => { if (!el || el.hidden) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.left >= -1 && r.right <= innerWidth + 1; };
          const btns = [...document.querySelectorAll('#wPitchBtns button')];
          return { stick: vis(document.getElementById('wPitchStick')), buttons: btns.length, shown: btns.filter(vis).length, labels: btns.map(b => b.textContent), wide: document.documentElement.scrollWidth, w: innerWidth, strip: !!document.getElementById('wSbPitch') && !document.getElementById('wSbPitch').hidden }; })()""")
        check(lay['stick'] and lay['buttons'] >= 3 and lay['shown'] == lay['buttons'] and lay['wide'] <= lay['w'] and lay['strip'],
              'at phone width the stick and the pass, shoot and tackle buttons are on screen, the score strip is up, and nothing scrolls sideways', lay)
        st = await ph.evaluate("""(() => { wSC.pause(true); const r = document.getElementById('wPitchStick').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width }; })()""")
        await ph.evaluate(f"""(() => {{ const el = document.getElementById('wPitchStick'), at = (t, x, y) => el.dispatchEvent(new PointerEvent(t, {{ bubbles: true, pointerId: 7, clientX: x, clientY: y }}));
          at('pointerdown', {st['x']}, {st['y']}); at('pointermove', {st['x']} + {st['w']} * .45, {st['y']}); }})()""")
        stk = await ph.evaluate("({ me: wSC.me, yours: wSC.yoursNow(wSC.me) })")
        check(stk['me'] >= 0 and stk['yours'], 'the stick steers your player', stk)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    print('FAILURES: ' + str(len(FAILS)) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
