/* w65: adventures, phase 1 (issue #47): the plumbing. Long story lines across the Realm, in chapters of steps: talk
   to someone about a keyword, go somewhere, win a particular game, make a choice. The design is in
   docs/superpowers/specs/2026-11-05-realm-adventures-design.md.

   Settled with Geoff: progress belongs to the profile, not the journey (a journey that ends halfway leaves the
   adventure where it was, for the next journey on the same profile). A finished adventure stays finished and its
   reward is kept: a reward character lives in one place and recruits on any later journey. Most steps can be tried
   again; a pinnacle step can't, and failing it loses the adventure on that profile for good (the journal keeps it as
   a story that ended badly). An adventure starts only from the right conversation; rumours at the inns point there.

   W_ADV is the table of adventures (empty in this phase: the stories come in later phases; the test adds its own).
   Steps: { k: 'talk', who, kw, need?, tNo?, take?, give? }, { k: 'visit', loc, need?, tNo?, give? },
          { k: 'match', who, kw, engine: card|ball|grid|ring, tier, ids?, sport?, club?, cond?, win, lose },
          { k: 'choice', who, kw, q, opts, right, win, lose }, each with t?, learn?, pinnacle?, after? (a step of the
          same chapter that has to be done first), set? (flags: a clue that reveals a place; kept on every journey by
          wAdvReapply), and for a card match rules: 'old' (w67). need can ask for night, season, weather or tide.
   A match step with always: true counts win or lose (a win sets marks[step.mark], for end.tWin).
   end.unlock is a reward kept for good: a recruit (lvl 'team' joins at the team's level) and/or a relic and cards,
   handed over when the story ends and then once a journey by asking (WG.advRec).
   A chapter's steps go in order, or in any order with any: true. W_ADV_ITEMS are adventure items, kept on the
   profile (not WG.items, which every journey starts empty).

   Storage: pkey('sd-realm-adv') = { a: { advId: { st: 'active'|'won'|'lost', ch, done: [step], items: { id: n },
   learned: [{ t, d }], since, ended?, why? } }, rec: {} }, written the moment anything changes, so reloading a journey
   save can't undo a pinnacle. WG.advRec = { advId: 1 } marks a kept reward handed over this journey, WG.advItems its
   trophy and cards (given at once, while a player can wait for room). Nothing is
   stored in LAB.

   Matches start with kind 'adv' and ref '<advId>:<chapter>:<step>'; W_ON_END.adv checks the result against the
   step's conditions (every engine calls W_ON_END[W.kind]).

   Wraps: wSay (wW65Say: starters, talk steps, the match and choice triggers, reward recruits), wEnterMap
   (wW65EnterMap: visit steps), wStart (wW65Start: the places adventures have shown you, on every journey), wMatchLost (wW65MatchLost: a hardcore loss, which ends the journey without the usual
   dispatch). A game whose night, weather or starter can't be met isn't offered; night and weather are judged as they
   were at kickoff (AS.kick). Calling a ball, football or ring game off before its first pitch, play or bout is no
   result, like "Not yet": not an attempt. The cards, the journal tab, the Bag, rumours and How to play are in w66. */

const W_ADV = [];
const W_ADV_ITEMS = {};
/* @name in a step's strings is filled in when the step is read, from W_ADV_TOKENS[name]() (a later part adds them:
   w69's @fixclub is whichever club the fixer pays on this journey). Learned lines keep to words that stay true on
   every journey, so they don't use them. */
const W_ADV_TOKENS = {};
/* match rules beyond the plain game: what the card says (the rules themselves live with the story that uses them) */
const W_ADV_RULES = { old: 'Old rules: no gear, no set plays, no Hall of Fame cards, and no trophies.' };
const W_ADV_CFG = { key: 'sd-realm-adv', engines: { card: 'the card game', ball: 'baseball', grid: 'football', ring: 'boxing' } };

/* ---------- the store ---------- */
function wAdvKey() { return pkey(W_ADV_CFG.key); }
function wAdvAll() {
  let S; try { S = JSON.parse(localStorage.getItem(wAdvKey()) || 'null'); } catch (e) { S = null; }
  S = S && typeof S === 'object' && !Array.isArray(S) ? S : {};
  return { a: S.a && typeof S.a === 'object' ? S.a : {}, rec: S.rec && typeof S.rec === 'object' ? S.rec : {} };
}
function wAdvSave(S) { if (LAB) return; try { localStorage.setItem(wAdvKey(), JSON.stringify(S)); } catch (e) { } }
function wAdvToday() { return wDateStamp(); }
function wAdv(id) { return W_ADV.find(a => a.id === id) || null; }
function wAdvFill(t) { return typeof t === 'string' && t.includes('@') ? t.replace(/@(\w+)/g, (m, k) => W_ADV_TOKENS[k] ? String(W_ADV_TOKENS[k]()) : m) : t; }
const W_ADV_TOKD = new WeakMap(); // step definition -> whether any of its strings has an @token (worked out once)
function wAdvResolve(step) {
  if (!step || typeof step !== 'object') return step;
  if (!W_ADV_TOKD.has(step)) W_ADV_TOKD.set(step, /@\w/.test(JSON.stringify(step)));
  return W_ADV_TOKD.get(step) ? JSON.parse(JSON.stringify(step), (k, v) => wAdvFill(v)) : step;
}
function wAdvState(id, S) { return (S || wAdvAll()).a[id] || null; }
function wAdvEdit(id, fn) { const S = wAdvAll(), A = S.a[id]; if (!A) return null; fn(A, S); wAdvSave(S); return A; }

/* the steps you can do now: the first not done, or every one not done in an any-order chapter */
function wAdvLive(id, S) {
  const D = wAdv(id), A = wAdvState(id, S);
  if (!D || !A || A.st !== 'active') return [];
  const C = D.chapters[A.ch]; if (!C) return [];
  const open = C.steps.map((step, si) => ({ ch: A.ch, si, step: wAdvResolve(step) })).filter(s => !A.done.includes(s.si) && (s.step.after == null || A.done.includes(s.step.after)));
  return C.any ? open : open.slice(0, 1);
}
function wAdvBegin(id) {
  const D = wAdv(id), S = wAdvAll();
  if (!D || S.a[id]) return false;
  S.a[id] = { st: 'active', ch: 0, done: [], items: {}, learned: [], since: wAdvToday() };
  if (D.starter && D.starter.learn) S.a[id].learned.push({ t: D.starter.learn, d: wAdvToday() });
  wAdvSave(S);
  if (WG && !LAB) wLog(`A new adventure: ${D.title}.`, 'g');
  return true;
}
function wAdvLearn(id, t) { if (t) wAdvEdit(id, A => A.learned.push({ t, d: wAdvToday() })); }
function wAdvPay(pay, from) {
  if (!pay || !RUN || (WG && WG.advDead)) return;
  if (pay.gold) { RUN.gold += pay.gold; wLog(`Received ${pay.gold} gold.`, 'm'); }
  if (pay.fans) { RUN.fans = (RUN.fans || 0) + pay.fans; wLog(`${pay.fans} new fans.`, 'm'); }
  if (pay.cards) wPayCards({ cards: pay.cards }, from);
  for (const k in pay.items || {}) { wAddItem(k, pay.items[k]); wLog(`Received ${pay.items[k]} ${(DB.items[k] || {}).name || k}.`, 'm'); }
}
function wAdvItemsMove(A, take, give) {
  for (const k in take || {}) { A.items[k] = (A.items[k] || 0) - take[k]; if (A.items[k] <= 0) delete A.items[k]; }
  for (const k in give || {}) A.items[k] = (A.items[k] || 0) + give[k];
}
function wAdvHas(A, take) { return Object.keys(take || {}).every(k => (A.items[k] || 0) >= take[k]); }
/* a step is done: its items move, the chapter (and then the adventure) completes once every step is done */
function wAdvDone(id, si) {
  const D = wAdv(id), S = wAdvAll(), A = S.a[id];
  if (!D || !A || A.st !== 'active' || A.done.includes(si)) return;
  const C = D.chapters[A.ch], step = wAdvResolve(C.steps[si]);
  let chDone = false, won = false;
  wAdvItemsMove(A, step.take, step.give);
  for (const k in step.give || {}) if (WG && !LAB) wLog(`Found: ${(W_ADV_ITEMS[k] || {}).n || k}.`, 'm');
  if (step.learn) A.learned.push({ t: step.learn, d: wAdvToday() });
  A.done.push(si);
  if (A.done.length >= C.steps.length) { chDone = true; A.ch++; A.done = []; if (A.ch >= D.chapters.length) { won = true; A.st = 'won'; A.ended = wAdvToday(); } }
  wAdvSave(S);
  const flags = [].concat(step.set || []); for (const f of flags) wSetFlag(f); if (flags.length) wInvalidate('world');
  if (chDone) { wAdvPay(C.pay, D.title); if (!won && WG && !LAB) wLog(`${D.title}: chapter done. ${D.chapters[A.ch].t}.`, 'g'); }
  if (won) wAdvWin(id, A);
}
/* the places an adventure has shown you stay shown on every journey: the flags its done steps set (on a journey's
   start or load: wW65Start) */
function wAdvReapply(S) {
  if (!WG) return;
  S = S || wAdvAll(); let any = false;
  const put = f => { for (const x of [].concat(f || [])) if (!WG.flags[x]) { WG.flags[x] = 1; any = true; } };
  for (const D of W_ADV) {
    const A = S.a[D.id]; if (!A) continue;
    D.chapters.forEach((C, ci) => C.steps.forEach((st, si) => { if (ci < A.ch || (ci === A.ch && A.done.includes(si))) put(wAdvResolve(st).set); }));
  }
  if (any) wInvalidate('world');
}
/* the reward kept for good, handed over once a journey: a player (who needs room on the team), a trophy, cards.
   Returns 'given', 'full' (a player waits until there's room), 'already' or 'none' */
function wAdvGiveKeep(D) {
  const U = D.end && D.end.unlock; if (!U) return 'none';
  WG.advRec = WG.advRec || {}; WG.advItems = WG.advItems || {};
  if (WG.advRec[D.id] && WG.advItems[D.id] == null) WG.advItems[D.id] = 1; // a save from before advItems: handed over already
  if (WG.advDead) return 'none'; // (a hardcore journey that is ending gets nothing)
  let gave = false;
  // the trophy and cards come at once; only a player waits for room on the team
  if (!WG.advItems[D.id]) {
    WG.advItems[D.id] = 1;
    if (U.relic && RELICS[U.relic] && !RUN.relics.includes(U.relic)) { gainRelic(U.relic); wLog(`Received the ${RELICS[U.relic].n}.`, 'm'); gave = true; }
    if (U.cards) { wPayCards({ cards: U.cards }, D.title); gave = true; }
  }
  if (!U.recruit) { WG.advRec[D.id] = 1; return gave ? 'given' : 'already'; }
  if (wRoster().some(p => p.n === U.recruit.n)) return 'already'; // (one you let go can be asked back)
  if (!LAB && wRoster().length >= W_PARTY.max) return 'full';
  WG.advRec[D.id] = 1;
  wRecruitTopic(Object.assign({}, U.recruit, U.recruit.lvl === 'team' ? { lvl: wStarLvl() } : {}));
  return 'given';
}
function wAdvKeepLine(D, got) {
  const U = D.end.unlock, who = U.recruit && U.recruit.n;
  if (got === 'given') return U.t || (who ? `${who} joins you.` : 'This is yours.');
  if (got === 'full') return `${who} would join you, but your team is full. Make room and ask again.`;
  return who ? `${who} is already with you.` : U.t2 || 'You have it already.';
}
/* the ending's words: a better one when the step it names was won (end.tWin, end.winMark) */
function wAdvEndText(D, A) { const E = D.end || {}; return E.tWin && A && A.marks && A.marks[E.winMark || 'won'] ? E.tWin : E.t || ''; }
function wAdvWin(id, A) {
  const D = wAdv(id); if (!D) return;
  const E = D.end || {};
  if (WG && !LAB) wLog(`${D.title}: ${wAdvEndText(D, A || wAdvState(id)) || 'the end'}`, 'g');
  wAdvPay(E.pay, D.title);
  if (WG && RUN && E.unlock && wAdvGiveKeep(D) === 'full') wLog(`${E.unlock.recruit.n} will join you when there's room on the team: ask ${wChar(E.unlock.at).name} about ${E.unlock.kw.toUpperCase()}.`, 'm');
  if (E.feat && typeof wStarsAll === 'function') { const S = wStarsAll(); if (!S.un[E.feat]) { S.un[E.feat] = wAdvToday(); wStarsSave(S); } }
}
function wAdvLose(id, why) {
  const D = wAdv(id);
  const A = wAdvEdit(id, A => { if (A.st !== 'active') return; A.st = 'lost'; A.ended = wAdvToday(); A.why = why || ''; });
  if (A && D && WG && !LAB) wLog(`${D.title}: ${D.lostText || 'it ended badly.'}`, 'd');
}

/* ---------- talk and places ---------- */
function wAdvNeedMet(need) {
  if (!need) return true;
  if (need.night && !wIsNight()) return false; // (the same night as a match's night condition)
  if (need.season && wSeason() !== need.season) return false;
  if (need.weather && wWeather(wRegionHere()) !== need.weather) return false;
  if (need.tide && (typeof wTide !== 'function' || wTide() !== need.tide)) return false;
  return true;
}
/* the speaker's own answer on a live story step's word (issue #131): the Ballpark keeper's DIAMOND is the Diamond
   Cup, Ma Gristle's BOUT her exhibition bout. While the step is live the word starts the story, so its card offers
   their answer too (wAdvOwnRow, w66); with no step live the word is theirs as before. The answer comes from their
   whole talk chain with the adventures quiet (wAdvQuiet), so it is what asking the word would say and do without the
   step: its text and act after every wrap, its gates, once, give and take, and the journal hearing it. Kept in
   W_ADV_ASIDE for the card the step's act opens next; null when the speaker has no topic of their own there */
let wAdvQuiet = false, W_ADV_ASIDE = null;
function wAdvOwnTopic(who, kw) { const ch = DB.chars[who]; return ch && kw ? wFindTopic(ch, kw) : null; }
function wAdvOwnSay(who, kw) {
  if (!wAdvOwnTopic(who, kw)) return null;
  wAdvQuiet = true;
  try { const r = wSay(who, kw); return r && r.key && r.text != null ? { text: r.text, act: r.act || null, key: r.key } : null; }
  finally { wAdvQuiet = false; }
}
// a count in a step's line, in words ("three innings")
const wAdvNum = n => ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'][n] || String(n);
/* returns { text, act?, key } when an adventure answers, or null to let the character answer as usual */
function wAdvTalk(id, kw) {
  if (!WG || !kw || wAdvQuiet) return null;
  const S = wAdvAll();
  for (const D of W_ADV) {
    const A = S.a[D.id] || null;
    // the reward character, once per journey
    const U = D.end && D.end.unlock;
    if (A && A.st === 'won' && U && U.at === id && wKwHit(U.kw, kw)) {
      // marked only once given: with a full team a player waits until you make room
      return { text: wAdvKeepLine(D, wAdvGiveKeep(D)), key: U.kw };
    }
    // the start
    const St = D.starter;
    if (!A && St && St.who === id && wKwHit(St.kw, kw)) {
      if (St.need && [].concat(St.need).some(f => !wFlag(f))) continue;
      wAdvBegin(D.id);
      return { text: wAdvFill(St.t) || `${D.title}.`, key: St.kw };
    }
    // the live steps
    for (const L of wAdvLive(D.id, S)) {
      const s = L.step;
      if (s.k === 'visit' || s.who !== id || !wKwHit(s.kw, kw)) continue;
      if (s.k === 'match' || s.k === 'choice') {
        const own = wAdvOwnSay(id, kw);
        W_ADV_ASIDE = own ? Object.assign({ who: id, ref: `${D.id}:${L.si}` }, own) : null;
        return { text: s.t || (s.k === 'match' ? 'A game, then. Here is what it takes.' : s.q || 'Think it over.'), act: `adv:${D.id}:${L.si}`, key: s.kw };
      }
      if (!wAdvNeedMet(s.need)) return { text: s.tNo || 'Not yet.', key: s.kw };
      if (s.take && !wAdvHas(A, s.take)) return { text: s.tNo || 'Not yet.', key: s.kw };
      wAdvDone(D.id, L.si);
      return { text: s.t || 'Good.', key: s.kw };
    }
  }
  return null;
}
function wAdvVisit(mapId, S) {
  if (!WG) return;
  S = S || wAdvAll();
  for (const D of W_ADV) for (const L of wAdvLive(D.id, S)) {
    const A = wAdvState(D.id); if (!A || A.st !== 'active' || A.ch !== L.ch) break; // a visit just finished the chapter
    const s = L.step; if (s.k !== 'visit') continue;
    const loc = DB.locs.find(l => l.id === s.loc); if (!loc || loc.map !== mapId) continue;
    if (!wAdvNeedMet(s.need)) { if (s.tNo) wLog(s.tNo, 'd'); continue; }
    if (s.t) wLog(s.t, 'm');
    wAdvDone(D.id, L.si);
  }
}
const wW65Say = wSay;
wSay = function (id, kw) {
  const k = (kw || '').trim().toLowerCase();
  let r = null;
  try { r = wAdvTalk(id, k); } catch (e) { console.error(e); }
  if (!r) return wW65Say(id, kw);
  try { if (typeof wJHeard === 'function') wJHeard(id, k, r); } catch (e) { console.error(e); }
  return r;
};
const wW65EnterMap = wEnterMap;
wEnterMap = function (id, x, y) {
  const r = wW65EnterMap(id, x, y);
  try { wAdvVisit(id); } catch (e) { console.error(e); }
  return r;
};
const wW65Start = wStart;
wStart = function (save, opts) {
  const r = wW65Start(save, opts);
  try { wAdvReapply(); } catch (e) { console.error(e); }
  return r;
};

/* ---------- matches ---------- */
function wAdvRef(ref) { const [id, ch, si] = String(ref || '').split(':'); return { id, ch: +ch, si: +si }; }
function wAdvStep(id, si) { const D = wAdv(id), A = wAdvState(id); return D && A && D.chapters[A.ch] ? wAdvResolve(D.chapters[A.ch].steps[si]) || null : null; }
function wAdvCondText(step) {
  const c = step.cond || {}, out = [];
  if (c.margin) out.push(`Win by at least ${c.margin}.`);
  if (c.starter) {
    const who = c.starter.pid != null ? (wRoster().find(p => p.id === c.starter.pid) || {}).n : null;
    out.push(who ? `${who} must start.` : `A ${wKindName(c.starter.kind).toLowerCase()} must start.`);
  }
  if (c.night) out.push('At night.');
  if (c.weather) out.push(`In the ${c.weather}.`);
  if (step.rules && W_ADV_RULES[step.rules]) out.push(W_ADV_RULES[step.rules]);
  if (!out.length) out.push('Win.');
  return out;
}
/* who starts in each engine: the card game's starters, the nine, the seven (not the bench), the card's fighters */
function wAdvStarted(cond, W, eng) {
  const hit = pid => { const p = wRoster().find(q => q.id === pid); return !!p && (cond.pid != null ? p.id === cond.pid : p.kind === cond.kind); };
  if (eng === 'grid') return W && Array.isArray(W.ids) ? W.ids.slice(0, W_GFR.side).some(hit) : wSevenSync().ids.slice(0, W_GFR.side).some(hit);
  if (eng === 'ring') return W && Array.isArray(W.ids) ? W.ids.some(hit) : true; // fighters are picked at the pairing, after the card
  if (eng === 'ball') return !!WG.nine && WG.nine.order.some(o => hit(o.id));
  return wStarters().some(p => hit(p.id));
}
/* what stops this game counting if you played it now: a game that can't be met isn't offered */
function wAdvUnmet(step) {
  const c = step.cond || {}, out = [], eng = step.engine || 'card';
  if (c.night && !wIsNight()) out.push('It has to be played at night. Come back after dark.');
  if (c.weather && wWeather(wRegionHere()) !== c.weather) out.push(`It has to be played in the ${c.weather}.`);
  if (c.starter && !wAdvStarted(c.starter, null, eng)) out.push(`${wAdvCondText({ cond: { starter: c.starter } })[0].replace(' must start.', '')} isn't starting. Change your lineup on the Team screen.`);
  return out;
}
function wAdvStartMatch(id, si, how) {
  const A = wAdvState(id), step = wAdvStep(id, si);
  if (!A || A.st !== 'active' || !step || step.k !== 'match') return 'That game is not on.';
  const unmet = wAdvUnmet(step); if (unmet.length) return unmet.join(' ');
  const ref = `${id}:${A.ch}:${si}`, tier = step.tier || 1, eng = step.engine || 'card';
  // night and weather are judged as they were at kickoff, kept here, so nothing between kickoff and the result changes them
  wAdvEdit(id, A2 => { A2.kick = { ref, night: wIsNight() ? 1 : 0, wx: wWeather(wRegionHere()) || null }; });
  if (eng === 'card') {
    // against a club, its own side (as a league grudge match is: a rival game led by the captain)
    const club = step.club && CLUBS[step.club] ? step.club : null;
    startMatch({ type: club ? 'rival' : step.type || 'normal', tier, ids: step.ids, sport: step.sport, card: false, name: step.name || (club ? wClubCaptain(club) : null), world: { kind: 'adv', ref, rules: step.rules || null } });
    return '';
  }
  const o = { club: step.club || 'local', how: how || 'play', tier, kind: 'adv', ref };
  // a story game is on whenever the story says (an engine otherwise turns away a second game with a club in a day)
  const St = { ball: wBall, grid: wGfg, ring: wBxg }[eng]; if (St) delete St().met[o.club];
  const f = { ball: wStartBall, grid: wStartGrid, ring: wStartRing }[eng];
  return f ? f(o) || '' : 'That game is not on.';
}
function wAdvMatchFacts(r, W) {
  W = W || {};
  let us = W.us, them = W.them;
  if (us == null && RUN && RUN.games && RUN.games.length) { const g = RUN.games[RUN.games.length - 1]; us = g.us; them = g.them; }
  return { win: r === 'win', us: us || 0, them: them || 0 };
}
function wAdvCondMet(step, facts, W, kick) {
  if (!facts.win) return false;
  const c = step.cond || {}, eng = step.engine || 'card';
  if (c.margin && facts.us - facts.them < c.margin) return false;
  if (c.starter && !wAdvStarted(c.starter, W, eng)) return false;
  if (c.night && !(kick ? kick.night : wIsNight())) return false;
  if (c.weather && (kick ? kick.wx : wWeather(wRegionHere())) !== c.weather) return false;
  return true;
}
W_ON_END.adv = function (r, ref, W) {
  const R = wAdvRef(ref), A = wAdvState(R.id), D = wAdv(R.id);
  if (!A || !D || A.st !== 'active' || A.ch !== R.ch || !wAdvLive(R.id).some(L => L.si === R.si)) return;
  const step = wAdvResolve(D.chapters[R.ch].steps[R.si]), kick = A.kick && A.kick.ref === ref ? A.kick : null;
  const met = wAdvCondMet(step, wAdvMatchFacts(r, W), W, kick);
  // a game that counts win or lose (always): a win marks it, for the better ending
  if (step.always) {
    if (met && step.mark) wAdvEdit(R.id, A2 => { A2.marks = Object.assign({}, A2.marks, { [step.mark]: 1 }); });
    const line = met ? step.win : step.lose; if (line) wLog(line, met ? 'g' : 'm');
    wAdvDone(R.id, R.si); return;
  }
  if (met) { if (step.win) wLog(step.win, 'g'); wAdvDone(R.id, R.si); return; }
  if (step.pinnacle) { wAdvLose(R.id, step.lose || 'You lost.'); return; }
  if (step.lose) wLog(step.lose, 'd');
};
/* hardcore: a lost card match ends the journey without the usual dispatch, so the adventure hears of it here */
const wW65MatchLost = wMatchLost;
wMatchLost = function (result) {
  const W = RUN && RUN.pending && RUN.pending.world;
  // (the story is told, but nothing is paid into a journey that is about to end: WG.advDead)
  if (WG && WG.hardcore && W && W.kind === 'adv') { WG.advDead = 1; try { W_ON_END.adv('lose', W.ref, W); } catch (e) { console.error(e); } finally { delete WG.advDead; } }
  return wW65MatchLost(result);
};
function wAdvChoose(id, si, i) {
  const A = wAdvState(id), step = wAdvStep(id, si);
  if (!A || A.st !== 'active' || !step || step.k !== 'choice' || !wAdvLive(id).some(L => L.si === si)) return;
  if (i === step.right) { if (step.win) wLog(step.win, 'g'); wAdvDone(id, si); return; }
  if (step.pinnacle) { wAdvLose(id, step.lose || 'That was wrong.'); return; }
  if (step.lose) wLog(step.lose, 'd');
}
