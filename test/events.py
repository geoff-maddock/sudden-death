# Events that pay two things pay both, and an event does what its text says (issue #129, phase 2):
#   - the Deck of Many Fates, "Draw two cards": when both draws carry a reward (The Star's rare pick, The Key's
#     trophy) both are kept, in the outcome, on the event panel (one after the other) and through "Back to the map";
#   - Open Tryouts, "Run cuts": the option is offered when two basics are in the deck, and it removes two basics,
#     plain ones first, even when some are upgraded.
#   - (review 1) The Key twice with only one trophy left in the pool: that trophy once, and gold for the second.
#   - (review 3) The Key with no trophy left at all, drawn once or twice: gold for each, said in the text.
#   - (phase 4) every option of every event, 30 times each: its cards and trophies exist, and each reward is one the
#     panel offers whole; (review 4) every option an event offers was played at least once.
#   - (issue #131) The Star offers three different rare cards, or each card once when the pool has fewer.
# The draws are forced by stubbing fate(): its first R() draw picks the face, ri(1, 9). Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import GAME_URL, GAME_BUILD
from playwright.async_api import async_playwright

FAILS = []
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:600]))
    if not ok: FAILS.append(what)
    return ok

# draw two with the deck's two d9 rolls forced; returns the outcome's rewards as a list
DRAW = r'''(rolls) => {
  newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.gold = 100;
  __force(rolls);
  try { const r = EVENTS.find(e => e.id === 'deck').opts()[1].go(); const T = r.then;
    return { text: r.text, list: T == null ? [] : Array.isArray(T) ? T : [T] }; }
  finally { __unforce(); }
}'''
# fate() with its face forced: each call takes the next face from the list (then plays as usual)
FORCE = r'''() => {
  const realFate = fate, realR = R; let seq = [];
  window.__force = rolls => { seq = rolls.slice(); };
  window.__unforce = () => { seq = []; };
  fate = function () {
    if (!seq.length) return realFate();
    const f = seq.shift(); let first = true;
    R = () => { if (first) { first = false; return (f - 0.5) / 9; } return realR(); };
    try { return realFate(); } finally { R = realR; }
  };
}'''
kinds = lambda L: sorted('cards' if isinstance(t, dict) and t.get('cards') else 'relic' if isinstance(t, dict) and t.get('relic') else str(t) for t in L)

async def main():
    subprocess.run(GAME_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1200, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(GAME_URL); await pg.wait_for_function("typeof renderPanel === 'function' && typeof EVENTS !== 'undefined'")
        await pg.evaluate(FORCE)

        # the outcome keeps both rewards
        sk = await pg.evaluate(DRAW, [2, 3])
        check(kinds(sk['list']) == ['cards', 'relic'], 'The Star and The Key: both the rare pick and the trophy are kept', sk)
        kk = await pg.evaluate(DRAW, [3, 3])
        check(kinds(kk['list']) == ['relic', 'relic'] and len({t['relic'] for t in kk['list']}) == 2, 'The Key twice: two different trophies are kept', kk)
        ss = await pg.evaluate(DRAW, [2, 2])
        check(kinds(ss['list']) == ['cards', 'cards'], 'The Star twice: two rare picks are kept', ss)
        one = await pg.evaluate(DRAW, [2, 1])
        check(kinds(one['list']) == ['cards'], 'one reward and one plain draw: the one reward', one)
        # one trophy left in the pool: the second Key gives gold, not the same trophy twice
        last = await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.gold = 100;
          const pool = relicPool(); RUN.relics.push(...pool.slice(1)); const g0 = RUN.gold; __force([3, 3]);
          try { const r = EVENTS.find(e => e.id === 'deck').opts()[1].go(); const L = [].concat(r.then || []);
            return { left: relicPool(), relics: L.map(t => t.relic), gold: RUN.gold - g0, text: r.text }; } finally { __unforce(); } })()""")
        check(last['relics'] == last['left'] and last['gold'] > 0 and 'gold' in last['text'],
              'The Key twice with one trophy left: that trophy once, and gold for the second', last)
        # no trophies left at all: The Key pays gold, drawn once or twice
        none = await pg.evaluate("""(() => { const out = {}; for (const [k, rolls, idx] of [['one', [3], 0], ['two', [3, 3], 1]]) {
          newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.gold = 100; RUN.relics.push(...relicPool()); const g0 = RUN.gold; __force(rolls);
          try { const r = EVENTS.find(e => e.id === 'deck').opts()[idx].go(); out[k] = { then: [].concat(r.then || []), gold: RUN.gold - g0, text: r.text }; } finally { __unforce(); } }
          return out; })()""")
        check(not none['one']['then'] and none['one']['gold'] > 0 and 'gold' in none['one']['text'], 'The Key with no trophy left: gold instead, with text that says so (one draw)', none['one'])
        check(not none['two']['then'] and none['two']['gold'] > 0 and none['two']['text'].count('gold') == 2, 'The Key twice with no trophy left: gold for each (two draws)', none['two'])
        bad = await pg.evaluate("""(() => { const out = []; for (let t = 0; t < 400; t++) { newRun('ironmaw', [0, 1, 2]); const r = EVENTS.find(e => e.id === 'deck').opts()[1].go();
          for (const T of [].concat(r.then || [])) { if (T.cards && !T.cards.every(c => CARDS[c.id])) out.push(JSON.stringify(T)); if ('relic' in T && !RELICS[T.relic]) out.push(JSON.stringify(T)); } } return out; })()""")
        check(not bad, 'every reward the deck gives exists (400 random double draws)', bad[:5])
        # The Star (issue #131): three different rare cards, or as many as the pool has
        star = await pg.evaluate("""(() => { const out = { dup: [], n: 0, small: null, one: null };
          for (let t = 0; t < 300; t++) { newRun('ironmaw', [0, 1, 2]); __force([2]);
            try { const r = EVENTS.find(e => e.id === 'deck').opts()[0].go(), ids = r.then.cards.map(c => c.id); out.n++;
              if (ids.length !== 3 || new Set(ids).size !== 3) out.dup.push(ids); } finally { __unforce(); } }
          const real = cardPool;
          for (const [k, size] of [['small', 2], ['one', 1]]) {
            cardPool = rar => real(rar).slice(0, size); newRun('ironmaw', [0, 1, 2]); __force([2]);
            try { const r = EVENTS.find(e => e.id === 'deck').opts()[0].go(); out[k] = { ids: r.then.cards.map(c => c.id), pool: cardPool('r').map(c => c.id) }; }
            finally { __unforce(); cardPool = real; } }
          return out; })()""")
        check(star['n'] == 300 and not star['dup'], 'The Star offers three different rare cards (300 draws)', star['dup'][:5])
        check(sorted(star['small']['ids']) == sorted(star['small']['pool']) and sorted(star['one']['ids']) == star['one']['pool'],
              'The Star with only two (or one) rare cards in the pool offers each of them once', star)

        # every option of every event, many times over: every card and trophy it gives exists (in the deck, the relics or
        # its reward), and each reward is one the panel can offer (a pick of cards, a trophy, a remove or an upgrade:
        # never cards and a trophy in one, which the panel would show only half of)
        allev = await pg.evaluate("""(() => { const bad = [], seen = {}, offered = {};
          for (const E of EVENTS) for (let t = 0; t < 30; t++) {
            newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.gold = 300; RUN.act = t % 3;
            const opts = (typeof E.opts === 'function' ? E.opts() : E.opts) || [];
            opts.forEach((o, i) => { offered[E.id + ' ' + i] = 1;
              newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.gold = 300; RUN.act = t % 3; RUN.deck.push(mkCard('check'), mkCard('hold'));
              const O = ((typeof E.opts === 'function' ? E.opts() : E.opts) || [])[i]; if (!O || (O.ok && !O.ok())) return;
              const deck0 = RUN.deck.length, rel0 = RUN.relics.slice(); let r;
              try { r = O.go(); } catch (e) { bad.push(E.id + ' ' + i + ': threw ' + e); return; }
              seen[E.id + ' ' + i] = 1;
              for (const c of RUN.deck.slice(deck0)) if (!CARDS[c.id]) bad.push(E.id + ' ' + i + ': deck card ' + c.id);
              for (const k of RUN.relics) if (!rel0.includes(k) && !RELICS[k]) bad.push(E.id + ' ' + i + ': relic ' + k);
              for (const T of [].concat((r && r.then) || [])) {
                if (T === 'remove' || T === 'upgrade') continue;
                if (!T || typeof T !== 'object') { bad.push(E.id + ' ' + i + ': reward ' + JSON.stringify(T)); continue; }
                if (T.cards && 'relic' in T) bad.push(E.id + ' ' + i + ': cards and a trophy in one reward');
                if (T.cards && !(T.cards.length && T.cards.every(c => CARDS[c.id]))) bad.push(E.id + ' ' + i + ': cards ' + JSON.stringify(T.cards));
                if ('relic' in T && T.relic != null && !RELICS[T.relic]) bad.push(E.id + ' ' + i + ': trophy ' + T.relic);
                if (!T.cards && !('relic' in T)) bad.push(E.id + ' ' + i + ': reward the panel cannot offer ' + JSON.stringify(T));
              } });
          }
          return { bad: [...new Set(bad)], n: Object.keys(seen).length, events: EVENTS.length, offered: Object.keys(offered).length,
            missed: Object.keys(offered).filter(k => !seen[k]) }; })()""")
        check(allev['events'] >= 13 and allev['n'] == allev['offered'] and allev['n'] >= 2 * allev['events'], f"every option offered was played: {allev['n']} across {allev['events']} events", allev['missed'])
        check(not allev['bad'], 'every event option gives cards and trophies that exist, each in a reward the panel offers whole', allev['bad'][:8])

        # the panel offers them one after the other: pick the card, then take the trophy
        await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.panel = { t: 'event', id: 'deck' };
          __force([2, 3]); renderPanel(); })()""")
        await pg.click('[data-o="1"]')
        await pg.evaluate("__unforce()")
        before = await pg.evaluate("({ deck: RUN.deck.length, relics: RUN.relics.slice() })")
        await pg.wait_for_selector('[data-ec="0"]'); await pg.click('[data-ec="0"]')
        # the card click draws the panel again at once: the trophy is offered next, or it isn't
        if await pg.evaluate("!!document.getElementById('bTR')"):
            await pg.click('#bTR')
            await pg.wait_for_function("!document.getElementById('bTR')")
        after = await pg.evaluate("({ deck: RUN.deck.length, relics: RUN.relics.slice(), then: RUN.panel && RUN.panel.then })")
        check(after['deck'] == before['deck'] + 1 and len(after['relics']) == len(before['relics']) + 1 and not after['then'],
              'on the panel: the rare pick, then the trophy, both taken', {'before': before, 'after': after})

        # Back to the map with the trophy still waiting takes it, as a single draw's does
        await pg.evaluate("""(() => { newRun('ironmaw', [0, 1, 2]); RUN.path = []; RUN.panel = { t: 'event', id: 'deck' };
          __force([2, 3]); renderPanel(); })()""")
        await pg.click('[data-o="1"]'); await pg.evaluate("__unforce()")
        n0 = await pg.evaluate("RUN.relics.length")
        await pg.wait_for_selector('[data-ec="0"]'); await pg.click('[data-ec="0"]')
        await pg.wait_for_selector('#bEvDone'); await pg.click('#bEvDone')
        n1 = await pg.evaluate("RUN.relics.length")
        check(n1 == n0 + 1, 'Back to the map after the pick still gives the waiting trophy', [n0, n1])

        # Run cuts: two basics go home, plain ones first, upgraded ones when that is all there is
        cuts = await pg.evaluate("""(() => { const basic = c => c.id === 'check' || c.id === 'hold', E = EVENTS.find(e => e.id === 'tryouts'), out = {};
          newRun('ironmaw', [0, 1, 2]); RUN.deck.filter(basic).forEach((c, i) => c.up = i > 0);
          let o = E.opts()[1], n = RUN.deck.filter(basic).length; out.mixed = { ok: o.ok(), before: n }; if (out.mixed.ok) o.go(); out.mixed.after = RUN.deck.filter(basic).length; out.mixed.text = '';
          newRun('ironmaw', [0, 1, 2]); RUN.deck.filter(basic).forEach(c => c.up = true);
          o = E.opts()[1]; n = RUN.deck.filter(basic).length; out.allUp = { ok: o.ok(), before: n }; if (out.allUp.ok) out.allUp.text = o.go().text; out.allUp.after = RUN.deck.filter(basic).length;
          newRun('ironmaw', [0, 1, 2]); const bs = RUN.deck.filter(basic); bs.forEach((c, i) => c.up = i < 2);
          o = E.opts()[1]; const ups = RUN.deck.filter(c => basic(c) && c.up).length; o.go(); out.plainFirst = { upsBefore: ups, upsAfter: RUN.deck.filter(c => basic(c) && c.up).length };
          newRun('ironmaw', [0, 1, 2]); RUN.deck = RUN.deck.filter(c => !basic(c)).concat(RUN.deck.filter(basic).slice(0, 1)); out.one = E.opts()[1].ok();
          return out; })()""")
        check(cuts['mixed']['ok'] and cuts['mixed']['after'] == cuts['mixed']['before'] - 2, 'Run cuts with one plain basic and the rest upgraded removes two', cuts['mixed'])
        check(cuts['allUp']['ok'] and cuts['allUp']['after'] == cuts['allUp']['before'] - 2 and 'Two basics' in cuts['allUp']['text'], 'Run cuts with every basic upgraded removes two', cuts['allUp'])
        check(cuts['plainFirst']['upsAfter'] == cuts['plainFirst']['upsBefore'], 'plain basics go first: the upgraded ones stay when there are two plain ones', cuts['plainFirst'])
        check(cuts['one'] is False, 'Run cuts is not offered with one basic', cuts['one'])

        check(not errs, 'no page errors', errs[:10])
        await b.close()
    sys.exit(1 if FAILS else 0)
asyncio.run(main())
