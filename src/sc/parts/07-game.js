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
   - so: the shoot-out, a kick at a time (scSoKickNow): each side's best shooters first, kicker against keeper on the
     same odds as a penalty.
   - over: the end; onOver hears the summary.
   The clock runs in every beat but the break and the shoot-out (a running clock). When time is up the period ends,
   except while a penalty waits or a shot is on its way (time is added for a penalty, by the rules).
   G (plain JSON) adds { teams, skill, lineup, stat (by side and roster index: g, a, sh, sot, sv, tk, pa, pt, int, fo,
   yc, rc), shots, sot, saves, blocks, fouls, cards: { y, r, y2 }, corners, offs, passes, passTry, through, crosses,
   headers, og, possT, taken (each restart kind, as taken) } to the rules' match. GD is the match on show, plain JSON. */
const SC_PACE = { intro: 1, dead: .9, goal: 1.8, set: .9, take: .45, break: 2, so: 1.1 };
const SC_HOOK = { onOver: null, onPhase: null, onEv: null };
let GD = null;

function scStart(opts) {
  const o = opts || {}, T = o.teams || [];
  engSeed(o.seed == null ? null : o.seed);
  scNewMatch({ mins: o.mins, offside: o.offside, first: o.first, soFirst: o.soFirst });
  G.teams = [scTeam(T[0] || SC_CLUBS.home), scTeam(T[1] || SC_CLUBS.away)];
  G.skill = [0, 1].map(s => { const k = Array.isArray(o.skill) ? o.skill[s] : o.skill; return [0, 1, 2].includes(k) ? k : 1; });
  G.lineup = G.teams.map(t => t.spot.slice());
  G.stat = G.teams.map(t => t.roster.map(() => ({ g: 0, a: 0, sh: 0, sot: 0, sv: 0, tk: 0, pa: 0, pt: 0, int: 0, fo: 0, yc: 0, rc: 0 })));
  const two = () => [0, 0];
  Object.assign(G, { poss: G.first, shots: two(), sot: two(), saves: two(), blocks: two(), fouls: two(), cards: { y: two(), r: two(), y2: two() }, corners: two(), offs: two(),
    passes: two(), passTry: two(), through: two(), crosses: two(), headers: two(), og: two(), possT: two(), taken: { kickoff: 0, throw: 0, goalkick: 0, corner: 0, free: 0, penalty: 0 } });
  scNewPlay();
  GD = { ph: 'intro', t: 0, acc: 0, msg: `${G.teams[0].name} against ${G.teams[1].name}. The kick-off is coming.`, big: null, deadT: SC_PACE.dead, set: null, taker: -1, so: null };
  const S = scSetSpots(G.restart);
  L.pl.forEach((p, i) => { [p.x, p.y] = S.to[i]; });
  GD.taker = S.taker;
  return G;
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
  const B = L.ball; scBallAt(clamp(B.x, 0, SC_RULES.len), clamp(B.y, -SC_RULES.wid / 2, SC_RULES.wid / 2));
  L.move = { side: G.poss, n: 0, sw: 0 }; L.runs = {};
  for (const p of L.pl) { if (p.act !== 'down') { p.act = ''; p.actT = 0; } }
  GD.msg = msg || GD.msg; GD.big = big ? { k: big } : null; GD.deadT = big === 'goal' ? SC_PACE.goal : SC_PACE.dead;
  scGo('dead');
}
// a goal (a shot, or the ball over the line between the posts): the rules have it; a golden goal ends the match
function scGoalNow(r, S) {
  const s = r.side, p = S ? L.pl[S.i] : null, as = S && S.pass >= 0 && S.pass !== p.ri ? G.teams[s].roster[S.pass].n : '';
  scEv('goal', p ? p.n : '', S ? S.kind : 'own');
  const msg = p ? `Goal! ${p.n} scores for ${G.teams[s].name}${S.kind === 'head' ? ' with a header' : S.kind === 'pen' ? ' from the spot' : S.kind === 'fk' ? ' from the free kick' : ''}.${as ? ` Set up by ${as}.` : ''}${S.move >= 3 ? ` A move of ${S.move} passes.` : ''}` : `Goal! An own goal, for ${G.teams[s].name}.`;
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
  const tp = L.pl[taker], back = r.k === 'throw' ? 0 : .9;
  to[taker] = [a.x - scDir(s) * back * (r.k === 'corner' ? 0 : 1), a.y + (r.k === 'corner' ? Math.sign(a.y) * .8 : 0)];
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
// the taker takes it
function scTakeNow() {
  const r = G.restart; if (!r) return scGo('live');
  const h = GD.taker, p = L.pl[h], s = r.side, dir = scDir(s), C = scCpu(s), k = r.k;
  for (const q of L.pl) { q.vx = q.vy = 0; q.act = ''; q.actT = 0; }
  scGain(h, 'restart'); L.ball.x = r.at.x; L.ball.y = r.at.y;
  scGo('live');
  const mates = L.pl.map((q, j) => j).filter(j => j !== h && L.pl[j].side === s && !L.pl[j].off);
  const best = (list, f) => list.reduce((b, j) => b < 0 || f(j) > f(b) ? j : b, -1);
  const tap = () => { if (G.restart && G.restart === r) { const t = scTake(); if (t.ok) G.taken[k]++; } };
  if (k === 'penalty') { tap(); return scShoot(h, 'pen'); }
  if (k === 'kickoff') { const j = best(mates.filter(j => !scIsGk(L.pl[j])), j => -hyp(L.pl[j].x - (r.at.x - dir * 8), L.pl[j].y - r.at.y)); return scPassTo(h, j, 'feet'); }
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
  const cross = () => {
    const post = R() < .5 ? -1 : 1, [tx, ty] = scAt(s, SC_RULES.len - 6 - R() * 6, post * (1.5 + R() * 4.5));
    const j = best(mates.filter(j => !scIsGk(L.pl[j])), j => -hyp(L.pl[j].x - tx, L.pl[j].y - ty) + L.pl[j].r.head * .3);
    return scPassTo(h, j, 'air', tx, ty, { cross: true, err: .015 });
  };
  if (k === 'corner') {
    if (G.skill[s] >= 1 && R() < .2) { const j = best(mates.filter(j => hyp(L.pl[j].x - p.x, L.pl[j].y - p.y) < 15), j => -hyp(L.pl[j].x - p.x, L.pl[j].y - p.y)); if (j >= 0) return scPassTo(h, j, 'feet'); }
    return cross();
  }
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
function scTick(dt) {
  if (!GD || GD.ph === 'over') return;
  GD.t += dt;
  if (GD.ph === 'intro') { if (GD.t >= SC_PACE.intro) scSetPiece(); return; }
  if (GD.ph === 'live') {
    GD.acc += dt;
    while (GD.acc >= SC_DT && GD.ph === 'live') { GD.acc -= SC_DT; scStep(SC_DT); if (GD.ph === 'over') return; scClock(SC_DT); }
    return;
  }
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
  const r = scRun(dt); if (!r.end) return false;
  if (G.restart && G.restart.k === 'penalty') return false;
  if (GD.ph === 'live' && L.ball.st === 'free' && L.ball.k === 'shot') return false;
  return scPeriodOver();
}
function scPeriodOver() {
  const r = scPeriodEnd(); if (r == null) return false;
  if (r === 'over') { scEndMatch(); return true; }
  scBallAt(SC_RULES.len / 2, 0); L.runs = {};
  if (r === 'shootout') {
    // each side's kickers: the best shooters first, the keeper last; round again if it lasts
    GD.so = { order: [0, 1].map(s => L.pl.map((p, i) => i).filter(i => L.pl[i].side === s && !L.pl[i].off).sort((a, b) => (scIsGk(L.pl[a]) - scIsGk(L.pl[b])) || L.pl[b].r.shoot - L.pl[a].r.shoot || a - b)), n: [0, 0], last: null };
    GD.msg = `Still level at ${G.score[0]}-${G.score[1]} after extra time. Penalties.`;
    scGo('so'); return true;
  }
  for (const p of L.pl) p.sta = Math.min(1, p.sta + SC_STA.ht);
  GD.msg = r === 'half' ? `Half time: ${G.teams[0].name} ${G.score[0]}, ${G.teams[1].name} ${G.score[1]}.` : `Level at ${G.score[0]}-${G.score[1]} at full time. Extra time: the next goal wins.`;
  GD.big = { k: r === 'half' ? 'half' : 'et' };
  scGo('break'); return true;
}
/* ---------- the shoot-out ---------- */
// a kick: kicker against keeper, on a penalty's odds
function scSoKickNow() {
  const s = scSoTurn(), O = GD.so.order[s], i = O[GD.so.n[s]++ % O.length], p = L.pl[i], g = L.pl[scGk(1 - s)];
  const od = scShotOdds(p, 'pen', scPenSpot(s).x, 0), res = R() > od.onT ? 'miss' : R() < od.q ? 'goal' : 'save';
  const k = scSoKick(res === 'goal', s);
  GD.so.last = { side: s, i, ri: p.ri, res };
  GD.msg = `Penalties: ${p.n} ${res === 'goal' ? 'scores' : res === 'save' ? `is saved by ${g.n}` : 'misses'}. ${G.teams[0].short} ${k.goals[0]}, ${G.teams[1].short} ${k.goals[1]}.`;
  scEv('so', p.n, res);
  if (k.win != null) scEndMatch();
}
function scSoTick() { if (GD.t >= SC_PACE.so) { GD.t = 0; scSoKickNow(); } }
function scEndMatch() {
  const O = G.over, w = O.win;
  GD.msg = `Full time: ${G.teams[w].name} win${O.by === 'golden' ? ' with a golden goal' : O.by === 'so' ? ` on penalties, ${O.so[w]}-${O.so[1 - w]}` : ''}. ${G.teams[0].short} ${O.score[0]}, ${G.teams[1].short} ${O.score[1]}.`;
  scGo('over');
  if (SC_HOOK.onOver) try { SC_HOOK.onOver(scSummary()); } catch (e) { console.error(e); }
}
function scSummary() {
  const c = a => a.slice();
  return { score: G.score.slice(), teams: G.teams.map(t => t.name), skill: G.skill.slice(), win: G.over ? G.over.win : null, by: G.over ? G.over.by : null, so: G.over && G.over.so ? G.over.so.slice() : null,
    et: G.half === 3 || !!G.so, mins: G.mins, shots: c(G.shots), sot: c(G.sot), saves: c(G.saves), blocks: c(G.blocks), fouls: c(G.fouls), yellow: c(G.cards.y), red: c(G.cards.r), y2: c(G.cards.y2),
    corners: c(G.corners), offsides: c(G.offs), passes: c(G.passes), passTry: c(G.passTry), through: c(G.through), crosses: c(G.crosses), headers: c(G.headers), og: c(G.og),
    poss: G.possT.map(t => Math.round(t)), taken: Object.assign({}, G.taken), on: G.on.slice(), goals: G.log.filter(e => e.k === 'goal').map(e => Object.assign({}, e)),
    sta: [0, 1].map(s => Math.round(scOn(s).reduce((a, p) => a + p.sta, 0) / Math.max(1, scOn(s).length) * 100) / 100) };
}
// a whole match at once, CPU against CPU, through the same flow (the match on show and the random stream are left as
// they were when keep is set); watch is the time it would take to watch
function scSimMatch(opts) {
  const hooks = Object.assign({}, SC_HOOK), was = opts && opts.keep ? { G, GD, L, rand: engRand } : null;
  SC_HOOK.onOver = SC_HOOK.onPhase = SC_HOOK.onEv = null;
  let watch = 0, out;
  try {
    scStart(opts);
    const dt = SC_DT * 6;
    for (let i = 0; i < 200000 && GD.ph !== 'over'; i++) { scTick(dt); watch += dt; }
    out = Object.assign(scSummary(), { watch: Math.round(watch) });
  } finally { Object.assign(SC_HOOK, hooks); if (was) { G = was.G; GD = was.GD; L = was.L; engRand = was.rand; } }
  return out;
}
