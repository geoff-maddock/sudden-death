/* The Hoarfrost Pitch: a match (issue #122, phase 1). The kick-off, then play on the running clock through both halves
   (and extra time, and the shoot-out), all through the rules (02-rules.js): every restart they give is played. The
   beats (GD.ph):
   - intro: both sides lined up for the kick-off.
   - live: the play (05-live.js), on the fixed step.
   - dead: a whistle (a goal, the ball out, a foul, offside). The rules have said who restarts and from where.
   - set: everyone moves to their place for the restart (SC_PACE.set): the taker to the ball, the other side ten yards
     off it (out of the box for a goal kick or a penalty, out of the centre circle at a kick-off), and for a corner or
     a free kick near the box, the tall ones into it.
   - take: the taker takes it (scTakeNow, by the CPU): a kick-off back to a midfielder; a throw-in short; a goal kick
     short to an open defender (a Knight and up) or long; a corner crossed to a post, now and then short; a free kick
     shot from close and central, crossed from wide near the box, or passed; a penalty shot at the keeper.
   - break: half time, and before extra time. Everyone gets some legs back.
   - so: the shoot-out, a kick at a time (09-hands.js: scSoNext, scSoKickNow): each side's best shooters first, the
     kicker's corner and power against the keeper's dive (SC_PEN, as every penalty).
   - over: the end; onOver hears the summary.
   The clock runs in every beat but the break and the shoot-out (a running clock). When time is up the period ends,
   except while a penalty waits or a shot is on its way (time is added for a penalty, by the rules).
   G (plain JSON) adds { teams, skill, lineup, stat (by side and roster index: g, a, sh, sot, sv, tk, pa, pt, int, fo,
   yc, rc), shots, sot, saves, blocks, fouls, cards: { y, r, y2 }, corners, offs, passes, passTry, through, crosses,
   headers, og, possT, taken (each restart kind, as taken) } to the rules' match. GD is the match on show, plain JSON. */
const SC_PACE = { intro: 1, dead: .9, goal: 1.8, set: .9, take: .45, break: 2, so: 1.4, soGap: .5, soReady: .8 };
const SC_HOOK = { onOver: null, onPhase: null, onEv: null, onSave: null };
/* a commit point (#120's rule: save as a choice or a result settles, so a reload never takes one back): the whistle once
   its changes are made, a set-piece pick, a shoot-out pick and each kick as it settles, a change, a power cast, the
   physio. onSave hears why */
function scCommit(why) { if (SC_HOOK.onSave) try { SC_HOOK.onSave(why); } catch (e) { console.error(e); } }
const SC_NUM = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
let GD = null;

function scStart(opts) {
  const o = opts || {}, T = o.teams || [];
  scNewMatch({ mins: o.mins, offside: o.offside, first: o.first, soFirst: o.soFirst });
  // (the random stream's state is in the match, G.rng, so a match kept and resumed plays on exactly: scRand)
  G.rng = (o.seed == null ? Math.random() * 4294967296 : +o.seed) >>> 0; engRand = scRand;
  G.teams = [scTeam(T[0] || SC_CLUBS.home), scTeam(T[1] || SC_CLUBS.away)];
  G.skill = [0, 1].map(s => { const k = Array.isArray(o.skill) ? o.skill[s] : o.skill; return [0, 1, 2].includes(k) ? k : 1; });
  G.lineup = G.teams.map(t => t.spot.slice());
  // (the tactic: the start option's, else the team's, else a Squire presses and the others pick one, seeded)
  G.tac = [0, 1].map(s => { const o0 = Array.isArray(o.tac) ? o.tac[s] : null, t0 = G.teams[s].tac; return scTacOk(o0) ? o0 : scTacOk(t0) ? t0 : G.skill[s] === 0 ? 'press' : SC_TACS[(R() * SC_TACS.length) | 0]; });
  G.tacLog = []; G.tacAt = [null, null]; G.tacT = [0, 0]; G.tacLock = !!o.tacLock; G.habit = [scHabitNew(), scHabitNew()]; G.read = [{}, {}]; G.spLog = []; G.tm = [0, 1].map(() => ({ line: 0, ln: 0, press: 0, pn: 0 })); G.longP = [0, 0]; scHabitsFrom(o.habits);
  G.stat = G.teams.map(t => t.roster.map(() => ({ g: 0, a: 0, sh: 0, sot: 0, sv: 0, tk: 0, pa: 0, pt: 0, int: 0, fo: 0, yc: 0, rc: 0 })));
  const two = () => [0, 0];
  Object.assign(G, { poss: G.first, shots: two(), sot: two(), saves: two(), blocks: two(), fouls: two(), cards: { y: two(), r: two(), y2: two() }, corners: two(), offs: two(),
    passes: two(), passTry: two(), through: two(), crosses: two(), headers: two(), og: two(), possT: two(), subs: two(), subOff: [[], []], subLog: [], taken: { kickoff: 0, throw: 0, goalkick: 0, corner: 0, free: 0, penalty: 0 } });
  scNewPlay();
  GD = { ph: 'intro', t: 0, acc: 0, msg: `${G.teams[0].name} against ${G.teams[1].name}. The kick-off is coming.`, big: null, deadT: SC_PACE.dead, set: null, taker: -1, so: null,
    mode: o.mode === 'play' ? 'play' : 'watch', you: o.you === 1 ? 1 : 0, choice: null, picked: null, meter: null, hold: null, rel: null, sub: null, subAt: null, tacNext: null, labPick: null, autoSubs: o.autoSubs !== false };
  if (o.mode === 'manage') GD.mode = 'manage';
  // (the powers: off unless asked, 13-powers.js; Auto powers on unless turned off)
  GD.autoPow = o.autoPow !== false; scPowersStart(o.powers);
  // (the bags: 14-kit.js; none unless given)
  GD.potUsed = [false, false]; scKitStart(o.bags);
  // (the Pitch's own ways: 15-ground.js; none unless asked)
  scGndStart(o.ground);
  scInputClear();
  const S = scSetSpots(G.restart);
  L.pl.forEach((p, i) => { [p.x, p.y] = S.to[i]; });
  GD.taker = S.taker;
  return G;
}
// the engine's random number (util.js's R, while a match is on): mulberry32, its state in G.rng (as util.js's engRng)
function scRand() { const a = G.rng = (G.rng + 0x6D2B79F5) | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }
// a match kept as plain JSON ({ G, L, GD }) is on the pitch again, and plays on exactly as it would have. '' or why not
function scRestore(sn) {
  if (!sn || !sn.G || !sn.L || !sn.GD || !sn.G.teams || !Number.isFinite(sn.G.rng)) return 'Not a kept match.';
  G = sn.G; L = sn.L; GD = sn.GD; engRand = scRand; scFxNow();
  return '';
}
function scGo(ph) {
  GD.ph = ph; GD.t = 0;
  if (SC_HOOK.onPhase) try { SC_HOOK.onPhase(ph); } catch (e) { console.error(e); }
}
// the line under the pitch: what just happened (GD.msg), from the play's events
const SC_SAY = {
  tackle: e => `${e.s} wins it off ${e.o}.`, cut: e => `${e.s} cuts out the pass.`, save: e => `Save by ${e.s}!`, parry: e => `${e.s} pushes it round the post.`,
  rebound: e => `${e.s} saves, and it's loose.`, block: e => `${e.s} blocks the shot.`, wide: e => `${e.s} shoots wide.`, over: e => `${e.s} blazes it over.`,
  claim: e => `${e.s} claims it.`, through: e => `${e.s} plays ${e.o} through.`, cross: e => `${e.s} crosses.`,
};
function scSayEv(e) { if (GD && SC_SAY[e.k]) GD.msg = SC_SAY[e.k](e); }
// play stops: the rules have a restart waiting
function scWhistle(msg, big) {
  // (at the kick-about wall a stoppage is the rep's end)
  if (G.yard) { G.restart = null; return scYardResult(false, { offside: 'offside', goalkick: 'off target', corner: 'pushed round the post' }[big] || 'out of play'); }
  const B = L.ball; scBallAt(clamp(B.x, 0, SC_RULES.len), clamp(B.y, -SC_RULES.wid / 2, SC_RULES.wid / 2)); GD.potUsed = [false, false];
  L.move = { side: G.poss, n: 0, sw: 0 }; L.runs = {};
  for (const p of L.pl) { if (p.act !== 'down') { p.act = ''; p.actT = 0; } }
  GD.msg = msg || GD.msg; GD.big = big ? { k: big } : null; GD.deadT = big === 'goal' ? SC_PACE.goal : SC_PACE.dead;
  // (the tactics change at the whistle before it's announced, so the page and the team sheet see the new ones; then the
  // benches: the CPU's changes, and in You play the card for yours)
  scTacWhistle();
  scGo('dead');
  scCpuSubs(); scCpuPhysio(); scCpuPotion(); scSubOffer();
  scCommit('whistle');
}
// a goal (a shot, or the ball over the line between the posts): the rules have it; a golden goal ends the match
function scGoalNow(r, S) {
  if (G.yard) { G.restart = null; return scYardResult(true, 'scored'); }
  const s = r.side, p = S ? L.pl[S.i] : null, as = S && S.pass >= 0 && S.pass !== p.ri ? G.teams[s].roster[S.pass].n : '';
  scEv('goal', p ? p.n : '', S ? S.kind : 'own'); scSongEv(s, 'goal');
  // (the herald: a move of three passes or more is called as it goes in)
  const lead = S && S.move >= 3 ? `A move of ${SC_NUM[S.move] || S.move} passes... and it's in! ` : 'Goal! ';
  const msg = p ? `${lead}${p.n} scores for ${G.teams[s].name}${S.kind === 'head' ? ' with a header' : S.kind === 'pen' ? ' from the spot' : S.kind === 'fk' ? ' from the free kick' : ''}.${as ? ` Set up by ${as}.` : ''}` : `Goal! An own goal, for ${G.teams[s].name}.`;
  GD.net = { end: scGoalX(s) > SC_RULES.len / 2 ? 1 : 0 };
  scSpGoal(s);
  if (r.over) { GD.msg = msg + ' A golden goal!'; return scEndMatch(); }
  scWhistle(`${msg} ${G.teams[0].short} ${G.score[0]}, ${G.teams[1].short} ${G.score[1]}.`, 'goal');
}

/* ---------- the restarts ---------- */
// who takes restart r: [player index]
function scTaker(r) {
  const s = r.side, mine = L.pl.map((p, i) => i).filter(i => L.pl[i].side === s && !L.pl[i].off), out = mine.filter(i => !scIsGk(L.pl[i]));
  const near = list => list.slice().sort((a, b) => hyp(L.pl[a].x - r.at.x, L.pl[a].y - r.at.y) - hyp(L.pl[b].x - r.at.x, L.pl[b].y - r.at.y))[0];
  if (r.k === 'goalkick') return scGk(s);
  if (r.k === 'penalty') return out.slice().sort((a, b) => L.pl[b].r.shoot - L.pl[a].r.shoot || a - b)[0];
  if (r.k === 'kickoff') { const f = out.filter(i => L.pl[i].role === 'forward'); return f.length ? f[0] : out[out.length - 1]; }
  if (r.k === 'free' && scUp(s, r.at.x) < 16 && !L.pl[scGk(s)].off) return scGk(s);
  return near(out);
}
/* where everyone stands for restart r: { to: [x, y] by player, taker } (the shape with the ball at the spot and the
   restart side in possession, then the restart's own rules) */
function scSetSpots(r) {
  const s = r.side, a = r.at, L0 = SC_RULES.len, hw = SC_RULES.wid / 2;
  G.poss = s; scBallAt(a.x, a.y); scLines();
  const taker = scTaker(r);
  const to = L.pl.map(p => p.off ? [p.x, p.y] : scIsGk(p) ? scKeeperSpot(p.side, a.x, a.y) : scForm(p));
  const into = r.k === 'corner' || (r.k === 'free' && scUp(s, a.x) > 70 && hyp(scGoalX(s) - a.x, a.y) > 22);
  if (into) {
    // the tall ones into the box: the centre backs, the forwards and the centre midfielders; the other side marks there
    let ka = 0, kd = 0;
    const spread = [[8, -4], [10, 3], [6, 0], [12, -1], [9, 6], [7, -7]];
    L.pl.forEach((p, i) => {
      if (p.off || scIsGk(p) || i === taker) return;
      const v = SC_FORM[G.teams[p.side].form][p.k][3];
      if (p.side === s && (p.role === 'forward' || Math.abs(v) < 10) && ka < 5) { const [u, w] = spread[ka++]; to[i] = scAt(s, L0 - u, w); }
      else if (p.side !== s && p.role !== 'forward' && kd < 7) { const [u, w] = spread[kd % spread.length]; kd++; to[i] = scAt(s, L0 - u + 1.5, w + (kd > 5 ? 2 : -.8)); }
    });
    // (at a corner the defenders' three best in the air mark the near post, or the post an Archmage has read)
    if (r.k === 'corner') {
      const mark = scCornerMark(1 - s), ys = Math.sign(a.y) || 1, py = (mark === 'far' ? -ys : ys) * 3.5, gx = scGoalX(s), dir = scDir(s);
      L.pl.map((p, i) => [p, i]).filter(([p, i]) => p.side !== s && !p.off && !scIsGk(p)).sort((x, y) => y[0].r.head * y[0].siz - x[0].r.head * x[0].siz).slice(0, 3)
        .forEach(([p, i], n) => { to[i] = [gx - dir * (3.5 + n * 1.6), py + (n - 1) * 1.2]; });
      if (mark === 'short') { const q = L.pl.map((p, i) => [p, i]).find(([p, i]) => p.side !== s && !p.off && p.role === 'midfielder'); if (q) to[q[1]] = [a.x - dir * 8, a.y * .75]; }
    }
  }
  if (r.k === 'kickoff') {
    L.pl.forEach((p, i) => {
      if (p.off || scIsGk(p)) return;
      let u = Math.min(scUp(p.side, to[i][0]), L0 / 2 - 1.5), v = to[i][1] * scDir(p.side);
      if (p.side !== s && hyp(L0 / 2 - u, v) < SC_RULES.circle + .5) u = L0 / 2 - SC_RULES.circle - .5;
      to[i] = scAt(p.side, u, v);
    });
    const mate = L.pl.map((p, i) => i).find(i => i !== taker && L.pl[i].side === s && L.pl[i].role === 'forward' && !L.pl[i].off);
    if (mate != null) to[mate] = scAt(s, L0 / 2 - 1, 3);
  }
  if (r.k === 'penalty' || r.k === 'goalkick') {
    // out of the box (the penalty's: everyone but the kicker and the keeper; a goal kick's: the other side)
    const box = r.k === 'penalty' ? 1 - s : s;
    L.pl.forEach((p, i) => {
      if (p.off || i === taker || (scIsGk(p) && (r.k === 'goalkick' || p.side === box))) return;
      if (r.k === 'goalkick' && p.side === s) return;
      const u = scUp(box, to[i][0]); if (u < SC_RULES.box.d + 2) to[i] = scAt(box, SC_RULES.box.d + 2 + (i % 5) * 1.5, clamp(to[i][1] * scDir(box), -22, 22));
    });
    if (r.k === 'penalty') to[scGk(1 - s)] = [scHomeX(1 - s) + scDir(1 - s) * .3, 0];
  }
  if (r.k !== 'kickoff' && r.k !== 'penalty') {
    // the other side keeps its distance from the ball (ten yards; two at a throw-in)
    const keep = r.k === 'throw' ? 2.5 : 9.5;
    L.pl.forEach((p, i) => { if (p.off || p.side === s || scIsGk(p)) return; const dx = to[i][0] - a.x, dy = to[i][1] - a.y, d = hyp(dx, dy); if (d < keep) { const k = d > .1 ? keep / d : 1; to[i] = [a.x + (d > .1 ? dx : -scDir(s)) * k, a.y + (d > .1 ? dy : 0) * k]; } });
  }
  // the taker at the ball, a stride behind it
  // (inside the pitch, so the ball at their feet is too: a keeper on their own goal line, a thrower on the touchline)
  const back = r.k === 'throw' ? 0 : .9;
  to[taker] = [clamp(a.x - scDir(s) * back * (r.k === 'corner' ? 0 : 1), .6, L0 - .6), clamp(a.y + (r.k === 'corner' ? -Math.sign(a.y) * .6 : 0), -hw + .6, hw - .6)];
  for (const t of to) { t[0] = clamp(t[0], -1, L0 + 1); t[1] = clamp(t[1], -hw - 1, hw + 1); }
  return { to, taker };
}
// the restart is set up: everyone to their places
function scSetPiece() {
  const r = G.restart; if (!r) return;
  const S = scSetSpots(r);
  GD.set = { from: L.pl.map(p => [p.x, p.y]), to: S.to }; GD.taker = S.taker;
  for (const p of L.pl) { p.stun = 0; p.cd = 0; if (p.act !== 'slide') { p.act = ''; p.actT = 0; } }
  scGo('set');
}
// the taker takes it (pk: your pick from the card, in You play; a restart of yours waits for one)
function scTakeNow(pk) {
  const r = G.restart; if (!r) return scGo('live');
  // (the situation powers that fit a restart: Back in It at the kick-off, From the Spot at a penalty)
  if (G.powers && !GD.choice) scCpuSits();
  if (!pk && GD.labPick && GD.labPick.side === r.side && GD.labPick.k === r.k) pk = { pick: GD.labPick.pick, pow: 'placed' };
  if (!pk && scChoiceFor(r)) { if (!GD.choice) GD.choice = { k: r.k, opts: scChoiceOpts(r) }; return; }
  const h = GD.taker, p = L.pl[h], s = r.side, dir = scDir(s), C = scCpu(s), k = r.k;
  for (const q of L.pl) { q.vx = q.vy = 0; q.act = ''; q.actT = 0; }
  // (the taker faces into the pitch, so the ball at their feet is in it)
  { const fx = SC_RULES.len / 2 - p.x, fy = -p.y, n = hyp(fx, fy) || 1; p.fx = fx / n; p.fy = fy / n; }
  scGain(h, 'restart'); L.ball.x = r.at.x; L.ball.y = r.at.y;
  scGo('live');
  const mates = L.pl.map((q, j) => j).filter(j => j !== h && L.pl[j].side === s && !L.pl[j].off);
  const best = (list, f) => list.reduce((b, j) => b < 0 || f(j) > f(b) ? j : b, -1);
  const tap = () => { if (G.restart && G.restart === r) { const t = scTake(); if (t.ok) G.taken[k]++; } };
  // (a free kick or a throw-in goes in the set pieces' log as it's taken, with the pick when there was one)
  if (k === 'free' || k === 'throw') scSpTaken(k, s, pk ? pk.pick : '');
  if (k === 'penalty') {
    // (a corner and a power against a keeper who guesses: SC_PEN, the shoot-out's own odds)
    const K = scPenKick(p, L.pl[scGk(1 - s)], pk ? { aim: pk.pick, pow: pk.pow } : null, null);
    GD.pen = { aim: K.aim, pow: K.pow, dive: K.dive, early: K.early, res: K.res };
    tap(); return scShoot(h, 'pen', { aim: scAimNum(K.aim), res: K.res, pow: K.pow === 'blast' ? 1 : .6 });
  }
  if (k === 'kickoff') { const j = best(mates.filter(j => !scIsGk(L.pl[j])), j => -hyp(L.pl[j].x - (r.at.x - dir * 8), L.pl[j].y - r.at.y)); return scPassTo(h, j, 'feet'); }
  if (k === 'throw' && pk && pk.pick === 'long') {
    // a long throw: the furthest open teammate up the line, twenty-odd yards
    const j = best(mates.filter(j => !scIsGk(L.pl[j]) && hyp(L.pl[j].x - p.x, L.pl[j].y - p.y) < 34), j => (scUp(s, L.pl[j].x) - scUp(s, p.x)) * .05 + Math.min(scRoom(s, L.pl[j].x, L.pl[j].y), 8) * .05);
    if (j >= 0) return scPassTo(h, j, 'air', L.pl[j].x, L.pl[j].y, { flat: .9 });
  }
  if (k === 'throw') {
    const j = best(mates.filter(j => !scIsGk(L.pl[j]) && hyp(L.pl[j].x - p.x, L.pl[j].y - p.y) < 26), j => scSpotVal(s, L.pl[j].x, L.pl[j].y) + Math.min(scRoom(s, L.pl[j].x, L.pl[j].y), 6) * .02 - scLaneRisk(s, p.x, p.y, L.pl[j].x, L.pl[j].y));
    if (j >= 0) return scPassTo(h, j, 'air', L.pl[j].x, L.pl[j].y, { flat: .65 });
    tap(); return;
  }
  if (k === 'goalkick') {
    const j = best(mates.filter(j => L.pl[j].role === 'defender' && scRoom(s, L.pl[j].x, L.pl[j].y) > 12), j => scRoom(s, L.pl[j].x, L.pl[j].y));
    if (j >= 0 && R() < C.short) return scPassTo(h, j, 'feet');
    const ok = scLong(h, 'goal kick'); tap(); return ok;
  }
  const cross = (near, tag) => {
    // (near or far: the post nearer the ball's side, or the other; left to the CPU, either)
    const bs = Math.sign(p.y * dir) || 1, post = near == null ? (R() < .5 ? -1 : 1) : near ? bs : -bs, [tx, ty] = scAt(s, SC_RULES.len - (near ? 5 : near === false ? 8 : 6 + R() * 6), post * (near == null ? 1.5 + R() * 4.5 : near ? 2 : 4.5));
    const j = best(mates.filter(j => !scIsGk(L.pl[j])), j => -hyp(L.pl[j].x - tx, L.pl[j].y - ty) + L.pl[j].r.head * .3);
    return scPassTo(h, j, 'air', tx, ty, { cross: true, err: .015, sp: tag || '' });
  };
  const short = () => { const j = best(mates.filter(j => !scIsGk(L.pl[j]) && hyp(L.pl[j].x - p.x, L.pl[j].y - p.y) < 20), j => -hyp(L.pl[j].x - p.x, L.pl[j].y - p.y) + Math.min(scRoom(s, L.pl[j].x, L.pl[j].y), 6) * .3); if (j >= 0) return scPassTo(h, j, 'feet'); tap(); return true; };
  // (a corner: yours from the card, or the CPU's by skill; both go in the habits, and the log)
  if (k === 'corner') { const pick = pk ? pk.pick : scCornerPick(s); G.habit[s].corner[pick]++; scSpTaken('corner', s, pick);
    // (short: played to the nearest, who cuts it back along the ground to the edge of the box: no header to win)
    if (pick === 'short') { const ok = short(); L.cutback = { side: s, t: L.t }; return ok; }
    return cross(pick === 'near', pick); }
  // (a long ball: in the air to the furthest teammate up the pitch who is onside and has room)
  const long = () => { const j = best(mates.filter(j => !scIsGk(L.pl[j]) && scUp(s, L.pl[j].x) <= L.line[s]), j => scUp(s, L.pl[j].x) * .05 + Math.min(scRoom(s, L.pl[j].x, L.pl[j].y), 10) * .08);
    if (j < 0) return short(); const q = L.pl[j]; return scPassTo(h, j, 'air', q.x + dir * 3, q.y); };
  if (k === 'free' && pk) { if (pk.pick === 'shoot') { tap(); return scShoot(h, 'fk'); } return pk.pick === 'cross' ? cross() : pk.pick === 'long' ? long() : short(); }
  if (k === 'free') {
    const O = scShotOdds(p, 'fk', p.x, p.y), d = hyp(scGoalX(s) - p.x, p.y);
    if (d < 30 && Math.abs(p.y) < 18 && scShotEv(O) > C.at * .8) { tap(); return scShoot(h, 'fk'); }
    if (scUp(s, p.x) > 70) return cross();
  }
  // anything else (a free kick in open play): the player on the ball thinks, and a tap takes it if they keep it
  scThink(h);
  tap();
}

/* ---------- the clock and the beats ---------- */
// (a power cast in a step is committed once the tick is done, so the save is whole: GD.commit, 13-powers.js)
function scTick(dt) { scTickNow(dt); if (GD && GD.commit) { GD.commit = null; scCommit('power'); } }
function scTickNow(dt) {
  if (!GD || GD.ph === 'over') return;
  GD.t += dt;
  if (GD.ph === 'intro') { if (GD.t >= SC_PACE.intro) scSetPiece(); return; }
  if (GD.ph === 'live') {
    GD.acc += dt;
    while (GD.acc >= SC_DT && GD.ph === 'live') { GD.acc -= SC_DT; scStep(SC_DT); if (GD.ph === 'over') return; scClock(SC_DT); }
    return;
  }
  // (a card of yours waiting holds the game still, the clock too: a set piece, or a change)
  if (GD.ph === 'take' && GD.choice) return;
  if (GD.sub && (GD.ph === 'dead' || GD.ph === 'break')) return;
  if (GD.ph === 'dead' || GD.ph === 'set' || GD.ph === 'take') { if (scClock(dt)) return; }
  if (GD.ph === 'dead') { if (GD.t >= GD.deadT) scSetPiece(); return; }
  if (GD.ph === 'set') {
    const W = GD.set, u = Math.min(1, GD.t / SC_PACE.set), e = u * u * (3 - 2 * u);
    L.pl.forEach((p, i) => { const a = W.from[i], b = W.to[i], px = p.x, py = p.y; p.x = lerp(a[0], b[0], e); p.y = lerp(a[1], b[1], e); const v = hyp(p.x - px, p.y - py); if (v > 1e-3) { p.fx = (p.x - px) / v; p.fy = (p.y - py) / v; } });
    if (u >= 1) { for (const p of L.pl) { p.vx = p.vy = 0; } scGo('take'); }
    return;
  }
  if (GD.ph === 'take') { if (GD.t >= SC_PACE.take) scTakeNow(); return; }
  if (GD.ph === 'break') { if (GD.t >= SC_PACE.break) scSetPiece(); return; }
  if (GD.ph === 'so') scSoTick();
}
// the clock runs; when the period's time is up it ends, unless a penalty waits or a shot is on its way. True: it ended
function scClock(dt) {
  if (G.yard) return false;
  const r = scRun(dt); if (!r.end) return false;
  if (G.restart && G.restart.k === 'penalty') return false;
  if (GD.ph === 'live' && L.ball.st === 'free' && L.ball.k === 'shot') return false;
  return scPeriodOver();
}
function scPeriodOver() {
  const r = scPeriodEnd(); if (r == null) return false;
  if (r === 'over') { scEndMatch(); return true; }
  scBallAt(SC_RULES.len / 2, 0); L.runs = {};
  // (curses last until half time, and no further)
  scCursesOff();
  // (powers are for open play: none goes on into the shoot-out, where only From the Spot counts)
  if (r === 'shootout' && G.fxs && G.fxs.length) { G.fxs = []; scFxNow(); }
  // (and no potion goes on into it either: a Steadying Tonic and Boot Grease wear off as it starts)
  if (r === 'shootout' && G.tonic) { G.tonic = [-1, -1]; G.grease = [-1, -1]; }
  if (r === 'shootout') {
    // each side's kickers: the best shooters first, the keeper last; round again if it lasts
    GD.so = { order: [0, 1].map(s => L.pl.map((p, i) => i).filter(i => L.pl[i].side === s && !L.pl[i].off).sort((a, b) => (scIsGk(L.pl[a]) - scIsGk(L.pl[b])) || L.pl[b].r.shoot - L.pl[a].r.shoot || a - b)), n: [0, 0], last: null, cur: null, wait: null, goals: [0, 0] };
    GD.msg = `Still level at ${G.score[0]}-${G.score[1]} after extra time. Penalties.`;
    scGo('so'); return true;
  }
  for (const p of L.pl) p.sta = Math.min(1, p.sta + SC_STA.ht);
  GD.msg = r === 'half' ? `Half time: ${G.teams[0].name} ${G.score[0]}, ${G.teams[1].name} ${G.score[1]}.` : `Level at ${G.score[0]}-${G.score[1]} at full time. Extra time: the next goal wins.`;
  // (Sister Hogline rolls the pitch: the drifts go)
  if (G.ground) { scGndRoll(); GD.msg += ` ${G.ground.said}`; }
  GD.big = { k: r === 'half' ? 'half' : 'et' };
  GD.potUsed = [false, false]; scTacWhistle(); scGo('break'); scCpuSubs(); scCpuPotion(); scSubOffer(); scCommit('break'); return true;
}
/* ---------- the shoot-out: 09-hands.js (scSoNext, scSoKickNow, scSoTick) ---------- */
function scEndMatch() {
  const O = G.over, w = O.win;
  GD.msg = `Full time: ${G.teams[w].name} win${O.by === 'golden' ? ' with a golden goal' : O.by === 'so' ? ` on penalties, ${O.so[w]}-${O.so[1 - w]}` : ''}. ${G.teams[0].short} ${O.score[0]}, ${G.teams[1].short} ${O.score[1]}.`;
  scGo('over');
  if (SC_HOOK.onOver) try { SC_HOOK.onOver(scSummary()); } catch (e) { console.error(e); }
}
function scSummary() {
  const c = a => a.slice();
  return { score: (G.over ? G.over.score : G.score).slice(), played: G.over && G.over.played ? G.over.played.slice() : null, teams: G.teams.map(t => t.name), skill: G.skill.slice(), win: G.over ? G.over.win : null, by: G.over ? G.over.by : null, so: G.over && G.over.so ? G.over.so.slice() : null,
    et: G.half === 3 || !!G.so, mins: G.mins, shots: c(G.shots), sot: c(G.sot), saves: c(G.saves), blocks: c(G.blocks), fouls: c(G.fouls), yellow: c(G.cards.y), red: c(G.cards.r), y2: c(G.cards.y2),
    subs: c(G.subs), tac: c(G.tac), pots: (G.pots || []).map(e => Object.assign({}, e)), ground: G.ground ? JSON.parse(JSON.stringify(G.ground.tally)) : null, powers: !!G.powers, casts: (G.casts || []).map(e => Object.assign({}, e)), ultUsed: G.ultUsed ? c(G.ultUsed) : [false, false], flow: G.flow ? G.flow.map(v => Math.round(v * 10) / 10) : [0, 0], song: G.song ? c(G.song) : [0, 0], tacLog: G.tacLog.map(e => Object.assign({}, e)), habit: JSON.parse(JSON.stringify(G.habit)), read: JSON.parse(JSON.stringify(G.read)),
    line: G.tm.map(m => m.ln ? Math.round(m.line / m.ln * 10) / 10 : null), pressD: G.tm.map(m => m.pn ? Math.round(m.press / m.pn * 10) / 10 : null), longShare: G.passTry.map((n, s) => n ? Math.round(G.longP[s] / n * 1000) / 1000 : 0),
    sp: G.spLog.map(e => ({ k: e.k, side: e.side, pick: e.pick, goal: e.goal, shot: e.shot, kept: e.kept })),
    // (the box: everyone who played for each side, by roster index, on now or come off)
    box: [0, 1].map(s => G.lineup[s].concat(G.subOff[s]).filter((ri, i, a) => a.indexOf(ri) === i).map(ri => Object.assign({ ri, n: G.teams[s].roster[ri].n }, G.stat[s][ri]))), corners: c(G.corners), offsides: c(G.offs), passes: c(G.passes), passTry: c(G.passTry), through: c(G.through), crosses: c(G.crosses), headers: c(G.headers), og: c(G.og),
    poss: G.possT.map(t => Math.round(t)), taken: Object.assign({}, G.taken), on: G.on.slice(), goals: G.log.filter(e => e.k === 'goal').map(e => Object.assign({}, e)),
    sta: [0, 1].map(s => Math.round(scOn(s).reduce((a, p) => a + p.sta, 0) / Math.max(1, scOn(s).length) * 100) / 100) };
}
// a whole match at once, CPU against CPU, through the same flow (the match on show and the random stream are left as
// they were when keep is set); watch is the time it would take to watch
function scSimMatch(opts) {
  const hooks = Object.assign({}, SC_HOOK), was = opts && opts.keep ? { G, GD, L, rand: engRand } : null;
  SC_HOOK.onOver = SC_HOOK.onPhase = SC_HOOK.onEv = SC_HOOK.onSave = null;
  let watch = 0, out;
  try {
    scStart(opts);
    const dt = SC_DT * 6;
    for (let i = 0; i < 200000 && GD.ph !== 'over'; i++) { scTick(dt); watch += dt; }
    out = Object.assign(scSummary(), { watch: Math.round(watch) });
  } finally { Object.assign(SC_HOOK, hooks); if (was) { G = was.G; GD = was.GD; L = was.L; engRand = was.rand; scFxNow(); } }
  return out;
}
