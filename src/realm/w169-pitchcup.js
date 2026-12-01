/* w169: the Frost Boot, the weekly soccer cup, and league fixtures at the Hoarfrost Pitch (issue #122, phase 10), as
   w157 is the Lists' Gilded Lance and w150 their fixtures.
   - League fixtures at the Pitch (w24): your fixture there is a soccer match (Play, Manage or Simulate) instead of a
     card match, and the clubs' own fixtures there are played on the engine. A win is two points on the table and the
     fixture's fans, and either way the fixture is done. The ground's card still offers the card match (GAME) as before.
   - The Frost Boot, every week at the Pitch (ask Sister Hogline about the CUP, or use the button on the Pitch tab or the
     match card). Eight clubs in a bracket through w45b: you, rival clubs and the regions' own sides. Three rounds of one
     match each (the final too): a weaker eleven in the quarter-final, then elevens at your own level (the tier: their
     level and how well they play). You play your own matches (Play, Manage or Simulate, as any soccer match: save and
     leave, resume, concede) and the rest of each round is played on the same engine once yours is done. Nobody goes
     home level: extra time, then penalties. Lose and you're out; the rest of the bracket is played to a champion. Win the
     final and Sister Hogline hands over the Frost Boot for the week: gold, fans, a pick of soccer cards, a piece of
     soccer gear you don't have from W_PITCH_KIT.prize (w166; gold once you have them all) and one of each potion in
     that list (Hogline's Hot Cider), a line in the journal (the medal) and a place on the Wall of Awards.
   The cup's key is 'sccup' (WG.sccup, the world-game kind and W_BRACKETS.sccup), as the other cups' are.

   WG.sccup  { week, field: [8 ids, 'me' first], round: 0..2, games: [[{ a, b, ra, rb, w, end }]] by round, pending, show,
               out, done, champ } or null. end: '' | 'p' (on penalties: the score level, the shoot-out decided it) |
               'g' (a golden goal) | 'c' (conceded). Plain JSON, as WG.jtcup.
   WG.sccupWins, WG.sccupLog: [{ year, day }]
   W_FBOOT   the numbers; W_FBOOT.force ('win' | 'lose') settles your next cup match that way in the bracket (its row's
             score turned round to fit), for tests and the bot; the match's own record keeps the real result.
   wBootEnter(), wBootPlay(how), wBootCatchUp(), wOpenBoot(), wBootWon(), wBootSim(a, b, tier), wPitchSimClubs(a, b,
   tier), wScfixPlay(how), W_ON_END.sccup, W_ON_END.scfix
   A league result decided in the shoot-out carries so: 1 (a golden goal gg: 1), and reads so (wResultText).
   Wraps: wResultText (wW169ResultText: on penalties, with a golden goal), wNextPrompt (wW169NextPrompt: the rest of the round, then the bracket), wCampPitch and wRenderCamp
   (wW169CampPitch, wW169RenderCamp: a Frost Boot button), wOpenPitchCard (wW169OpenPitchCard: the cup), wRunAct
   (wW169RunAct: 'sccup'), wWallText (wW169WallText), wSimAt (wW169SimAt: the clubs' fixtures at the Pitch on the
   engine), wOpenGrdCard (wW169OpenGrdCard: your fixture's row plays on the engine), renderHelp (wW169RenderHelp:
   #wPitchHowCup, #wHelpPitchCup). */

const W_FBOOT = {
  fee: 40, size: 8,
  tiers: [1, 2, 2],               // the tier of each round: a weaker eleven, then two at your level (as the Gilded Lance)
  rounds: ['Quarter-final', 'Semi-final', 'Final'],
  prize: { gold: 150, fans: 20, pick: 3 },
  force: null
};
const W_PITCH_CUP = { gold: 60 };
const W_SCFIX = { g: 'g_sheet', tier: 2 };
const wBootGear = () => W_PITCH_KIT.prize.filter(id => W_PITCH_GEAR[id]);
const wBootPots = () => W_PITCH_KIT.prize.filter(id => !W_PITCH_GEAR[id] && DB.items[id]);
const wBootPotN = () => wBootPots().map(id => `a ${DB.items[id].name}`).join(' and ');
// (the end of a match on the engine, as the bracket marks it)
const wScEnd = by => by === 'so' ? 'p' : by === 'golden' ? 'g' : '';
W_BRACKETS.sccup = { K: W_FBOOT, name: 'Frost Boot', me: 'your eleven', store: 'games', view: 'pitch', verb: 'played', busy: 'Finish the soccer match you started first.',
  live: () => wPitchLive(), base: () => wPitchProblems(), sim: (a, b, tier) => wBootSim(a, b, tier), won: () => wBootWon(),
  mark: g => g.end === 'p' ? '†' : g.end === 'g' ? '*' : g.end === 'c' ? '‡' : '', hint: 'The scores are goals. † Won on penalties (level after extra time). * A golden goal in extra time. ‡ Won by concession (the score when the other eleven gave up).' };
function wBoot() { return wBrk('sccup'); }
function wBootOn() { return wBrkOn('sccup'); }
function wBootName(id) { return wBrkName('sccup', id); }
function wBootMine() { return wBrkMine('sccup'); }
function wBootProblems() { return wBrkProblems('sccup'); }
function wBootEnter() { return wBrkEnter('sccup'); }
function wBootCatchUp() { return wBrkCatchUp('sccup'); }
function wBootBracket() { return wBrkBracket('sccup'); }

const wBootLive = () => wPitchLive() && WG.scg.live.world.kind === 'sccup';
function wBootPlay(how) {
  const D = wBoot(), opp = wBootMine(); if (!opp) return '';
  return wStartPitch({ club: opp, how, tier: W_FBOOT.tiers[D.round], kind: 'sccup', ref: { week: D.week, round: D.round }, cup: true });
}
// your match's result; the rest of the round waits until you are back in the world (wBootCatchUp)
W_ON_END.sccup = function (r, ref, W) {
  const D = wBoot(); if (!D || !ref || D.done || ref.week !== D.week || ref.round !== D.round) return;
  const forced = W_FBOOT.force; W_FBOOT.force = null;
  const win = (forced || r) === 'win', conceded = W.text === 'conceded', end = forced ? '' : conceded ? 'c' : wScEnd(((WG.scg.games[0] || {}).end) || ''), rd = W_FBOOT.rounds[D.round];
  // (a forced result's score is turned round to fit it, for the tests and the bot)
  let ra = W.us, rb = W.them; if (forced && (win ? ra <= rb : rb <= ra)) { [ra, rb] = ra === rb ? (win ? [ra + 1, rb] : [ra, rb + 1]) : [rb, ra]; }
  D.games[D.round].push({ a: 'me', b: W.club, ra, rb, w: win ? 'me' : W.club, end });
  if (!win) D.out = true;
  D.pending = true;
  const said = forced ? ` ${Math.max(ra, rb)}-${Math.min(ra, rb)}` : conceded ? ', conceded' : W.text ? ` ${W.text}` : '';
  wLog(win ? `${rd} won${said} against ${wBootName(W.club)}.` : `Out of the Frost Boot in the ${rd.toLowerCase()}, beaten${said} by ${wBootName(W.club)}.`, win ? 'g' : 'b');
};
// two clubs' match at the Pitch on the engine, both at a tier's level and skill: { ra, rb, w, end }
function wPitchSimClubs(a, b, tier) {
  const B = wScg(), kept = JSON.parse(JSON.stringify(B.opp)), A = wPitchOpp(a, tier), Bt = wPitchOpp(b, tier);
  B.opp = kept;
  const sk = wPitchSkillOf(tier)[1];
  // (keep: the match on screen, if any, and its random stream are left as they were: this runs when a settle's two hours
  // roll the day onto a league round, with your match's Full time still showing)
  const s = wSC.simMatch({ teams: [A, Bt], skill: [sk, sk], mins: wPitchMins(), offside: wPitchOffside(), powers: true, ground: wScGndRules(), seed: (Math.random() * 1e9) | 0, keep: true });
  return { ra: s.score[0], rb: s.score[1], w: s.win === 0 ? a : b, end: wScEnd(s.by) };
}
function wBootSim(a, b, tier) { const s = wPitchSimClubs(a, b, tier); return { a, b, ra: s.ra, rb: s.rb, w: s.w, end: s.end }; }
function wBootWon() {
  const P = W_FBOOT.prize, D = wBoot(), f = D.games[2][0];
  RUN.gold += P.gold; RUN.fans = (RUN.fans || 0) + P.fans;
  WG.sccupWins = (WG.sccupWins || 0) + 1;
  WG.sccupLog = (WG.sccupLog || []).concat({ year: WG.year, day: WG.day });
  wLog(`You win the Frost Boot! Sister Hogline hands it over (an old boot, iced over and never thawed), your eleven keep it for the week, and your name goes up on the Wall of Awards. ${P.gold} gold and ${P.fans} fans.`, 'g');
  try { wJAddWin({ at: wJStamp(), where: wJWhere(), k: 'title', t: 'Won the Frost Boot', opp: wBrkTeamName(f.a === 'me' ? f.b : f.a), sport: 'soccer', score: f.a === 'me' ? `${f.ra}–${f.rb}` : `${f.rb}–${f.ra}` }); } catch (e) { console.error(e); }
  const have = id => (WG.items[id] || 0) > 0 || wRoster().some(p => p.gear && p.gear.pitch === id);
  const id = wBootGear().find(x => !have(x));
  if (id) { wAddItem(id, 1); wLog(`The Boot comes with gear: the ${W_PITCH_GEAR[id].name}. ${W_PITCH_GEAR[id].desc}`, 'g'); }
  else { RUN.gold += W_PITCH_CUP.gold; wLog(`You have every piece of soccer gear the Boot hands out, so it pays ${W_PITCH_CUP.gold} gold more instead.`, 'g'); }
  for (const pot of wBootPots()) { wAddItem(pot, 1); wLog(`And a jug from Sister Hogline's stove: ${DB.items[pot].name}.`, 'g'); }
  const pool = wSportPool(['soccer']);
  wGainCard(pool.length >= P.pick ? { pick: P.pick, pool } : { pick: P.pick, rarity: 'r' }, 'the Frost Boot prize');
}

/* ---------- the card: entry, the bracket, your next match ---------- */
function wOpenBoot(msg) {
  if (LAB || !WG) return;
  wBootCatchUp();
  if (WG.cardOffer) { if ($('modal').hidden) wShowCardOffer(); return; }
  if (WG.sccup) WG.sccup.show = false;
  const D = wBoot(), on = wBootOn(), live = wBootLive(), probs = wBootProblems().concat(on && wPitchLive() && !live ? [W_BRACKETS.sccup.busy] : []), opp = on && wBootMine();
  let body;
  if (!on) {
    body = `<p>Eight clubs, three rounds, one match each, the final too. Rival clubs and the regions' own sides enter. A weaker eleven in the quarter-final, then elevens at your own level, and they bring their bags. Play your own matches (Play, Manage or Simulate); the rest of each round is played on the same snow. Nobody goes home level: extra time, then penalties.</p>
      <p class="hint">Entry ${W_FBOOT.fee} gold. Win it and Sister Hogline hands over the Frost Boot for the week: ${W_FBOOT.prize.gold} gold, ${W_FBOOT.prize.fans} fans, a pick of ${W_FBOOT.prize.pick} soccer cards, a piece of soccer gear, ${wBootPotN()} and a place on the Wall of Awards.</p>
      ${D && D.done ? `<h5>Last week's bracket</h5>${wBootBracket()}` : ''}
      ${probs.length ? `<p class="wbad" role="alert">${probs.map(esc).join(' ')}</p>` : ''}
      <div class="row"><button class="btn" id="wBootEnter" ${probs.length ? 'disabled' : ''}>Enter (${W_FBOOT.fee} gold)</button></div>`;
  } else {
    const tier = W_FBOOT.tiers[D.round], h = opp && wPitchH2h(opp);
    const next = live ? `<p>Your ${W_FBOOT.rounds[D.round].toLowerCase()} against ${esc(wBootName(WG.scg.live.world.club))} is waiting.</p><div class="row"><button class="btn" id="wBootRes">Resume the match</button></div>`
      : opp ? `<p><b>${W_FBOOT.rounds[D.round]}</b> against ${esc(wBootName(opp))}: their players are level ${wBallOppLvl(tier)}, and play like a ${W_BALL_SKILL[wPitchSkillOf(tier)[1]]}.${h ? ` Last soccer match: ${h.r === 'win' ? 'won' : 'lost'}${h.text ? ' ' + esc(h.text) : ''}.` : ''}</p>
        ${probs.length ? `<p class="wbad" role="alert">${probs.map(esc).join(' ')}</p>` : ''}
        <div class="row">${Object.keys(W_SCG_HOW).map(how => `<button class="${how === 'play' ? 'btn' : 'ghost'}" data-boothow="${how}" ${probs.length ? 'disabled' : ''}>${W_SCG_HOW[how]}</button>`).join('')}</div>` : '';
    body = `${next}${wBootBracket()}`;
  }
  const close = modal(`<header><h3>The Frost Boot</h3><button class="ghost" data-close>Done</button></header>${msg ? `<p class="wbad">${esc(msg)}</p>` : ''}${body}`, () => wDrain());
  const again = r => { close(); wOpenBoot(r); };
  if ($('wBootEnter')) $('wBootEnter').onclick = () => again(wBootEnter());
  if ($('wBootRes')) $('wBootRes').onclick = () => { close(); wResumePitch(); };
  $('modalBox').querySelectorAll('[data-boothow]').forEach(b => b.onclick = () => { close(); const r = wBootPlay(b.dataset.boothow); if (r) wOpenBoot(r); });
}
const wW169NextPrompt = wNextPrompt;
wNextPrompt = function () {
  const D = wBoot();
  if (!LAB && D && (D.pending || D.show) && !wPitchLive() && UI.view !== 'pitch' && wActive() && !WG.cardOffer && !WG.event) { wOpenBoot(); return true; }
  if (LAB && D && D.pending) wBootCatchUp();
  return wW169NextPrompt();
};

/* ---------- where it is: Sister Hogline, the Pitch tab, the match card ---------- */
(() => {
  const K = DB.chars.gk_sheet; if (!K) return;
  K.topics.cup = { t: 'The Frost Boot: eight clubs and three rounds, every week, here on my snow. One match a round, the final too, and nobody goes home level: extra time, then penalties. Win it and the Boot sits on your hearth till the next one. It has never thawed. Do not try it on.', act: 'sccup' };
  K.topics.job.t += ' And every week there is the Frost Boot: ask me about the CUP.';
})();
const wW169RunAct = wRunAct;
wRunAct = function (act, id) { if (act === 'sccup') return wOpenBoot(); return wW169RunAct.apply(this, arguments); };
const wBootBtn = () => `<button class="ghost" data-sccup>Frost Boot${wBootOn() ? ` (${W_FBOOT.rounds[wBoot().round].toLowerCase()})` : ''}</button>`;
const wW169CampPitch = wCampPitch;
wCampPitch = function (C) { return wW169CampPitch(C).replace('<button class="ghost" data-fpractice', `${wBootBtn()}<button class="ghost" data-fpractice`); };
const wW169RenderCamp = wRenderCamp;
wRenderCamp = function () {
  wW169RenderCamp();
  const b = $('wCampBody') && WCAMP.tab === 'pitch' && $('wCampBody').querySelector('[data-sccup]');
  if (b) b.onclick = () => { WCAMP.close(); wOpenBoot(); };
};
const wW169OpenPitchCard = wOpenPitchCard;
wOpenPitchCard = function () {
  wW169OpenPitchCard();
  const list = document.querySelector('#modalBox .wbclubs'); if (!list) return;
  list.insertAdjacentHTML('afterend', `<p class="hint">The Frost Boot: eight clubs, every week, one match a round. ${wBootBtn()}</p>`);
  const b = $('modalBox').querySelector('[data-sccup]'); if (b) b.onclick = () => { $('modalBox').querySelector('[data-close]').click(); wOpenBoot(); };
};
const wW169WallText = wWallText;
wWallText = function () {
  wW169WallText();
  if (WG.sccupWins) wLog(`On the mantel: Sister Hogline's Frost Boot${WG.sccupWins > 1 ? `, won ${WG.sccupWins} times` : ''}, iced over and never thawed, your eleven's names scratched in the frost on the toe.`, 'g');
};

/* ---------- league fixtures at the Pitch, on the snow ---------- */
const wScfixHere = () => wFixHere(W_SCFIX.g) || null;
function wScfixPlay(how) {
  const f = wScfixHere(); if (!f) return 'Your league fixture is not at the Hoarfrost Pitch.';
  return wStartPitch({ club: f.club, how, tier: wFixTier(f.club, W_SCFIX.g), kind: 'scfix', ref: { g: W_SCFIX.g, club: f.club, day: f.day }, cup: true });
}
// the fixture's end: as a fixture at any ground (w24's W_ON_END.ground), with the points; a rival's league row, and the
// head to head of any club in CLUBS, are counted in wPitchSettle already
W_ON_END.scfix = function (r, ref, W) {
  if (!ref) return;
  const L = wLeague(), F = wFixtures(), club = ref.club;
  const f = F.games.find(x => (x.a === club && x.b === 'me') || (x.a === 'me' && x.b === club));
  if (F.day !== ref.day || !f || f.done) { wLog('That fixture was postponed on its round day, so this match is no longer the fixture: it counts as any other match.', 'd'); return; }
  f.done = 1;
  if (!wIsRival(club)) { wLeagueMine(r); if (!CLUBS[club]) wH2hRecord(club, r, { us: W.us, them: W.them, sport: 'soccer' }); }
  if (L.table[club]) { if (r === 'win') L.table[club].l++; else L.table[club].w++; }
  const res = r === 'win' ? { a: 'me', b: club, sa: W.us, sb: W.them } : { a: club, b: 'me', sa: W.them, sb: W.us };
  const by = (WG.scg.games[0] || {}).end;
  L.results.unshift(Object.assign(res, { day: WG.dayAbs, sport: 'soccer', g: ref.g }, W.text === 'conceded' ? { cd: 1 } : by === 'so' ? { so: 1 } : by === 'golden' ? { gg: 1 } : {}));
  L.results.length = Math.min(L.results.length, W_LEAGUE.keep);
  if (r === 'win') {
    RUN.fans = (RUN.fans || 0) + W_FIX.fans;
    wLog(`Two points on the table. The bank stamps its feet in the snow, and stays: ${W_FIX.fans} fans.`, 'g');
    wMaybeBid(club);
  }
};
const wW169SimAt = wSimAt;
wSimAt = function (a, b, g) {
  if (g !== W_SCFIX.g || LAB) return wW169SimAt(a, b, g);
  const L = wLeague(), s = wPitchSimClubs(a, b, W_SCFIX.tier), w = s.w, l = w === a ? b : a;
  L.table[w].w++; L.table[l].l++;
  const res = Object.assign({ day: WG.dayAbs, a: w, b: l, sport: 'soccer', sa: Math.max(s.ra, s.rb), sb: Math.min(s.ra, s.rb), g }, s.end === 'p' ? { so: 1 } : s.end === 'g' ? { gg: 1 } : {});
  L.results.unshift(res); L.results.length = Math.min(L.results.length, W_LEAGUE.keep);
  return res;
};
const wW169OpenGrdCard = wOpenGrdCard;
wOpenGrdCard = function (id, msg) {
  wW169OpenGrdCard(id, msg);
  if (id !== W_SCFIX.g) return;
  const b = document.querySelector('#modalBox [data-gfix]'), f = wScfixHere(); if (!b || !f) return;
  const probs = wPitchProblems().concat(wPitchLive() ? ['Finish the soccer match you started first.'] : []), row = b.closest('.row');
  row.innerHTML = Object.keys(W_SCG_HOW).map(how => `<button class="${how === 'play' ? 'btn' : 'ghost'}" data-scfixhow="${how}" ${probs.length ? 'disabled' : ''}>${W_SCG_HOW[how]}</button>`).join('');
  const small = row.closest('li').querySelector('small'); if (small) small.insertAdjacentHTML('beforeend', ` Played on the snow with your eleven.${probs.length ? ' ' + esc(probs[0]) : ''}`);
  row.querySelectorAll('[data-scfixhow]').forEach(x => x.onclick = () => { $('modalBox').querySelector('[data-close]').click(); const r = wScfixPlay(x.dataset.scfixhow); if (r) wOpenGrdCard(id, r); });
};

// a soccer result decided in the shoot-out, or by a golden goal, says so ('X beat Y 1–1 on penalties')
const wW169ResultText = wResultText;
wResultText = function (r) {
  const t = wW169ResultText(r); if (!r || !(r.so || r.gg) || r.sa == null) return t;
  return t.replace(` ${r.sa}–${r.sb} (`, ` ${r.sa}–${r.sb} ${r.so ? 'on penalties' : 'with a golden goal'} (`);
};

/* ---------- How to play ---------- */
function wPitchCupHow() {
  return `<p class="hint" id="wPitchHowCup"><b>The Frost Boot and league fixtures.</b> The weekly cup at the Pitch: ask Sister Hogline about the CUP. ${W_FBOOT.fee} gold to enter; eight clubs, three rounds of one match each (the final too). The quarter-final is against a weaker eleven, then elevens at your level. Play your own matches (Play, Manage or Simulate, saved as any match is); the rest of each round is played on the same engine. Nobody goes home level: extra time, then penalties. Win the final for ${W_FBOOT.prize.gold} gold, ${W_FBOOT.prize.fans} fans, a pick of soccer cards, a piece of soccer gear, ${wBootPotN()}, a line in the journal and the Frost Boot on the Wall of Awards. A league fixture at the Hoarfrost Pitch is a soccer match too (from the ground's card): a win is two points on the table; the clubs' own fixtures here are played on the engine.</p>`;
}
const wW169RenderHelp = renderHelp;
renderHelp = function () {
  wW169RenderHelp();
  const how = $('wPitchHow'); if (how && !$('wPitchHowCup')) how.insertAdjacentHTML('beforeend', wPitchCupHow());
  const g = $('wHelpPitchStars') || $('wHelpPitchGround') || $('wHelpPitchKit') || $('wHelpPitchGame'); if (g && !$('wHelpPitchCup')) g.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchCup"><b>The Frost Boot and fixtures.</b> Soccer's cup, every week at the Hoarfrost Pitch: ask Sister Hogline about the CUP, or use the Frost Boot button on the Pitch tab. ${W_FBOOT.fee} gold to enter. Eight clubs, three rounds of one match each, the final too; win it for gold, fans, cards, gear and the Boot on the Wall of Awards. Your league fixture at the Pitch is played on the snow too.</p>`);
};
