/* The Hoarfrost Pitch: tactics, set pieces and the read (issue #122, phase 4).
   - Tactics (SC_TAC; G.tac by side; picked before the match, changed at a stoppage): they work through the live play
     itself, not a multiplier on a roll.
     - Press high: the line steps up, everyone closes the carrier down anywhere, and the legs go faster; the space is
       behind the line.
     - Sit deep: the line drops off, the carrier is only met near the box, the attack builds slowly and pushes few
       forward; hard to break down, slow to get anywhere.
     - Counter: the line sits back but the forwards stay up, and the moment the ball is won it goes long and early into
       the space.
     Press high beats sitting deep (pinned in, and losing it near their own goal), sitting deep beats the counter (no
     space to run into), the counter beats the press (the space behind a high line) — through the play, measured in
     test/realm_pitch_tactics.py.
   - Habits (G.habit by side): the corners each side takes (near post, far post, short), the side of its penalties and
     the time on each tactic, plain JSON in the match.
   - The read, by skill: a Squire doesn't read; a Knight reacts to the score and the clock (behind late, it presses;
     ahead late, it sits deep); an Archmage also reads your habits: it marks the post your corners go to (its tall
     players there), its keeper guesses your penalty side, and it picks the tactic that beats yours (at a stoppage,
     not more than every SC_READ.tacEvery minutes).
   - Set pieces: a corner to the near post meets the defenders' tall markers there (they stand at the near post unless
     read otherwise); to the far post it's the keeper who must come and claim it (a short keeper reaches less of it);
     short keeps the ball. The CPU picks by skill (scCornerPick). Every set piece taken is logged (G.spLog: was it
     scored from, and was the ball kept, SC_READ.spSecs after).
   - The team sheet (scSheet): the other side's tactic, formation, corners and penalties so far, their danger man, and
     your side's suggestion with its reason. */
const SC_TAC = {
  press: { n: 'Press high', narrow: 1, line: 16, zone: 100, sta: 6, push: 1, fwd: 1, through: 1, long: 0, hold: 0, second: true, carry: 1, first: 0 },
  deep: { n: 'Sit deep', narrow: .6, line: -8, zone: 45, sta: .9, push: .85, fwd: 1.1, through: .7, long: 0, hold: 0, second: false, carry: .8, first: 0 },
  counter: { n: 'Counter', narrow: .9, line: -6, zone: 52, sta: 1, push: 1.1, fwd: .8, through: 1.3, long: 6, hold: 20, second: false, carry: 1, first: 1 },
};
const SC_TACS = Object.keys(SC_TAC);
// which tactic beats which (through the play: see the header)
const SC_TAC_BEATS = { press: 'deep', deep: 'counter', counter: 'press' };
// (seen: the half-seconds of play under a tactic before an Archmage will answer it; corner, pen: a habit is at least n
// of them, strictly more than that share, and ahead of the next by lead: a real majority, never a 50/50 split)
const SC_READ = { lead: 2, tacEvery: 10, knightLate: 70, aheadLate: 75, corner: [3, .5], pen: [3, .5], penTrust: .75, spSecs: 8, regain: 4, seen: 40 };
const scTac = s => SC_TAC[G && G.tac && scOwn(SC_TAC, G.tac[s]) ? G.tac[s] : 'press'];
const scTacOk = t => scOwn(SC_TAC, t);
function scHabitNew() { return { corner: { near: 0, far: 0, short: 0 }, pen: { left: 0, centre: 0, right: 0 }, tac: { press: 0, deep: 0, counter: 0 } }; }
// the most taken of a habit's counts, when there are at least n, it's more than share of them and ahead of the next
// by SC_READ.lead; else null
function scHabitTop(c, n, share) {
  const tot = Object.values(c).reduce((a, b) => a + b, 0); if (tot < n) return null;
  const v = Object.entries(c).sort((a, b) => b[1] - a[1]);
  return v[0][1] / tot > share && v[0][1] - (v[1] ? v[1][1] : 0) >= SC_READ.lead ? v[0][0] : null;
}
// side s changes tactic (at a stoppage; why: in the log)
function scSetTac(s, t, why) {
  if (!scTacOk(t) || G.tac[s] === t) return '';
  G.tac[s] = t; if (G.tacT) G.tacT[s] = 0; G.tacLog.push({ side: s, tac: t, min: scMinute(), why: why || '' });
  scEv('tactic', G.teams[s].name, SC_TAC[t].n);
  return '';
}
// your tactic, by hand: now at a stoppage, else at the next whistle
function scSetTacMine(t) {
  if (!GD || !G.teams) return 'No match.';
  if (!scTacOk(t)) return 'Pick press, deep or counter.';
  if (scStopped()) { GD.tacNext = null; scSetTac(GD.you, t, 'by hand'); return ''; }
  GD.tacNext = t; return '';
}
// at each whistle: your queued change, then the CPU's reads by skill
function scTacWhistle() {
  // (your change from the bar lands at the next whistle, in any mode; your side's CPU leaves it be at that whistle)
  let mine = false;
  if (GD.tacNext) { scSetTac(GD.you, GD.tacNext, 'by hand'); GD.tacNext = null; mine = true; }
  // (lab: tacLock keeps both sides on their start tactics)
  if (G.tacLock) return;
  for (const s of [0, 1]) {
    if ((scYourCalls() || mine) && s === GD.you) continue;
    const sk = G.skill[s], m = scMinute(), lead = G.score[s] - G.score[1 - s];
    if (sk < 1) continue;
    // a Knight and up: behind late, press; ahead late, sit deep
    if (lead < 0 && (m >= SC_READ.knightLate || scInEt())) { scSetTac(s, 'press', 'behind late'); continue; }
    if (lead > 0 && m >= SC_READ.aheadLate) { scSetTac(s, 'deep', 'ahead late'); continue; }
    // an Archmage: the tactic that beats theirs, once it has seen it played a while (not at the whistle a change lands
    // on), and not more than every few minutes
    if (sk >= 2 && G.tacT[1 - s] >= SC_READ.seen) { const want = Object.keys(SC_TAC_BEATS).find(t => SC_TAC_BEATS[t] === G.tac[1 - s]); if (want && want !== G.tac[s] && (G.tacAt[s] == null || m - G.tacAt[s] >= SC_READ.tacEvery)) { G.tacAt[s] = m; scSetTac(s, want, `reads ${SC_TAC[G.tac[1 - s]].n}`); } }
  }
}

// a counter: the moment the ball is won, the forwards set off for the space behind the other side's line
function scCounterRuns(s) {
  L.pl.forEach((q, i) => {
    if (q.side !== s || q.off || q.role !== 'forward') return;
    const [x, y] = scAt(s, Math.min(L.line[s] + 10 + R() * 8, SC_RULES.len - 8), clamp(q.y * scDir(s) * .7, -20, 20));
    L.runs[i] = { x, y, t: L.t + SC_READ.regain, t0: L.t };
  });
}

/* ---------- the read ---------- */
// the post a defending side's tall markers stand at for a corner by side a: what an Archmage has read of a's corners,
// else the near post
function scCornerMark(def) {
  const a = 1 - def; if (G.skill[def] >= 2 && !(scHandsOn() && def === GD.you)) { const t = scHabitTop(G.habit[a].corner, SC_READ.corner[0], SC_READ.corner[1]); if (t) { G.read[def].corner = t; return t; } }
  return 'near';
}
// an Archmage keeper's guess at a penalty by side a: their usual side, when they have one (else null: a guess)
function scPenRead(keeperSide, a) {
  if (G.skill[keeperSide] < 2 || (scHandsOn() && keeperSide === GD.you)) return null;
  const t = scHabitTop(G.habit[a].pen, SC_READ.pen[0], SC_READ.pen[1]); if (t) G.read[keeperSide].pen = t;
  return t && R() < SC_READ.penTrust ? t : null;
}
// the CPU's corner by skill: a Squire to either post; a Knight and an Archmage weigh their tall players against the
// markers and the keeper (an Archmage against where it has been read too)
function scCornerPick(s) {
  const sk = G.skill[s]; if (sk < 1) return R() < .5 ? 'near' : 'far';
  const air = side => L.pl.filter(p => p.side === side && !p.off && !scIsGk(p)).map(p => p.r.head * p.siz).sort((a, b) => b - a).slice(0, 3).reduce((a, b) => a + b, 0);
  const me = air(s), them = air(1 - s), g = L.pl[scGk(1 - s)], mark = G.read[1 - s].corner || 'near';
  const v = { near: me - them * (mark === 'near' ? 1 : .55), far: me - them * (mark === 'far' ? 1 : .55) - (g.siz - 1) * 14 - (g.r.keep - SC_SHOT.keepAt) * .8, short: (them - me) * .5 + 1 };
  const noise = sk >= 2 ? 1 : 4; let b = 'near', bv = -1e9; for (const k in v) { const x = v[k] + (R() - .5) * 2 * noise; if (x > bv) { bv = x; b = k; } }
  return b;
}

/* ---------- the set pieces' log, and the measures ---------- */
function scSpTaken(k, side, pick) { G.spLog.push({ k, side, pick: pick || '', t: Math.round(L.t * 100) / 100, done: false, goal: false, kept: false, shot: false }); }
// each step: set pieces older than SC_READ.spSecs are settled (kept: their side still has it)
function scSpStep() {
  for (const e of G.spLog) { if (e.done || L.t - e.t < SC_READ.spSecs) continue; e.done = true; e.kept = G.poss === e.side; }
}
function scSpGoal(side) { for (const e of G.spLog) if (!e.done && e.side === side) { e.goal = true; e.done = true; e.kept = true; } }
function scSpShot(side) { for (const e of G.spLog) if (!e.done && e.side === side) e.shot = true; }
// the measures every half second: the line's height (the defending side's back line, up from its own goal) and how
// close its nearest player is to the carrier
function scTmStep(dt) {
  if ((L.tmT = (L.tmT || 0) - dt) > 0) return; L.tmT = .5;
  // (the habit: half-seconds of play on each tactic, both sides; and how long each has been played since it last changed)
  for (const s of [0, 1]) { G.habit[s].tac[G.tac[s]]++; if (G.tacT) G.tacT[s]++; }
  const h = scHand(); if (h < 0) return;
  const c = L.pl[h], d = 1 - c.side, back = L.pl.filter(p => p.side === d && !p.off && p.role === 'defender');
  if (back.length) { G.tm[d].line += back.reduce((a, p) => a + scUp(d, p.x), 0) / back.length; G.tm[d].ln++; }
  const [, nd] = scNearest(c.x, c.y, scOut10(d)); G.tm[d].press += nd; G.tm[d].pn++;
}

/* ---------- the team sheet ---------- */
const SC_SUGGEST = {
  press: ['counter', 'They press high: play it long behind them, on the counter.'],
  deep: ['press', 'They sit deep: press them high and keep the ball in their half.'],
  counter: ['deep', 'They wait to counter: sit deep and leave them no space to run into.'],
};
// what side v (the viewer) knows about the other side, and its suggestion
function scSheet(v) {
  const o = 1 - v, T = G.teams[o], H = G.habit[o], R0 = T.roster;
  const cTop = scHabitTop(H.corner, 1, .5), pTop = scHabitTop(H.pen, 1, .5);
  // their danger man: goals and shots so far, then shooting and pace
  let dg = -1, dv = -1e9;
  G.lineup[o].forEach(ri => { const m = R0[ri], st = G.stat[o][ri], val = st.g * 6 + st.sot * 2 + st.sh + (m.r.shoot + m.r.pace) / 3 - (m.r.keep > 9 ? 20 : 0); if (val > dv) { dv = val; dg = ri; } });
  const D = R0[dg], dst = G.stat[o][dg], [st, why] = SC_SUGGEST[G.tac[o]] || SC_SUGGEST.press;
  return { side: o, name: T.name, tac: G.tac[o], tacN: SC_TAC[G.tac[o]].n, form: T.form, corner: Object.assign({}, H.corner), cornerTop: cTop, pen: Object.assign({}, H.pen), penTop: pTop,
    danger: { ri: dg, n: D.n, kind: D.kind, why: dst.g ? `${dst.g} goal${dst.g > 1 ? 's' : ''} today` : dst.sot ? `${dst.sot} on target today` : `shooting ${D.r.shoot}, pace ${D.r.pace}` },
    // (their eleven's powers, when the match has them: 13-powers.js)
    pw: G.powers && G.powSides[o] ? G.lineup[o].map(ri => { const m = R0[ri], a = scPowFor(m, 'att'), d = scPowFor(m, 'def'); return { n: m.n, kind: m.kind, att: a ? a.n : '', def: d ? d.n : '' }; }) : null,
    suggest: { tac: st, why: why + (cTop ? ` Their corners go ${cTop === 'short' ? 'short' : `to the ${cTop} post`}.` : '') + (pTop ? ` Their penalties go ${pTop === 'centre' ? 'down the middle' : pTop}.` : '') } };
}

/* ---------- a set piece in the lab ---------- */
/* one set piece played out from a seeded match: { teams, skill, k ('corner', 'free', 'throw'), side, at: { x, y },
   pick (the taker's choice, or the CPU's), tac: [2], seed, secs } -> { goal, shot, kept }. The match on show is left
   as it was. */
function scSpTrial(o) {
  const was = { G, GD, L, rand: engRand }, hooks = Object.assign({}, SC_HOOK);
  SC_HOOK.onOver = SC_HOOK.onPhase = SC_HOOK.onEv = SC_HOOK.onSave = null;
  try {
    scStart({ teams: o.teams, skill: o.skill, seed: o.seed, tac: o.tac });
    for (let t = 0; t < 400 && GD.ph !== 'live'; t++) scTick(SC_DT);
    if (GD.ph !== 'live') return null;
    const at = o.at || { x: 100, y: 32.5 }, side = o.side || 0;
    scBallAt(at.x, at.y); G.restart = { k: o.k || 'corner', side, at: { x: at.x, y: at.y }, why: 'lab' };
    GD.labPick = o.pick ? { side, k: o.k || 'corner', pick: o.pick } : null;
    scWhistle('', ''); GD.deadT = .1;
    const n0 = G.spLog.length, sc0 = G.score[side];
    for (let t = 0; t < 600 && !(G.spLog.length > n0 && G.spLog[n0].done) && GD.ph !== 'over'; t++) scTick(SC_DT);
    const e = G.spLog[n0] || {};
    return { goal: G.score[side] > sc0, shot: !!e.shot, kept: !!e.kept, pick: e.pick || '' };
  } finally { Object.assign(SC_HOOK, hooks); G = was.G; GD = was.GD; L = was.L; engRand = was.rand; scFxNow(); }
}
