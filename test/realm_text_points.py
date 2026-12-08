# Realm: text that points the right way (issue #129, phase 4). Asserts:
#   - the Umbral's Seal: the herald's lines, the opening scene, the unlock's log and the journal say the Seal is won by
#     beating Hollow Aurelia in the Hollow Coliseum (not forged "at the portal"), and the herald names AURELIA and the
#     COLISEUM as links; the Road to Nowhere is east of the Roost in every line;
#   - each keeper's [sport] topic says it is the card game's rule (once) and names, in capitals, the keeper's own topic
#     that puts on a real match there; (review 4) every number in its "real match" part is true: baseball's innings are
#     W_BALL.innings, and each other claim is matched in that sport's own How it works or the keeper's real-match line
#     (no number word goes unchecked); Ma Gristle asks for a fight CARD, not "the CARD" right after the card game;
#   - (review 5) the home-ground tip speaks of the sports grounds outside every city (there are two a city), short;
#   - Halla Frost's hello still names the MATCH and the SNOW once you have a place in the league table;
#   - a story game that waits for a blizzard (Halvard's SNOW, Liss Varo's SOCCER) is played in it; one that doesn't
#     wait for weather is not;
#   - names and places: the rare eggs name their alphas, the Kraken's feat names the Frostspire Cup, q_anck's hint word
#     is HATCHMOTHER (not MOTHER, which links to MOTH), the reward lines of q_brack, q_pepper and q_ilka mention their
#     cards, Gaffer Brack's once-only HONEY does not say come back, the journal's "keeps your reward" names a town and
#     reads "the Crown Coliseum" mid-sentence, the pet egg hints don't say dungeons;
#   - night in the Umbral: by day a lantern offers to rest until dark (the walk to dark from a morning rest is printed
#     as context), and resting until dark leaves the team whole, at night.
# Exits nonzero on failure.
import asyncio, json, sys, os, re, subprocess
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

CLOSE_ALL = """(() => { for (let i = 0; i < 12 && !document.getElementById('modal').hidden; i++) {
  const b = document.querySelector('#modalBox [data-close]') || document.querySelector('#modalBox button'); if (!b) break; b.click(); } })()"""

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={'width': 1300, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await new_journey(pg)

        # ---------- the Umbral's Seal ----------
        u = await pg.evaluate("""(() => { WG.flags.umbral_open = 1; wUmbralUnlock(); const H = DB.chars.uherald, kw = w => wFindTopic(H, w);
          const say = k => wSay('uherald', k).text, caps = s => String(s).match(/\\b[A-Z]{3,}\\b/g) || [];
          const lines = { speech: W_UMB1.speech.join(' '), seal: say('seal'), pieces: say('pieces'), journal: wUmbJournal ? String((wUmbJournal() || [])[1] || '') : '',
            log: WLOG.slice(-20).map(l => l[0]).join(' ') };
          const links = ['AURELIA', 'COLISEUM'].filter(w => caps(lines.seal).includes(w) && kw(w.toLowerCase()));
          const all = [lines.speech, lines.seal, lines.journal, lines.log, say('portal'), say('road'), say('aurelia'), say('coliseum')].join(' ');
          return { lines, links, portal: /bring them to the portal/i.test(all), north: /north of the Roost/.test(all), east: /east of the Roost/.test(say('portal')) && /east of the Roost/.test(say('road')),
            named: { speech: /Hollow Aurelia/.test(lines.speech) && /Hollow Coliseum/.test(lines.speech), journal: /Hollow Aurelia/.test(lines.journal) && /Hollow Coliseum/.test(lines.journal) } }; })()""")
        check(not u['portal'], 'the Umbral: no line says to bring the pieces to the portal', u['lines'])
        check(u['links'] == ['AURELIA', 'COLISEUM'], 'the herald\'s SEAL names AURELIA and the COLISEUM, both links', {'links': u['links'], 'seal': u['lines']['seal']})
        check(u['named']['speech'] and u['named']['journal'], 'the opening scene and the journal name Hollow Aurelia and the Hollow Coliseum', u['named'])
        check(u['east'] and not u['north'], 'the Road to Nowhere is east of the Roost in the herald\'s lines', u)
        north = await pg.evaluate("""(() => { const out = []; const scan = (s, w) => { if (/north of the Roost/.test(String(s))) out.push(w); };
          for (const id in DB.chars) { const C = DB.chars[id]; scan(C.greet, id); for (const k in C.topics || {}) [C.topics[k].t, C.topics[k].t2, C.topics[k].needNo].forEach(s => scan(s, id + '.' + k)); }
          for (const m of Object.values(MAPS)) scan(m.arrive, m.id); (DB.lore || []).forEach((s, i) => scan(s, 'lore ' + i)); return out; })()""")
        check(not north, 'no line in the realm puts the Road to Nowhere north of the Roost', north)

        # ---------- the keepers' [sport] topics point to the real match ----------
        kp = await pg.evaluate("""(() => W_GRDS.map(g => { const K = DB.chars['gk_' + g.id.slice(2)], t = K.topics[g.sport].t, ws = (t.match(/\\b[A-Z]{3,}\\b/g) || []).map(w => w.toLowerCase());
          const real = ws.map(w => wFindTopic(K, w)).filter(k => k && K.topics[k].act && k !== 'game' || (k === 'game' && g.sport === 'baseball'));
          return { g: g.id, card: /^With cards/.test(t) && (t.match(/card game/g) || []).length === 0, real, t: t.slice(-140) }; }))()""")
        bad = [k for k in kp if not (k['card'] and k['real'])]
        check(not bad, 'each keeper\'s [sport] topic says once that it is the card game, and names their own topic for a real match there', bad)
        # the numbers in each "real match" part: [the claim in the keeper's line, where it is true]
        nums = await pg.evaluate("""(() => { const strip = h => String(h).replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ');
          const K = g => DB.chars['gk_' + g.slice(2)], W = n => ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'][n];
          const how = { court: strip(wCourtHowHTML()), rink: strip(wRinkHowHTML()), links: strip(wLinksHowHTML()), lanes: strip(wLanesHowHTML()), shed: strip(wShedHowHTML()),
            lists: strip(wListsHowHTML()), pitch: strip(wPitchHowHTML()), grid: strip(wGridHowHTML()) };
          const T = { g_ballpark: [[W(W_BALL.innings) + ' innings', true]],
            g_court: [['four quarters', /four quarters/.test(how.court)], ['five a side', /five on five/.test(how.court)]],
            g_links: [['my nine', /standing nine/.test(how.links)], ['one ball a side', /each side plays one ball/.test(how.links)]],
            g_lists: [['two to ride and two to squire', /two riders a side \\(the other two of the four are squires\\)/.test(how.lists)]],
            g_lanes: [['one team game', /one team game/.test(how.lanes)], ['five a side', /five bowlers a side/.test(how.lanes)]],
            g_shed: [['four a side', /two rinks of four/.test(how.shed)]],
            g_bowl: [['two halves', /two halves/.test(how.grid)], ['seven a side', /seven a side/.test(K('g_bowl').topics.gridiron.t)]],
            g_ring: [['three bouts', /^Three bouts/.test(K('g_ring').topics.card.t)], ['one at a time', /one at a time/.test(K('g_ring').topics.card.t)]],
            g_rink: [['three periods', /three periods/.test(how.rink)], ['six a side', /five skaters and a goalie a side/.test(how.rink)]],
            g_sheet: [['two halves', /two halves/.test(how.pitch)], ['eleven a side', /eleven a side/.test(how.pitch)]] };
          const NUM = /\\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\\d+)\\b/gi;
          return W_GRDS.map(g => { const t = K(g.id).topics[g.sport].t, real = (t.split('A real match here is ')[1] || ''), claims = T[g.id] || [];
            const wrong = claims.filter(([c, ok]) => !real.includes(c) || !ok).map(([c, ok]) => c + (real.includes(c) ? ' (not true)' : ' (not said)'));
            const loose = (real.match(NUM) || []).filter(n => !claims.some(([c]) => c.split(' ').includes(n.toLowerCase())));
            return { g: g.id, real, wrong, loose }; }); })()""")
        badn = [x for x in nums if x['wrong'] or x['loose'] or not x['real']]
        check(not badn, 'every number in a keeper\'s "real match" line is true (baseball\'s innings from W_BALL.innings), and none goes unchecked', badn)
        ring = await pg.evaluate("({ t: DB.chars.gk_ring.topics.boxing.t, link: wFindTopic(DB.chars.gk_ring, 'card') })")
        check('fight CARD' in ring['t'] and 'about the CARD' not in ring['t'] and ring['link'] == 'card', 'Ma Gristle asks for a fight CARD (still her CARD topic), not "the CARD" after the card game', ring)

        # ---------- the home-ground tip: two grounds a city, in a short line ----------
        tip = await pg.evaluate("TIPS.w_ground[1]")
        check('the sports grounds outside every city' in tip and 'a sports ground outside' not in tip and len(tip) < 260, 'the home-ground tip says the sports grounds (two a city), under 260 characters', {'len': len(tip), 'tip': tip})

        # ---------- Halla Frost, after the league table ----------
        h = await pg.evaluate("""(() => { const real = wMyPlace; try { const before = wSay('gf_sheet', '').text; wMyPlace = () => ({ n: 2, of: 8, played: 3 });
          return { before, after: wSay('gf_sheet', '').text }; } finally { wMyPlace = real; } })()""")
        check('MATCH' in h['after'] and 'SNOW' in h['after'] and 'table' in h['after'], 'Halla Frost\'s hello names the MATCH and the SNOW after the league table line', h)

        # ---------- story games in their weather ----------
        wx = await pg.evaluate("""(() => { const out = {};
          for (const D of W_ADV) D.chapters.forEach((C, ci) => C.steps.forEach((s, si) => { if (s.k !== 'match') return; const ref = D.id + ':' + ci + ':' + si;
            const want = s.cond && s.cond.weather; WG.wx = { day: WG.dayAbs, by: { rime: 'blizzard', tide: 'fog', ember: 'ash', plains: null, bloom: null } };
            const W = { kind: 'adv', ref, region: 'rime', map: 'rimewatch' };
            out[ref] = { who: s.who, want: want || null, got: wMatchWeather(W) }; }));
          return out; })()""")
        snow = {k: v for k, v in wx.items() if v['want'] == 'blizzard'}
        plain = {k: v for k, v in wx.items() if not v['want']}
        check(len(snow) == 2 and all(v['got'] == 'blizzard' for v in snow.values()), 'the story games that wait for a blizzard (Halvard\'s SNOW, Liss\'s SOCCER) are played in it', snow)
        check(all(v['got'] is None for v in plain.values()), 'a story game in town that waits for no weather gets none', {k: v for k, v in plain.items() if v['got']})

        # ---------- names and places ----------
        nm = await pg.evaluate("""(() => { const A = DB.alphas, cap = s => s.replace(/^the /, '');
          const eggs = { vaultegg: A.vaultwarden.name, queenegg: A.emberqueen.name, clutchegg: A.hatchmother.name };
          const sp = id => DB.sideplots.find(s => s.id === id);
          return { eggs: Object.entries(eggs).filter(([k, n]) => !(DB.items[k].name + ' ' + DB.items[k].desc).includes(cap(n))).map(([k, n]) => k + ': ' + DB.items[k].name + ' / ' + n),
            kraken: wStar('kraken').feat, cup: DB.cups.rime.name, anck: wJHintWords(sp('q_anck')), anckTopic: wFindTopic(DB.chars.anck, 'hatchmother'),
            pays: ['q_brack', 'q_pepper', 'q_ilka'].map(id => [id, sp(id).pay]), brack: DB.chars.brack.topics.honey.t2,
            home: { clerk: wAdvHome('clerk'), herald: wAdvHome('herald') },
            pets: [DB.chars.pell.topics.pets.t] }; })()""")
        check(not nm['eggs'], 'each rare egg names its alpha (Captain Nought, the Warren Queen, the Hatch-Mother)', nm['eggs'])
        check(nm['cup'] in nm['kraken'], f'the Kraken\'s feat names the {nm["cup"]}', nm['kraken'])
        check(nm['anck'] == ['HATCHMOTHER'] and nm['anckTopic'] == 'hatchmother', 'q_anck\'s hint word is HATCHMOTHER, Widow Anck\'s topic (not MOTHER, which links to MOTH)', nm)
        check(all(re.search(r'card', pay) for _, pay in nm['pays']), 'the reward lines of q_brack, q_pepper and q_ilka mention their cards', nm['pays'])
        check(not re.search(r'come back|next season', nm['brack'], re.I), 'Gaffer Brack\'s once-only HONEY doesn\'t ask you to come back', nm['brack'])
        check(nm['home']['clerk'] == 'Graftonbury' and nm['home']['herald'] == 'the Crown Coliseum', 'the journal\'s reward lines name a town for Foss and "the Crown Coliseum" for Pim', nm['home'])
        ph = await pg.evaluate("(() => { WG.pets = WG.pets || null; const P = typeof wPets === 'function' ? wPets() : null; if (P) P.owned = []; const el = document.createElement('div'); try { el.innerHTML = wCampPets(); } catch (e) { return 'ERR ' + e; } return el.textContent; })()")
        check('dungeon' not in (ph + ' '.join(nm['pets'])).lower(), 'the pet egg hints don\'t say eggs turn up in dungeons', [ph[:200], nm['pets']])

        # ---------- night in the Umbral: a lantern rests until dark ----------
        ln = await pg.evaluate("""(() => { let at = null; const m = Object.values(MAPS).find(M => String(M.id).startsWith('u:') && Object.values(M.meta || {}).some(x => x.lantern));
          if (!m) return { none: true }; for (const k in m.meta) if (m.meta[k].lantern) at = k.split(',').map(Number);
          const champs = ['nadir_court', 'nadir_links'].map(id => { const C = Object.values(W_NADIR).find(c => c.char === id) || {}; const M = MAPS[C.map] || {}; return { id, map: C.map, kind: M.kind, step: WSTEP_MIN[M.kind] || 2 }; });
          WG.flags.umbral_open = 1; wEnterMap(m.id, at[0], at[1]); WG.min = 7 * 60; RUN.hp = 1;
          const toDark = 20 * 60 - 7 * 60; wUmbLantern(at[0], at[1]);
          const dusk = document.getElementById('wUmbDusk'); if (!dusk) return { champs, toDark, button: false };
          dusk.click(); return { champs, toDark, button: true, night: wIsNight(), min: WG.min, hp: RUN.hp === RUN.maxhp }; })()""")
        if not ln.get('none'):
            print('  from a morning rest to dark: ' + ', '.join(f"{c['id']} ({c['map']}, {c['kind']}): {ln['toDark'] // c['step']} steps" for c in ln['champs']))
        check(ln.get('button') and ln.get('night') and ln.get('hp'), 'by day an Umbral lantern offers to rest until dark: the team whole, and night', ln)
        await pg.evaluate(CLOSE_ALL)

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
