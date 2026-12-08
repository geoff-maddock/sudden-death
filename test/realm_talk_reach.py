# Realm: every quest and story thread can be started from words the player sees (issue #129, phase 1).
# A word becomes a link only when an NPC says it in CAPITALS (wRenderTalk), and the journal switches a side quest on
# only when its giver says one of its hint words (wJHeard). So a keyword nobody shows in capitals can only be found by
# guessing. On a new journey this walks the talk graph and asserts:
#   1. every topic that does something (once, set, give, take, recruit, gold, energy, cards) is reachable: from its
#      NPC's greeting and JOB by following capitalised words in that NPC's own lines, or by a capitalised word in another
#      reachable line that names that NPC (a capitalised word of their name, not a title or a common word, or a keeper's
#      ground by its own name, not its town), or an adventure line they say themselves. Lines count from other people,
#      adventures, signs in places the team can see (a hidden place once its clue is set; never the Umbral's u: maps;
#      a sign, like an item, counts only by naming someone, wherever it stands)
#      and the text of items the team can get without the thread (shops, foraging, road events, chests in open places,
#      gifts of reachable lines). Someone met only on the dark side (on u: maps alone) points only to others there,
#      never to a light-side NPC. A signpost (a topic whose line names one of its own NPC's working topics, such as
#      Halvard's BELL naming CHAPEL) must be a link in that NPC's own lines, not typed. Two in-page mutations prove the
#      rule: JOIN out of Brother Quill's JOB, and LETTER out of Herald Pim's lines, leave those topics unreached;
#   2. for every sideplot, a giver says one of its hint words in capitals in a reachable line;
#   3. every adventure step's keyword appears in capitals, and the person it is with is named, in an earlier rumour,
#      starter line, chapter summary or earlier step; the keyword is also said aloud (a rumour, the starter's line or an
#      earlier step's line, not only the journal's summary); the innkeepers' RUMOURS, where rumours are told, is a link,
#      and Orla's JOB shows LEAGUE as a link;
#   4. every sideplot has a line or a place that completes it, and completing it pays something: gold, an item, energy,
#      fans, a player, a card, or an offer that opens.
# Asserts; exits nonzero on failure.
import asyncio, json, sys, os, subprocess
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
from paths import REALM_URL, REALM_BUILD
from playwright.async_api import async_playwright

FAILS = []
# sideplots known not to pay yet, each with the phase of issue #129 that fixes it
PENDING = {}
def check(ok, what, detail=None):
    print(('ok   ' if ok else 'FAIL ') + what + ('' if ok or detail is None else ': ' + json.dumps(detail)[:900]))
    if not ok: FAILS.append(what)
    return ok

# how a line names a person: a capitalised word of their name (not a title or a common word, matched as written or
# in capitals), or a keeper's ground by its own name (not its town). Shared by asserts 1 and 3.
NAMES = r'''
  const STOP = new Set(['the', 'and', 'old', 'brother', 'sister', 'captain', 'widow', 'herald', 'steward', 'younger', 'doctor', 'coach',
    'referee', 'bosun', 'sir', 'fine', 'ring', 'court', 'dusty', 'young', 'little', 'big', 'mother', 'father']);
  const nameWords = id => {
    const ch = DB.chars[id]; if (!ch) return [];
    const ws = String(ch.name || '').split(/[^A-Za-z]+/).filter(w => w.length >= 3 && /^[A-Z]/.test(w) && !STOP.has(w.toLowerCase()));
    const G = typeof W_GRDS !== 'undefined' && W_GRDS.find(g => 'gk_' + g.id.slice(2) === id);
    if (G) ws.push(G.name.replace(/^The /, ''));
    return ws;
  };
  const named = (text, id) => nameWords(id).some(w => new RegExp('\\b(' + w + '|' + w.toUpperCase() + ')\\b').test(String(text || '')));
'''

GRAPH = r'''() => {
  buildAllMaps();''' + NAMES + r'''
  const caps = s => (String(s || '').match(/\b[A-Z]{3,}\b/g) || []);
  const txts = t => [t.t, t.t2, t.needNo].filter(x => typeof x === 'string');
  const greet = ch => typeof ch.greet === 'string' ? ch.greet : '';
  const works = t => !!(t.once || t.set || t.give || t.take || t.recruit || t.gold || t.giveEn || t.takeEn || t.card || t.cards || t.cardChoice);
  const ids = Object.keys(DB.chars).filter(id => DB.chars[id].topics);
  // per NPC: the topics reachable from the greeting and JOB through that NPC's own capitalised words
  const own = {};
  for (const id of ids) {
    const ch = DB.chars[id], T = ch.topics, seen = new Set(), q = [];
    const push = k => { if (k && T[k] && !seen.has(k)) { seen.add(k); q.push(k); } };
    if (T.job) push('job');
    for (const w of caps(greet(ch))) push(wFindTopic(ch, w.toLowerCase()));
    while (q.length) { const k = q.shift(); for (const s of txts(T[k])) for (const w of caps(s)) push(wFindTopic(ch, w.toLowerCase())); }
    own[id] = seen;
  }
  // a hidden place shows once a reachable line (or an adventure step) sets its clue; until then its signs and chests are unseen
  const hiddenBy = {}; for (const l of DB.locs) if (l.hidden) hiddenBy[l.map] = l.hidden;
  const flags = new Set();
  for (const D of W_ADV) for (const C of D.chapters) for (const s0 of C.steps) for (const f of [].concat(wAdvResolve(s0).set || [])) flags.add(f);
  const open = m => !String(m.id).startsWith('u:') && (!hiddenBy[m.id] || flags.has(hiddenBy[m.id]));
  // items a team can have without the thread: shops, foraging, road events, chests in places it can see, and gifts of reachable lines
  const items = new Set();
  for (const s in DB.shops) for (const k in DB.shops[s]) items.add(k);
  for (const k in DB.forage || {}) items.add(DB.forage[k]);
  for (const e of DB.events || []) for (const c of [].concat(e.choices || [], e.auto ? [e.auto] : [])) for (const k in c.items || {}) items.add(k);
  // lines seen outside talk: adventure lines (rumours only once an innkeeper's RUMOURS is reachable)
  const outside = [];
  for (const D of W_ADV) {
    // [line, who says it]: a step's lines are its person's; summaries and journal notes are nobody's
    const st = D.starter || {}; outside.push([st.t, st.who], [st.learn]);
    for (const C of D.chapters) { outside.push([C.sum]); for (const s0 of C.steps) { const s = wAdvResolve(s0); outside.push([s.t, s.who], [s.learn], [s.win, s.who], [s.tNo, s.who]); } }
  }
  const rumourAt = id => typeof W_TAVERN_INNS !== 'undefined' && W_TAVERN_INNS.includes(id);
  // the fixpoint: a topic is reachable by its own chain, or by a capitalised word in any reachable line, sign or item
  const reach = new Set(), via = {};
  for (const id of ids) for (const k of own[id]) { reach.add(id + '.' + k); via[id + '.' + k] = 'own'; }
  // WORD -> every line it was seen in: { src, npc (who said it, if anyone), text }
  const known = new Map(), seenAt = new Set();
  const learn = (s, src, npc) => { for (const w of caps(s)) { const key = w + '|' + src + '|' + s; if (seenAt.has(key)) continue; seenAt.add(key);
    if (!known.has(w)) known.set(w, []); known.get(w).push({ src, npc, text: s }); } };
  for (const [s, who] of outside) if (s) learn(s, 'an adventure', who);
  // people met only on the dark side (on u: maps and nowhere else): a team reaches them late, in the Umbral, so their
  // lines point only to one another, never to someone on the light side (as open() leaves the u: maps' signs out)
  const darkOnly = new Set(), lightAt = new Set();
  for (const m of Object.values(MAPS)) for (const n of m.npcs || []) (String(m.id).startsWith('u:') ? darkOnly : lightAt).add(n.id);
  for (const id of lightAt) darkOnly.delete(id);
  // a word in someone else's line reaches a topic only when that line is about them: their own line, or one that names
  // them (a sign or an item too); and a dark-side person's line never reaches a light-side person's topic
  const about = (S, id) => S.npc === id || (!(S.npc && darkOnly.has(S.npc) && !darkOnly.has(id)) && named(S.text, id));
  let rumoursKnown = false, changed = true;
  while (changed) {
    changed = false;
    for (const id of ids) { const ch = DB.chars[id]; learn(greet(ch), id + ' greeting', id);
      for (const k in ch.topics) if (reach.has(id + '.' + k)) { const t = ch.topics[k]; for (const s of txts(t)) learn(s, id + '.' + k, id);
        for (const i in t.give || {}) items.add(i); for (const f of [].concat(t.set || [])) flags.add(f); } }
    for (const m of Object.values(MAPS)) if (open(m)) for (const k in m.meta || {}) { const mt = m.meta[k];
      if (mt.text) learn(mt.text, 'a sign in ' + m.id);
      if (mt.chest && DB.chests[mt.chest]) for (const i in DB.chests[mt.chest].items || {}) items.add(i); }
    for (const i of items) if (DB.items[i]) learn((DB.items[i].use || '') + ' ' + (DB.items[i].desc || ''), 'the item ' + i);
    if (!rumoursKnown && ids.some(id => rumourAt(id) && reach.has(id + '.rumours'))) { rumoursKnown = true; for (const D of W_ADV) for (const r of D.rumours || []) learn(r, 'a rumour'); }
    for (const id of ids) { const ch = DB.chars[id];
      for (const k in ch.topics) { const key = id + '.' + k; if (reach.has(key)) continue;
        for (const [w, L] of known) { if (wFindTopic(ch, w.toLowerCase()) !== k) continue; const S = L.find(S => about(S, id));
          if (S) { reach.add(key); via[key] = w + ' from ' + S.src; changed = true; break; } }
      } }
  }
  // adventure keywords are checked by the adventure assert, not as signposts
  const advKw = new Set();
  for (const D of W_ADV) { advKw.add(D.starter.who + '.' + D.starter.kw); for (const C of D.chapters) for (const s0 of C.steps) { const s = wAdvResolve(s0); if (s.who) advKw.add(s.who + '.' + wFindTopic(DB.chars[s.who] || {}, s.kw)); } }
  const out = { unreached: [], signposts: [], side: [], via };
  for (const id of ids) { const ch = DB.chars[id];
    for (const k in ch.topics) { const t = ch.topics[k];
      if (works(t) && !reach.has(id + '.' + k)) out.unreached.push(id + '.' + k);
      // a signpost names one of its own NPC's working topics: it should be a link in that NPC's own lines
      const names = txts(t).flatMap(caps).map(w => wFindTopic(ch, w.toLowerCase())).filter(x => x && x !== k && works(ch.topics[x]));
      if (names.length && !works(t) && !own[id].has(k) && !advKw.has(id + '.' + k)) out.signposts.push(id + '.' + k + ' (names ' + [...new Set(names)].join(', ').toUpperCase() + ')');
    } }
  // 2. sideplots: a giver says a hint word in capitals in a reachable line (or a word that asks the same topic, which
  // switches the quest on just the same: wJHeard)
  for (const sp of DB.sideplots) {
    const g = wJGivers(sp), ws = wJHintWords(sp);
    const said = ws.filter(w => g.some(id => { const ch = DB.chars[id], tk = wFindTopic(ch, w.toLowerCase());
      const lines = [greet(ch), ...Object.keys(ch.topics).filter(k => reach.has(id + '.' + k)).flatMap(k => txts(ch.topics[k]))];
      return lines.some(s => caps(s).some(x => x === w || (tk && wFindTopic(ch, x.toLowerCase()) === tk))); }));
    out.side.push({ id: sp.id, givers: g, words: ws, said });
  }
  out.nTopics = ids.reduce((n, id) => n + Object.keys(DB.chars[id].topics).length, 0);
  out.nWorking = ids.reduce((n, id) => n + Object.values(DB.chars[id].topics).filter(works).length, 0);
  // the Fixed Game's dockhand sends you to Orla about the LEAGUE: her own JOB line shows it as a link too
  { const ch = wChar('adv_orla'), job = ch && ch.topics.job ? ch.topics.job.t : ''; out.orla = { job, link: caps(job).includes('LEAGUE') && !!wFindTopic(ch, 'league') }; }
  // a giver's reason is their own: Old Wenna's jam is not the diver's knees
  out.wenna = DB.chars.wenna.topics.job.t;
  out.rumoursAt = (typeof W_TAVERN_INNS !== 'undefined' ? W_TAVERN_INNS : []).map(id => ({ id, link: own[id] ? own[id].has('rumours') : false }));
  return out;
}'''

ADVENTURES = r'''() => {
  const capsIn = t => new Set((String(t || '').match(/\b[A-Z]{3,}\b/g) || []).map(w => w.toLowerCase()));
  const hits = (set, kw) => [...set].some(w => w === kw || wKwHit(kw, w));
''' + NAMES + r'''
  const out = [];
  for (const D of W_ADV) {
    // seen: every line before the step, the journal's summaries and notes too; spoken: only what somebody says
    const seen = new Set(), spoken = new Set(); let said = '';
    const add = t => { if (!t) return; capsIn(t).forEach(w => seen.add(w)); said += ' ' + t; };
    const say = t => { add(t); if (t) capsIn(t).forEach(w => spoken.add(w)); };
    (D.rumours || []).forEach(say);
    const st = D.starter;
    out.push({ adv: D.id, step: 'starter', who: st.who, kw: st.kw, kwSeen: hits(seen, st.kw), kwSpoken: hits(spoken, st.kw), whoNamed: named(said, st.who) });
    say(st.t); add(st.learn);
    D.chapters.forEach((C, ci) => {
      add(C.sum);
      const steps = C.steps.map(s => wAdvResolve(s));
      steps.forEach((s, si) => {
        if (s.k === 'visit') return;
        const local = new Set(seen), loud = new Set(spoken); let text = said;
        const chain = []; let dep = s.after; while (dep != null) { chain.push(dep); dep = steps[dep].after; }
        if (!C.any) for (let j = 0; j < si; j++) chain.push(j);
        for (const j of chain) for (const t of [steps[j].t, steps[j].learn, steps[j].win]) if (t) { capsIn(t).forEach(w => local.add(w)); text += ' ' + t; }
        for (const j of chain) for (const t of [steps[j].t, steps[j].win]) if (t) capsIn(t).forEach(w => loud.add(w));
        out.push({ adv: D.id, step: ci + ':' + si, who: s.who, kw: s.kw, kwSeen: hits(local, s.kw), kwSpoken: hits(loud, s.kw), whoNamed: named(text, s.who) });
      });
      steps.forEach(s => { say(s.t); say(s.win); add(s.learn); });
    });
  }
  return out;
}'''

# 4: force each sideplot to complete, from the same start, and look at what the team has before and after
PAYS = r'''() => {
  const start = JSON.stringify(WG), runStart = JSON.stringify(RUN);
  const actTopics = id => Object.keys((DB.chars[id] || {}).topics || {}).filter(k => { const t = DB.chars[id].topics[k]; return t.act && !t.once && !t.take && !t.set; });
  const offers = ids => ids.reduce((n, id) => n + actTopics(id).filter(k => { const r = wSay(id, k); return r && r.act; }).length, 0);
  const have = ids => { const h = { gold: RUN.gold, fans: RUN.fans || 0, players: wRoster().length + (WG.wwait || []).length,
    cards: (RUN.deck || []).length, relics: (RUN.relics || []).length, offers: offers(ids) };
    for (const k in WG.items) h['item ' + k] = WG.items[k]; for (const k in WG.energy) h['energy ' + k] = WG.energy[k]; return h; };
  const res = [];
  const realLog = wLog; wLog = () => {};
  try {
    for (const sp of DB.sideplots) {
      WG = JSON.parse(start); Object.assign(RUN, JSON.parse(runStart));
      let hit = null;
      for (const id in DB.chars) for (const k in DB.chars[id].topics || {}) if (DB.chars[id].topics[k].once === sp.id) hit = [id, k];
      let use = null;
      if (!hit) for (const m of Object.values(MAPS)) for (const k in m.meta || {}) { const mt = m.meta[k]; if ((mt.ring && mt.ring.set === sp.id) || (mt.rare && sp.id === 'rare_' + m.id)) use = [m.id, k.split(',').map(Number), mt]; }
      if (!hit && !use) { res.push({ id: sp.id, how: 'nothing completes it' }); continue; }
      const who = hit ? [hit[0]] : [];
      if (hit) { const t = DB.chars[hit[0]].topics[hit[1]];
        for (const f of [].concat(t.need || [])) wSetFlag(f);
        for (const i in t.take || {}) wAddItem(i, t.take[i]);
        for (const e in t.takeEn || {}) WG.energy[e] = (WG.energy[e] || 0) + t.takeEn[e];
        if (t.needNight) WG.min = 23 * 60;
      } else { const rg = use[2].ring; if (rg) { if (rg.need) wSetFlag(rg.need); wAddItem(rg.item, 1); } }
      const a = have(who);
      if (hit) wSay(hit[0], hit[1]);
      else { const m = MAPS[use[0]]; wEnterMap(use[0], m.spawn[0], m.spawn[1]); WG.min = 23 * 60; wUse(use[1][0], use[1][1]); }
      const b = have(who), gained = Object.keys(b).filter(k => b[k] > (a[k] || 0));
      res.push({ id: sp.id, how: hit ? hit.join('.') : use[0], done: !!wFlag(sp.id), gained });
    }
  } finally { wLog = realLog; WG = JSON.parse(start); Object.assign(RUN, JSON.parse(runStart)); }
  return res;
}'''

async def new_journey(pg):
    await pg.goto(REALM_URL); await pg.evaluate('localStorage.clear()'); await pg.goto(REALM_URL)
    await pg.wait_for_function("typeof UI !== 'undefined' && UI.screen === 'title' && !!document.getElementById('bNew')")
    await pg.evaluate("TIPS_SEEN.push(...Object.keys(TIPS))")
    await pg.click('#bNew'); await pg.wait_for_function("!!document.getElementById('cfYes') || !!document.getElementById('wGo')")
    if await pg.evaluate("!!document.getElementById('cfYes')"): await pg.click('#cfYes')
    await pg.wait_for_selector('#wGo'); await pg.click('#wGo')
    await pg.wait_for_function("UI.view === 'world' && !!WG")

async def main():
    subprocess.run(REALM_BUILD, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    async with async_playwright() as p:
        br = await p.chromium.launch(); pg = await br.new_page(viewport={'width': 1300, 'height': 900})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await new_journey(pg)

        g = await pg.evaluate(GRAPH)
        print(f"  {g['nTopics']} topics, {g['nWorking']} that do something, {len(g['side'])} sideplots")
        check(not g['unreached'], '1. every working topic is reachable from words the player sees', g['unreached'])
        check(not g['signposts'], '1. every signpost is a link in its own NPC\'s lines', g['signposts'])
        # the rule looks at who says a word: with JOIN out of Brother Quill's JOB, Tansy's "Say JOIN" (about herself)
        # must not reach his JOIN
        mut = await pg.evaluate("(() => { const T = DB.chars.quill.topics.job, was = T.t; T.t = was.replace(/\\s*If you will have me, I will JOIN\\./, ''); try { return { cut: T.t !== was, g: (" + GRAPH + ")() }; } finally { T.t = was; } })()")
        check(mut['cut'] and 'quill.join' in mut['g']['unreached'], '1. a word in someone else\'s line reaches a topic only when the line is about that person (JOIN out of Quill\'s JOB)', {'cut': mut['cut'], 'unreached': mut['g']['unreached']})
        # and it keeps the dark side's lines there: with LETTER out of Herald Pim's lines, the Umbral double's LETTER must
        # not reach Imelda Foss's
        mut2 = await pg.evaluate("(() => { const H = DB.chars.herald, was = [H.greet, ...Object.values(H.topics).map(t => [t.t, t.t2, t.needNo])]; const low = s => typeof s === 'string' ? s.replace(/\\bLETTER\\b/g, 'letter') : s; H.greet = low(H.greet); for (const t of Object.values(H.topics)) { t.t = low(t.t); t.t2 = low(t.t2); t.needNo = low(t.needNo); } try { return { cut: JSON.stringify(was) !== JSON.stringify([H.greet, ...Object.values(H.topics).map(t => [t.t, t.t2, t.needNo])]), dark: Object.keys(DB.chars).filter(id => /letter/.test(Object.keys(DB.chars[id].topics || {}).join(' ')) && id !== 'herald' && id !== 'clerk'), g: (" + GRAPH + ")() }; } finally { H.greet = was[0]; Object.values(H.topics).forEach((t, i) => { [t.t, t.t2, t.needNo] = was[i + 1]; }); } })()")
        check(mut2['cut'] and 'clerk.letter' in mut2['g']['unreached'], '1. a dark-side person\'s line never reaches a light-side topic (LETTER out of Herald Pim\'s lines)', {'cut': mut2['cut'], 'others with LETTER': mut2['dark'], 'unreached': mut2['g']['unreached'], 'via': mut2['g']['via'].get('clerk.letter')})
        cut = [s for s in g['side'] if not s['said']]
        check(not cut, '2. every sideplot\'s giver says one of its hint words in capitals', [f"{s['id']} ({'/'.join(s['words'])}; givers {s['givers']})" for s in cut])
        check(all(s['givers'] for s in g['side']), '2. every sideplot has a giver', [s['id'] for s in g['side'] if not s['givers']])

        a = await pg.evaluate(ADVENTURES)
        print(f"  {len(a)} adventure steps with a person")
        check(all(x['link'] for x in g['rumoursAt']), '3. every innkeeper shows RUMOURS as a link', [x['id'] for x in g['rumoursAt'] if not x['link']])
        check(all(x['kwSeen'] for x in a), '3. every adventure step\'s keyword is in capitals before it', [f"{x['adv']} {x['step']} {x['who']}: {x['kw'].upper()}" for x in a if not x['kwSeen']])
        check(all(x['kwSpoken'] for x in a), '3. every adventure step\'s keyword is said aloud in capitals before it (not only in the journal)', [f"{x['adv']} {x['step']} {x['who']}: {x['kw'].upper()}" for x in a if not x['kwSpoken']])
        check(g['orla']['link'], '3. Orla Vantage\'s JOB line shows LEAGUE as a link', g['orla'])
        check('knee' not in g['wenna'].lower(), 'Old Wenna\'s JOB gives her own reason, not the diver\'s knees', g['wenna'])
        check(all(x['whoNamed'] for x in a), '3. every adventure step\'s person is named before it', [f"{x['adv']} {x['step']} {x['who']}" for x in a if not x['whoNamed']])

        r = await pg.evaluate(PAYS)
        check(all(x['how'] != 'nothing completes it' for x in r), '4. every sideplot has a line or a place that completes it', [x['id'] for x in r if x['how'] == 'nothing completes it'])
        check(all(x.get('done') for x in r), '4. completing each sideplot sets its flag', [x for x in r if not x.get('done')])
        check(all(x.get('gained') for x in r if x['id'] not in PENDING), '4. every sideplot pays something', [f"{x['id']} ({x['how']})" for x in r if not x.get('gained') and x['id'] not in PENDING])
        for sid, why in PENDING.items():
            # strict: once it pays, this fails, so the entry comes out of PENDING with the fix
            check(any(x['id'] == sid and not x.get('gained') for x in r), f'4. {sid} still pays nothing, as expected until {why} (remove it from PENDING when it pays)')

        check(not errs, 'no page errors', errs[:5])
        await br.close()
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
