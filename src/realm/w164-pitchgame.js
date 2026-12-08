/* w164: soccer from the world (issue #122, phase 5), as w150 is jousting's and w91 hockey's. Your eleven play a rival
   club, or the local side, at the Hoarfrost Pitch: Play (You play), Manage (your side plays on its own, at a Knight's
   skill; the tactic on the bar is your call, and the changes are its own unless you switch Auto subs off) or Simulate
   (the result at once). Sister Hogline's MATCH and the Pitch tab open the match card: the clubs at your tier, each once
   a day, and the exhibition as before. A match needs W_PCU.minOwn players of your own; call-ups fill the eleven.
   Their eleven: at your level plus the tier, with W_SCG.oppBonus points spread over each, their formation and tactic
   their own (a rival keeps the same side until it would be a different level); their skill by tier (a Squire, a Knight,
   an Archmage).
   The result: a win pays XP to everyone in the eleven and on the bench who came on (half to the rest of the team), gold
   and fans by tier (the following, RUN.fans, as every engine's win), and the player of the match a little more; a loss
   a quarter of the XP and costs nothing else. A match never ends level. Every match adds your own players' box lines
   to WG.scstats (call-ups are never recorded), goes in the head to head, the league table for a rival, the record here
   (WG.scg.w and l: the engine's own, as every engine keeps; WG.grd.rec is the card matches') and the last matches on
   the Pitch tab, and the result card shows your side's box score.
   Save and leave keeps the match, and it is waiting when you come back, after a reload too: the match is saved at every
   commit point the engine names (wSC.onSave, #120's rule: a whistle once its changes are made, a set-piece pick, a
   shoot-out pick and each kick as it settles, a change, a power cast, the physio), and every W_SCG.saveMs in play (the
   random stream with it, so it plays on exactly), and as its result settles.
   A match kept already decided is settled as the page loads (w159's wKeptEnds). Concede counts as a loss.
   Habits carried over (WG.scg.habit[club]): your corners, penalties and tactic as that club saw them, so its Archmage
   remembers next time.
   WG.scg   { live: null | { world, snap }, met: { club: dayAbs }, opp: { club: { lvl, team } }, games: [last
            W_SCG.keep], w, l, habit: { club: your habits } }; world = { kind: 'scgame', ref, club, tier, how, day, name,
            ids, cup }, plain data; the end dispatches W_ON_END[kind]. ids: the roster ids of your eleven and bench in the
            engine's order (null for a call-up)
   wPitchProblems(), wStartPitch({ club, how, tier?, kind?, ref?, cup? }), wResumePitch(), wPitchLeaveGame(),
   wPitchConcede(), wOpenPitchCard(), wPitchKeptEnd(), W_ON_END.scgame
   Wraps: wPitchBarNote (wW164PitchBarNote: Save and leave, Concede, Auto subs), wLeavePitch (wW164LeavePitch), wSC.onOver
   and wSC.onPhase (a real match settles, and is kept at whistles), wRunAct (wW164RunAct: 'scmatch'), wNextPrompt
   (wW164NextPrompt: a match waiting after a reload, a kept result's card), wCampPitch and wRenderCamp (wW164CampPitch,
   wW164RenderCamp: Play a match, Resume and the last matches on the Pitch tab), renderHelp (wW164RenderHelp:
   #wHelpPitchGame). */

const W_SCG = { xp: 14, gold: 18, fans: 3, lossShare: .25, benchShare: .5, mvpXp: 5, mySkill: 1,
  // extra rating points for each of their eleven, by tier (phase 12's lab: test/realm_pitch_lab.py, docs/realm/BALANCE.md)
  oppBonus: { 1: 0, 2: 4, 3: 8 }, minutes: 120, keep: 10, saveMs: 12000 };
const W_SCG_HOW = { play: 'Play', manage: 'Manage', sim: 'Simulate' };
const W_SC_LINE_KEYS = ['g', 'a', 'sot', 'sv', 'tk', 'pa', 'yc', 'rc'];
const WSCG = { saved: 0, asked: false, msg: '', keepMode: null, card: '' };
W_PITCH_MODES.manage = { n: 'Manage', title: 'Your side plays on its own. The tactic is your call; the changes are its own unless you switch Auto subs off. You play takes over.' };
(() => { const play = $('wPitchModes').querySelector('[data-pmode="play"]'); play.insertAdjacentHTML('beforebegin', `<button class="ghost" data-pmode="manage" title="${esc(W_PITCH_MODES.manage.title)}">Manage</button>`); })();

function wScg() {
  const B = WG.scg = WG.scg || { live: null, met: {}, opp: {}, games: [], w: 0, l: 0, habit: {} };
  B.met = B.met || {}; B.opp = B.opp || {}; B.games = B.games || []; B.habit = B.habit || {};
  return B;
}
function wPitchLive() { return !!(WG && WG.scg && WG.scg.live); }
function wPitchWorld() { return !!(WSC && WSC.world && wPitchLive()); }
function wPitchProblems() {
  const n = wRoster().length;
  return n < W_PCU.minOwn ? [`Recruit ${W_PCU.minOwn - n} more player${W_PCU.minOwn - n === 1 ? '' : 's'}: a soccer match needs ${W_PCU.minOwn} of your own, and call-ups fill the rest of the eleven.`] : [];
}
const wPitchSkillOf = tier => [W_SCG.mySkill, W_BALL.diff[tier] != null ? W_BALL.diff[tier] : 1];
// a club's own formation and tactic, the same each time (from its name)
function wPitchClubStyle(club) { let h = 7; for (const ch of String(club)) h = (h * 31 + ch.charCodeAt(0)) % 100003; const F = Object.keys(wSC.forms), T = Object.keys(wSC.tacs); return { form: F[h % F.length], tac: T[(h >> 3) % T.length] }; }

// a club's eleven and bench: its own kinds first, at your level plus the tier with the bonus; a rival keeps its side
function wPitchOpp(club, tier) {
  const B = wScg(), lvl = wBallOppLvl(tier), C = club === 'apex' ? Object.assign({}, W_CUP.apexTeam) : wBallTeam(club), k = W_SCG.oppBonus[tier] || 0;
  const cached = club !== 'local' && B.opp[club];
  let team;
  if (cached && cached.lvl === lvl) team = JSON.parse(JSON.stringify(cached.team));
  else {
    const rg = wBallRegion(club), own = rg ? (DB.regions[rg] || {}).kinds || [] : (C.roster || []).map(r => r[1]);
    const pool = own.filter(x => Object.prototype.hasOwnProperty.call(wSC.kinds, x) && x !== '_').concat(W_PCU.cuKinds, Object.keys(wSC.kinds).filter(x => x !== '_'));
    const names = new Set(), mk = kind => {
      const rn = (C.roster || []).find(r => r[1] === kind && !names.has(r[0])), free = (FA_NAMES[kind] || []).filter(x => !names.has(x));
      const p = wMakePlayer({ kind, lvl, n: rn ? rn[0] : free.length ? pick(free) : undefined }, 'opp');
      for (let i = 2; names.has(p.n); i++) p.n = `${p.n.replace(/ \d+$/, '')} ${i}`;
      names.add(p.n);
      return wPitchPlayer(p);
    };
    const kinds = []; for (let i = 0; kinds.length < 14; i++) kinds.push(pool[i % pool.length]);
    const st = wPitchClubStyle(club);
    team = { name: C.name, short: C.short, color: C.color, light: '#f3ead6', form: st.form, tac: st.tac, roster: kinds.map(mk) };
    if (club !== 'local') B.opp[club] = { lvl, team: JSON.parse(JSON.stringify(team)) };
  }
  if (k) team.roster.forEach((p, j) => { const st = wSC.stats; for (let i = 0; i < k; i++) { const s = st[(i * 4 + j) % st.length]; p.r[s] = Math.min(wSC.cap, p.r[s] + 1); } });
  return team;
}
// your eleven and bench for a match, named apart from theirs; ids: roster ids in the engine's order (null for a call-up)
function wPitchSquad(vs) {
  const team = wElevenMine(), ids = team.keys.map(k => typeof k === 'number' ? k : null), theirs = new Set(vs ? vs.roster.map(p => p.n) : []);
  delete team.keys;
  team.roster.forEach((p, i) => { if (ids[i] == null && theirs.has(p.n)) p.n += ' II'; });
  return { team, ids };
}

/* ---------- starting, leaving, coming back ---------- */
function wStartPitch(o) {
  if (!WG || !RUN) return '';
  const probs = wPitchProblems(); if (probs.length) return probs.join(' ');
  const B = wScg(), club = o.club;
  if (B.live) return 'Finish the soccer match you started first.';
  if (!wBallRegion(club) && !CLUBS[club] && club !== 'apex') return '';
  if (!o.cup && B.met[club] === WG.dayAbs) return `${wCap(wBallName(club))} have already played you today. Come back tomorrow.`;
  const how = W_SCG_HOW[o.how] ? o.how : 'play', tier = o.tier || wBallTier(club);
  const opp = wPitchOpp(club, tier), sq = wPitchSquad(opp), mine = sq.team;
  const world = { kind: o.kind || 'scgame', ref: o.ref || null, club, tier, how, day: WG.dayAbs, name: opp.name, ids: sq.ids, cup: !!o.cup };
  if (!o.cup) B.met[club] = WG.dayAbs;
  B.live = { world, snap: null };
  const seed = (Math.random() * 1e9) | 0;
  const opts = { teams: [mine, opp], skill: wPitchSkillOf(tier), mins: wPitchMins(), offside: wPitchOffside(), habits: [B.habit[club] || null, null], seed, powers: true, ground: typeof wScGndRules === 'function' ? wScGndRules() : false };
  if (how === 'sim') { const s = wSC.simMatch(opts); wPitchResultCard(wPitchSettle(s), s); return ''; }
  if (WSCG.keepMode == null) WSCG.keepMode = W_PITCH_MODE;
  W_PITCH_MODE = how;
  wPitchGame(Object.assign({}, opts, { mode: how, title: `${mine.name} against ${opp.name}` }));
  WSC.world = true;
  B.live.snap = wSC.snapshot();
  wPitchBarNote(); wPitchRows();
  wSave();
  return '';
}
function wResumePitch() {
  const L = wPitchLive() && WG.scg.live; if (!L) return;
  if (!L.snap) { wPitchCallOff('The match had not kicked off, so it is called off.'); return; }
  if (L.snap.G && L.snap.G.over) { const msg = wPitchKeptEnd(); if (msg) wPitchResultCard(msg); return; }
  WSC = { over: null, world: true }; wPitchTick(true); W_PITCH_CARDKEY = ''; W_PITCH_AGAIN = null;
  if (WSCG.keepMode == null) WSCG.keepMode = W_PITCH_MODE;
  const why = wSC.restore(JSON.parse(JSON.stringify(L.snap)));
  if (why) { wPitchCallOff(`The saved match could not be picked up (${why}): it is called off.`); WSC = null; return; }
  W_PITCH_MODE = wSC.mode || W_PITCH_MODE;
  $('wPitchTitle').textContent = `${wSC.G.teams[0].name} against ${wSC.G.teams[1].name}`;
  // (Halla has cheered every goal of yours so far: she cheers only the next one)
  WSC.halla = []; WSC.hallaN = wSC.G.log.filter(e => e.k === 'goal').length;
  showView('pitch');
  wPitchBarNote(); wPitchRows(); wPitchBox(); if (typeof wPitchSheet === 'function') wPitchSheet();
}
function wPitchLeaveGame() {
  const L = wPitchLive() && WG.scg.live; if (!L) return wW164LeavePitch();
  if (wPitchWorld() && wSC.G && !wSC.G.over) L.snap = wSC.snapshot();
  const sn = L.snap;
  WSCG.asked = true;
  WSC = null; wPitchModeBack(); wW164LeavePitch();
  if (!sn) return wPitchCallOff(`You leave before the kick-off, so the match against ${wBallName(L.world.club)} is called off.`);
  wLog(`Your soccer match against ${wBallName(L.world.club)} is saved: ${wPitchScore(sn)}. Resume it from the Pitch tab on the Team screen.`, 'd');
  wSave();
}
function wPitchModeBack() { if (WSCG.keepMode != null) { W_PITCH_MODE = WSCG.keepMode; WSCG.keepMode = null; } }
function wPitchCallOff(why) {
  const B = wScg(), L = B.live; if (!L) return;
  B.live = null; if (!L.world.cup) delete B.met[L.world.club];
  wLog(why || `The soccer match against ${wBallName(L.world.club)} is called off. No result.`, 'd');
  wSave();
}
function wPitchConcede() {
  if (!wPitchWorld()) return;
  wSC.pause(true);
  askConfirm('Concede this match?', 'It counts as a loss. A loss at the Pitch costs nothing, but you only get a quarter of the XP.', 'Concede', () => {
    if (!wPitchLive()) return;
    const s = wSC.summary() || {}; s.win = 1; s.text = 'conceded';
    wPitchSettle(s);
    WSC = null; wPitchModeBack(); wW164LeavePitch();
  }, () => { if (WSC) wSC.pause(false); });
  wAfterAsk(() => { if (WSC) wSC.pause(false); });
}
// the score in a snapshot, in words
function wPitchScore(sn) {
  const G = sn.G; if (G.over) return `finished: ${G.teams[G.over.win].name} won ${G.over.score[G.over.win]}-${G.over.score[1 - G.over.win]}`;
  const m = G.so ? 'in the shoot-out' : G.half === 3 ? 'in extra time' : `in the ${G.half === 1 ? 'first' : 'second'} half`;
  return `${G.score[0]}-${G.score[1]}, ${m}`;
}

/* ---------- kept at whistles, and settled at the end ---------- */
const wW164OnPhase = wSC.onPhase;
wSC.onPhase = ph => {
  if (wW164OnPhase) wW164OnPhase(ph);
  if (!wPitchWorld() || !wSC.G || wSC.G.over) return;
  const L = WG.scg.live; L.snap = wSC.snapshot();
  // (every whistle is saved at once, a goal's too: a reload never takes a result back; between whistles, every
  // W_SCG.saveMs, below)
  // (a whistle and a break are saved at their commit point, once the changes at them are made: onSave, below)
  if (['so', 'take', 'set'].includes(ph)) { WSCG.saved = Date.now(); wSave(); }
};
// the engine's commit points: saved at once, a match just decided too (a reload settles that at load: w159)
wSC.onSave = () => { if (!wPitchWorld() || !wSC.G || !wSC.G.teams) return; WG.scg.live.snap = wSC.snapshot(); WSCG.saved = Date.now(); wSave(); };
// in play: kept every W_SCG.saveMs too (a reload picks up where it was, and plays on exactly from there)
setInterval(() => { if (wPitchWorld() && wSC.G && !wSC.G.over && wSC.phase === 'live' && Date.now() - WSCG.saved > W_SCG.saveMs) { WG.scg.live.snap = wSC.snapshot(); WSCG.saved = Date.now(); wSave(); } }, 1000);
const wW164OnOver = wSC.onOver;
wSC.onOver = s => {
  if (WSC && WSC.world && wPitchLive()) { WSC.msg = wPitchSettle(s); WSC.endMode = wSC.mode; wPitchModeBack(); }
  if (wW164OnOver) wW164OnOver(s);
  wPitchBarNote();
  if (WSC && WSC.world && WSC.msg && !LAB) wPitchResultCard(WSC.msg, s);
};
// a match kept after the whistle that decided it: settled now, never left waiting; its card waits for the world
function wPitchKeptEnd() {
  const L = wPitchLive() && WG.scg.live; if (!L || !L.snap || !L.snap.G || !L.snap.G.over) return '';
  const keep = { WSC }; if (wSC.restore(JSON.parse(JSON.stringify(L.snap)))) return '';
  const msg = wPitchSettle(wSC.summary()); WSC = keep.WSC;
  WSCG.asked = true; if (!LAB) WSCG.card = msg;
  return msg;
}
function wPitchSettle(sum) {
  const B = wScg(), L = B.live, W = L.world, S0 = sum || {}, win = S0.win === 0;
  B.live = null;
  const r = win ? 'win' : 'lose', sc = S0.score || [0, 0], us = sc[0], them = sc[1];
  const text = S0.text === 'conceded' ? 'conceded' : `${us}-${them}${S0.by === 'golden' ? ', a golden goal' : S0.by === 'so' && S0.so ? `, ${S0.so[0]}-${S0.so[1]} on penalties` : S0.by === 'short' ? ', awarded' : ''}`;
  if (win) { B.w++; fire('matchWon', { engine: 'pitch' }); } else B.l++;
  // lines for your own players who played (call-ups have no roster id, and are never recorded)
  const S = WG.scstats = WG.scstats || {}, line = {}, played = new Set();
  for (const row of (S0.box && S0.box[0]) || []) {
    const id = W.ids[row.ri]; if (typeof id !== 'number' || !wPlayer(id)) continue;
    played.add(id);
    const T = S[id] = S[id] || { m: 0 }; T.m++; line[id] = {};
    for (const k of W_SC_LINE_KEYS) { T[k] = (T[k] || 0) + (row[k] || 0); line[id][k] = row[k] || 0; }
  }
  const mvp = wPitchMvp(line);
  const base = Math.round(W_SCG.xp * W.tier * (win ? 1 : W_SCG.lossShare));
  for (const p of wRoster()) { const n = played.has(p.id) ? base + (win && mvp === p.id ? W_SCG.mvpXp : 0) : Math.round(base * W_SCG.benchShare); if (n > 0) wGiveXp(p, n); }
  const bits = `XP +${base} for everyone who played${wRoster().some(p => !played.has(p.id)) ? `, +${Math.round(base * W_SCG.benchShare)} for those who didn't` : ''}`;
  let pay = '';
  if (win) { const g = W_SCG.gold * W.tier, f = W_SCG.fans * W.tier; RUN.gold += g; RUN.fans = (RUN.fans || 0) + f; pay = ` +${g} gold, +${f} fans.`; }
  if (CLUBS[W.club]) {
    const H = wH2h(), h = H[W.club] = H[W.club] || { w: 0, l: 0 };
    if (win) h.w++; else h.l++;
    h.last = { r, us, them, sport: 'soccer', day: WG.dayAbs, text };
    try { if (wIsRival(W.club)) wLeagueMine(r); } catch (e) { console.error(e); }
  }
  // your habits as they saw them, for next time against this club
  if (S0.habit && S0.habit[0]) B.habit[W.club] = JSON.parse(JSON.stringify(S0.habit[0]));
  B.games.unshift({ day: WG.dayAbs, club: W.club, name: W.name, tier: W.tier, how: W.how, r, us, them, text, end: S0.by || '', mvp, line });
  B.games.length = Math.min(B.games.length, W_SCG.keep);
  WG.lastMatch = { kind: W.kind, result: r, day: WG.dayAbs, tier: W.tier };
  W.us = us; W.them = them; W.text = text; W.played = [...played]; // the box: starters and anyone who came on
  wEngineEnd(W, r, 'soccer'); // W_ON_END[kind], then notices and personal quests (w5-bridge.js)
  wAdvance(W_SCG.minutes);
  const who = mvp != null && wPlayer(mvp);
  const msg = `Final: ${win ? 'you win' : 'you lose'} ${text} against ${wBallName(W.club)}.${pay} ${bits}${win && who ? `, and +${W_SCG.mvpXp} for ${who.n}, player of the match` : ''}.`;
  wLog(msg, win ? 'g' : 'b');
  wSave();
  return msg;
}
// player of the match: goals and assists, shots on target, tackles and passes a little, a keeper's saves; cards cost
function wPitchMvp(lines) {
  let best = null, bs = 0;
  for (const id in lines) { const s = lines[id], v = s.g * 3 + s.a * 2 + s.sot * .4 + s.tk * .3 + s.pa * .03 + s.sv * .5 - s.yc * .5 - s.rc * 2; if (v > bs + 1e-9) { bs = v; best = +id; } }
  return best;
}
W_ON_END.scgame = function () { };
// the result card: the words, and your side's box score (your own players and call-ups alike, as they played)
function wPitchResultCard(msg, sum) {
  if (LAB) return;
  const rows = sum && sum.box && sum.box[0] ? sum.box[0] : [];
  const box = rows.length ? `<table class="wrpow wcboxt"><tr><th>Player</th><th title="Goals">G</th><th title="Assists">A</th><th title="Shots on target">SoT</th><th title="Tackles won">Tk</th><th title="Passes">Pa</th><th title="Saves">Sv</th></tr>${rows.map(r => `<tr><td>${esc(r.n)}${r.rc ? ' <small>sent off</small>' : r.yc ? ' <small>booked</small>' : ''}</td><td>${r.g || ''}</td><td>${r.a || ''}</td><td>${r.sot || ''}</td><td>${r.tk || ''}</td><td>${r.pa || ''}</td><td>${r.sv || ''}</td></tr>`).join('')}</table>` : '';
  const close = modal(`<header><h3>Full time</h3></header><div class="wmsg"><p>${esc(msg)}</p>${box ? `<div style="overflow-x:auto;max-width:100%">${box}</div>` : ''}</div><div class="row"><button class="btn" id="wPitchOk">Done</button></div>`, () => wDrain());
  $('wPitchOk').focus(); $('wPitchOk').onclick = () => close();
}

/* ---------- the bar in a real match ---------- */
$('wPitchBack').insertAdjacentHTML('beforebegin', '<label class="hint" id="wPitchAutoL" hidden title="In Manage, your side makes its own changes; switch it off and the change card comes to you"><input type="checkbox" id="wPitchAuto" checked> Auto subs</label><button class="ghost" id="wPitchSave" hidden>Save and leave</button><button class="ghost" id="wPitchGive" hidden>Concede</button>');
$('wPitchSave').onclick = () => { $('wPitchSave').blur(); wPitchLeaveGame(); };
$('wPitchGive').onclick = () => { $('wPitchGive').blur(); wPitchConcede(); };
$('wPitchAuto').addEventListener('change', e => { wSC.autoSubs = e.target.checked; e.target.blur(); wPitchRows(true); });
const wW164PitchBarNote = wPitchBarNote;
wPitchBarNote = function () {
  wW164PitchBarNote();
  const real = !!(WSC && WSC.world), live = real && wPitchLive(), yard = !!(WSC && WSC.yard);
  $('wPitchSave').hidden = $('wPitchGive').hidden = !live;
  $('wPitchAgain').hidden = real || yard; $('wPitchBack').hidden = live;
  $('wPitchMins').closest('label').hidden = real || yard; $('wPitchOff').closest('label').hidden = real || yard;
  $('wPitchAutoL').hidden = !(WSC && !WSC.over && wSC.mode === 'manage'); $('wPitchAuto').checked = wSC.autoSubs;
  $('wPitchModes').querySelector('[data-pmode="manage"]').hidden = !real;
  if (real && !live && WSC.msg) $('wPitchNote').textContent = WSC.msg;
  // (a real match is no exhibition: the line under the bar says so only for one; issue #122, phase 11)
  if (live) $('wPitchNote').textContent = $('wPitchNote').textContent.replace(' An exhibition: nothing is won or lost.', '');
};
const wW164LeavePitch = wLeavePitch;
wLeavePitch = function () { if (wPitchWorld()) return wPitchLeaveGame(); wPitchModeBack(); wW164LeavePitch(); if (WG) { wSave(); wDrain(); } };

/* ---------- picking a match ---------- */
function wPitchH2h(club) { const L = ((WG.h2h || {})[club] || {}).last; return L && L.sport === 'soccer' ? L : null; }
function wOpenPitchCard() {
  const probs = wPitchProblems(), B = wScg(), live = wPitchLive();
  const rows = wBallClubs().map(c => {
    const T = wBallTeam(c), tier = wBallTier(c), met = B.met[c] === WG.dayAbs, last = wPitchH2h(c), st = wPitchClubStyle(c);
    const btns = Object.keys(W_SCG_HOW).map(how => `<button class="${how === 'play' ? 'btn' : 'ghost'}" data-scclub="${c}" data-schow="${how}" ${probs.length || met || live ? 'disabled' : ''}>${W_SCG_HOW[how]}</button>`).join('');
    return `<li class="wbcl"><span class="wbsw" style="background:${T.color}"></span><div><b>${esc(T.name)}</b>
      <small>Tier ${tier}: their players are level ${wBallOppLvl(tier)}, and play like a ${W_BALL_SKILL[wPitchSkillOf(tier)[1]]}, ${esc(st.form)}, ${esc(wSC.tacs[st.tac].n.toLowerCase())}.${last ? ` Last soccer match: ${last.r === 'win' ? 'won' : 'lost'} ${esc(last.text || `${last.us}-${last.them}`)}.` : ''}${met ? ' <b>Played you today.</b>' : ''}</small></div>
      <div class="row">${btns}</div></li>`;
  }).join('');
  const close = modal(`<header><h3>Play a match</h3><button class="ghost" data-close>Done</button></header>
    ${probs.length ? `<p class="wbad" role="alert"><b>Club games:</b> ${probs.map(esc).join(' ')}</p>` : ''}${WSCG.msg ? `<p class="wbad">${esc(WSCG.msg)}</p>` : ''}
    ${live ? `<p class="wbad">You have a soccer match waiting. <button class="btn" id="wScResume">Resume it</button></p>` : ''}
    <p class="hint">Eleven a side on the snow with your eleven (the Pitch tab sets the formation, the spots, the bench and the tactic): two halves of ${wPitchMins()} minutes, extra time and penalties if level. <b>Play</b>: you play your side. <b>Manage</b>: your side plays on its own; the tactic is your call, and the changes too if you switch Auto subs off. <b>Simulate</b>: the result now. A win pays ${W_SCG.xp} XP to everyone who played, ${W_SCG.gold} gold and ${W_SCG.fans} fans, times the tier; a loss pays a quarter of the XP and costs nothing else. Each club plays you once a day, and a match takes a couple of hours.</p>
    <ul class="wbclubs">${rows}</ul>
    <p class="hint">Or watch an exhibition: <button class="ghost" id="wScExhib">Rimewatch against Saltmere</button></p>`);
  WSCG.msg = '';
  $('modalBox').querySelectorAll('[data-scclub]').forEach(b => b.onclick = () => {
    close();
    const r = wStartPitch({ club: b.dataset.scclub, how: b.dataset.schow });
    if (r) { WSCG.msg = r; wOpenPitchCard(); }
  });
  const ex = $('wScExhib'); if (ex) ex.onclick = () => { close(); wPitchGame(); };
  const rs = $('wScResume'); if (rs) rs.onclick = () => { close(); wResumePitch(); };
}
(() => {
  const K = DB.chars.gk_sheet; if (!K) return;
  K.topics.job.t += ' Bring your eleven for a MATCH and I will find you a club to play for real.';
  K.topics.match = { t: 'Real soccer, your eleven against a club at your tier, on the snow. I referee, and the abbey bell rings for full time. Five of your own at least; I will find you call-ups for the rest.', act: 'scmatch' };
})();
const wW164RunAct = wRunAct;
wRunAct = function (act, id) { if (act === 'scmatch') return wOpenPitchCard(); return wW164RunAct.apply(this, arguments); };

const wW164NextPrompt = wNextPrompt;
wNextPrompt = function () {
  // (a match kept already decided was settled at the load: its result card shows when the world is free)
  if (!LAB && WSCG.card && !WSC && !WD && !WG.cardOffer && !WG.event && wActive()) { const m = WSCG.card; WSCG.card = ''; wPitchResultCard(m); if (!$('modal').hidden) return true; }
  if (!LAB && wPitchLive() && !WSCG.asked && !WSC && !WD && !WG.cardOffer && !WG.event && wActive()) {
    WSCG.asked = true;
    if (WKEPT && !WKEPT.loading && wPitchKeptEnd()) { const m = WSCG.card; WSCG.card = ''; wPitchResultCard(m); return true; }
    const L = WG.scg.live, sn = L.snap;
    const close = modal(`<header><h3>A soccer match is waiting</h3></header><div class="wmsg"><p>Your match against ${esc(wBallName(L.world.club))} is where you left it${sn ? `: ${esc(wPitchScore(sn))}` : ''}.</p><p class="hint">You can also pick it up later from the Pitch tab on the Team screen.</p></div>
      <div class="row"><button class="btn" id="wScRes">Resume</button><button class="ghost" id="wScLater">Later</button></div>`, () => wDrain());
    $('wScRes').focus();
    $('wScRes').onclick = () => { close(); wResumePitch(); };
    $('wScLater').onclick = () => close();
    return true;
  }
  return wW164NextPrompt();
};

/* ---------- the Pitch tab: Play a match, Resume, and the last matches ---------- */
const wW164CampPitch = wCampPitch;
wCampPitch = function (C) {
  const html = wW164CampPitch(C), probs = wPitchProblems(), live = wPitchLive();
  const play = live ? '<button class="btn" data-scresume>Resume the match</button>' : `<button class="btn" data-scplay ${probs.length ? 'disabled' : ''}>Play a match</button>`;
  const gate = !live && probs.length ? `<p class="hint wball">${esc(probs[0])}</p>` : '';
  return html.replace('<button class="btn" data-fpractice', `${play}<button class="ghost" data-fpractice`).replace(/<\/div>\s*$/, `</div>${gate}${wPitchRecent()}`);
};
function wPitchRecent() {
  const B = WG.scg; if (!B || !B.games.length) return '';
  return `<h5 class="wbrh">Last soccer matches: ${B.w}&ndash;${B.l}</h5><ol class="wstlog">${B.games.slice(0, 5).map(g => `<li><b class="${g.r === 'win' ? 'wgood' : 'wbad'}">${g.r === 'win' ? 'Won' : 'Lost'}</b> ${esc(g.text)} against ${esc(g.name)}<small>day ${g.day}${g.mvp != null && wPlayer(g.mvp) ? `, player of the match ${esc(wPlayer(g.mvp).n)}` : ''}</small></li>`).join('')}</ol>`;
}
const wW164RenderCamp = wRenderCamp;
wRenderCamp = function () {
  wW164RenderCamp();
  const body = $('wCampBody'); if (!body || WCAMP.tab !== 'pitch') return;
  const p = body.querySelector('[data-scplay]'); if (p) p.onclick = () => { WCAMP.close(); wOpenPitchCard(); };
  const r = body.querySelector('[data-scresume]'); if (r) r.onclick = () => { WCAMP.close(); wResumePitch(); };
};

/* ---------- the kick-about wall: practice, nothing at stake ---------- */
const W_SCYARD = { spot: 'sp_maker' };
function wPitchPractice() {
  if (!WG) return '';
  WSC = { over: null, yard: true }; wPitchTick(true); W_PITCH_CARDKEY = ''; W_PITCH_AGAIN = () => wPitchPractice();
  $('wPitchTitle').textContent = 'The kick-about wall: practice';
  const mine = wElevenMine(); delete mine.keys;
  wSC.startYard({ team: mine, mode: W_PITCH_MODE === 'manage' ? 'play' : W_PITCH_MODE });
  showView('pitch');
  wPitchBarNote(); wPitchRows(); wPitchBox();
  return '';
}
const wW164OpenSpot = wOpenSpot;
wOpenSpot = function (id, msg) {
  wW164OpenSpot(id, msg);
  if (id !== W_SCYARD.spot || !WG) return;
  const list = document.querySelector('#modalBox .wbclubs'); if (!list) return;
  list.insertAdjacentHTML('beforeend', `<li class="wbcl"><span class="wbsw" style="background:${W_GRD_COL.soccer}"></span><div><b>Practice at the wall</b><small>Your forward against a keeper: three passes to a teammate's feet, three lofted balls to bring down with a first touch, and three shots. Nothing at stake: no rewards, as often as you like.</small></div>
    <div class="row"><button class="ghost" id="wSpotPitch">Practise</button></div></li>`);
  $('wSpotPitch').onclick = () => { $('modalBox').querySelector('[data-close]').click(); wPitchPractice(); };
};

/* ---------- Halla Frost on the bank ---------- */
const W_HALLA = {
  goal: ['There! In! I could hear it from the bank, through all this snow.', 'A goal! The snow came off the crossbar in one piece. Beautiful.', 'In the net! I may never feel my hands again, and I do not care.', 'Goal! The stove can keep its warmth. I have this.'],
  won: 'You won! I stayed for every minute. The sun never found me once.', lost: 'You lost. It happens on snow. The ball does what it likes. Come back and beat them.',
};
$('wPitchCard').insertAdjacentHTML('beforebegin', '<p id="wPitchBank" class="hint wjtrail" hidden></p>');
const wW164OnPhase2 = wSC.onPhase;
wSC.onPhase = ph => {
  if (wW164OnPhase2) wW164OnPhase2(ph);
  if (ph !== 'dead' || !WSC || WSC.yard || !wSC.G || !wSC.G.log) return;
  const last = wSC.G.log.filter(e => e.k === 'goal').slice(-1)[0], n = wSC.G.log.filter(e => e.k === 'goal').length;
  if (!last || last.side !== 0 || WSC.hallaN === n) return;
  WSC.hallaN = n; const said = pick(W_HALLA.goal); WSC.halla = (WSC.halla || []).concat(said);
  const el = $('wPitchBank'); el.innerHTML = `<b>Halla Frost</b>, on the bank: "${esc(said)}"`; el.hidden = false;
};
(() => {
  const H = DB.chars.gf_sheet; if (!H) return;
  // (her greeting and her JOB lead to her topics)
  H.greet = 'It is always cold out here. I like it: the sun cannot find me. I watch every MATCH from the bank, in the SNOW.';
  H.topics.job = { t: 'My JOB? I watch. Every MATCH at the Hoarfrost Pitch, from the bank, and I cheer when you score. Ask me about the SNOW, if you like.' };
  H.topics.match = { t: 'I watch every match from the bank. Ask me about the last one.' };
  H.topics.snow = { t: 'It falls on the bank, and on me. Sister Hogline sweeps the pitch before every match, so the ball runs true on it. For now the snow is mine.' };
})();
// her word on the last match (her MATCH topic), from the last soccer result
function wHallaLast() { const g = WG && WG.scg && WG.scg.games[0]; return g ? `${g.r === 'win' ? W_HALLA.won : W_HALLA.lost} ${g.text} against ${g.name}.` : 'No match yet. When you play here, I will be on the bank.'; }
(() => { const H = DB.chars.gf_sheet; if (H && H.topics.match) Object.defineProperty(H.topics.match, 't', { get: () => wHallaLast(), configurable: true }); })();
const wW164PitchGame = wPitchGame;
wPitchGame = function (o) { const r = wW164PitchGame(o); if (WSC) { WSC.halla = []; WSC.hallaN = 0; } $('wPitchBank').hidden = true; return r; };

const wW164RenderHelp = renderHelp;
renderHelp = function () {
  wW164RenderHelp();
  const after = $('wHelpPitchTac') || $('wHelpPitchTab') || $('wHelpPitch'); if (!after || $('wHelpPitchGame')) return;
  after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchGame"><b>Soccer matches.</b> Sister Hogline's MATCH, or Play a match on the Pitch tab: your eleven against a club at your tier, once a day each, in Play, Manage (your side plays on its own; the tactic is your call, and the changes if you switch Auto subs off) or Simulate. A win pays XP, gold and fans by the tier; a loss pays a quarter of the XP and costs nothing else. The Stats tab's Soccer view keeps every player's goals, assists, shots on target, saves, tackles, passes and cards (call-ups aren't recorded). Save and leave keeps the match for later, even after a reload. A club remembers your habits from last time: its clever ones read your corners and penalties. The kick-about wall in Rimewatch is practice: passes, first touches and shots, with nothing at stake. Halla Frost watches every match from the bank.</p>`);
};
