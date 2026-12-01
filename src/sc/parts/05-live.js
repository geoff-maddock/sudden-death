/* The Hoarfrost Pitch: the live play (issue #122, phase 1). Twenty-two players on a fixed step (SC_DT), the ball at a
   player's feet, rolling on the ground or in the air. The ratings settle what happens when players meet.
   - Running: each player runs toward where they want to be at their pace (scMove), building speed, and turning more
     slowly the faster they go. Running hard spends stamina; walking gets it back. A tired player is slower, tackles
     later and shoots worse.
   - The ball (L.ball): at the feet of its holder (dribbled a little ahead), or free: rolling and slowing on the grass,
     or in the air (a lofted pass, a cross, a clearance: up and down, landing where it was aimed, with a bounce). Whoever
     reaches a loose ball first has it; two who reach it together contest it on touch and size. A ball in the air at
     head height is headed: a header at goal from a cross near it, a clearance by a defender, or a ball cushioned down.
   - A pass rolls to where the receiver is going, a through ball into the space ahead of a runner, a lofted ball through
     the air. An opponent it passes close to may cut it out (tackling and vision against its pace). The receiver's
     first touch settles it, or a poor one (touch) knocks it loose. Offside is judged at the pass by the rules
     (02-rules.js, scPass).
   - The move (L.move): every completed pass adds to it, and a pass that switches the play from one side of the pitch to
     the other is counted too. A turnover or a dead ball ends it. A shot from a move of three or more is more
     accurate, and the keeper is less set the more the move switched sides.
   - A shot is settled at the strike (scShotOdds): blocked by a defender in its lane, wide or over (a goal kick, or a
     corner off a defender, by the rules), saved, or in. The save is keeping against the shot's power, distance and
     angle, and whether the keeper is set: they follow the ball a moment late (scKeeper), so a ball across the six-yard
     box and a quick shot finds them out of place. A save is held, pushed wide (a corner) or comes loose (a rebound).
   - Without the ball each side keeps its formation's shape (scForm): the block steps up and drops off with the ball,
     the back line holds goal-side of it, and in possession the forwards stay on the last defender's shoulder and now
     and then run beyond it. The nearest defender closes the carrier down; the others mark the attacker nearest their
     place, goal-side.
   - Tackles (scTackles): a standing tackle is safe and often misses; a slide wins it more often from further, but a
     late one (from behind, or tired) is a foul. Fouls go to the rules (scFoul): a free kick, or a penalty in the box,
     and a card for a bad one (SC_FOULS).
   Yards: x along the pitch from the left goal line (0 to 100), y across from the middle (-32.5 to 32.5).
   L is the play, plain JSON (players by index, no references): { pl, ball, t, ev, think, carry, last, move, chase,
   line, mark, runs, eye }. A player sent off has off set and is off the pitch. */
// a corner's delivery against the keeper's claim: to the far post, times the keeper's size; to the near post, crowded
const SC_CORNER = { far: .8, near: .7 };
const SC_DT = 1 / 30, SC_BODY = .9, SC_REACH = 1.05, SC_GRAV = 11, SC_BAR = 2.67;
const SC_RUN = { top: 7.2, topK: .45, acc: 7, accK: .5, turn: .55, dribble: .86, tired: .6 };
const SC_STA = { run: .0034, rest: .0016, floor: .3, ht: .12 };
const SC_V = { shot: 34, shotK: 1.2, clear: 28, punt: 30 };
const SC_TOUCH = { bad: .1, k: .012, fast: .006, high: .06, press: .05 };
// the tackles: a standing one's odds and a slide's; how often each is a foul, and a card
const SC_TACKLE = { stand: .3, slide: .5, k: .03, reach: 1.25, slideAt: 2.3, cd: .75 };
// (red: a straight red's chance on a foul, .012 since phase 12's lab, so about one match in eight sees a red; it was .006)
const SC_FOULS = { stand: .05, slide: .15, behind: .14, tired: .1, hold: .01, shove: .03, yellow: .2, yBehind: .2, red: .012, box: .15 };
let L = null;

// a point for side from [yards up from its own goal line, across (its left negative)]
function scAt(side, u, v) { const d = scDir(side); return [d > 0 ? u : SC_RULES.len - u, v * d]; }
function scEv(k, s, o) {
  const e = { k, s: s || '', o: o == null ? '' : o, t: Math.round(L.t * 100) / 100 }; L.ev.push(e); if (L.ev.length > 60) L.ev.shift();
  scSayEv(e);
  if (SC_HOOK.onEv) try { SC_HOOK.onEv(Object.assign({ side: G.poss }, e)); } catch (er) { console.error(er); }
}
function scNewPlay() {
  const pl = [];
  for (const side of [0, 1]) {
    const T = G.teams[side], F = SC_FORM[T.form];
    F.forEach(([pos, role], k) => {
      const ri = G.lineup[side][k], m = T.roster[ri];
      pl.push({ side, ri, k, pos, role, n: m.n, kind: m.kind, num: m.num, r: Object.assign({}, m.r), siz: m.siz, nerve: m.nerve, x: 50, y: 0, vx: 0, vy: 0, fx: scDir(side), fy: 0, sta: 1, stun: 0, cd: 0, act: '', actT: 0, off: false });
    });
  }
  L = { pl, ball: { st: 'dead', h: -1, x: 50, y: 0, z: 0, vx: 0, vy: 0, vz: 0, k: '', from: -1, to: -1, tx: 50, ty: 0, go: 0, tried: [], shot: null, skip: -1, head: [] },
    t: 0, ev: [], think: .3, carry: null, last: 0, move: { side: 0, n: 0, sw: 0 }, chase: [-1, -1], chaseT: 0, line: [50, 50], mark: [], markT: 0, runs: {}, eye: [[50, 0], [50, 0]], press: [-1, -1], got: 0 };
  return L;
}
const scHand = () => L.ball.st === 'feet' ? L.ball.h : -1;
const scGk = side => side * SC_RULES.side;
const scIsGk = p => p.role === 'keeper';
const scOn = side => L.pl.filter(p => p.side === side && !p.off);
const scOut10 = side => L.pl.filter(p => p.side === side && !p.off && !scIsGk(p));
function scNearest(x, y, list) { let b = null, bd = 1e9; for (const p of list) { const d = hyp(p.x - x, p.y - y); if (d < bd) { bd = d; b = p; } } return [b, bd]; }
// the dead ball: nobody can take it until the restart is taken
function scBallAt(x, y) { Object.assign(L.ball, { st: 'dead', h: -1, x, y, z: 0, vx: 0, vy: 0, vz: 0, k: '', from: -1, to: -1, go: 0, tried: [], shot: null, skip: -1, head: [] }); L.carry = null; }

/* ---------- running ---------- */
const scTop = (p, i) => (SC_RUN.top + p.r.pace * SC_RUN.topK) * (1 - SC_RUN.tired + SC_RUN.tired * p.sta) * (i === scHand() ? SC_RUN.dribble : 1) * (p.stun > 0 ? .2 : 1) * scFxP(p, 'spd') * SC_FXS[1 - p.side].slow;
// how fast p gets going, yards a second each second (spiked boots grip: 14-kit.js)
const scAccel = (p, braking) => (SC_RUN.acc + p.r.pace * SC_RUN.accK) * (.8 + .2 * p.sta) * (braking ? 1.6 : 1) * (1 + scGxN(p, 'grip'));
function scMove(p, i, tx, ty, dt, cap) {
  const top = scTop(p, i) * (cap || 1), dx = tx - p.x, dy = ty - p.y, d = hyp(dx, dy), sp = Math.min(top, d / .35);
  const wx = d > .05 ? dx / d * sp : 0, wy = d > .05 ? dy / d * sp : 0, v = hyp(p.vx, p.vy);
  let ax = wx - p.vx, ay = wy - p.vy;
  // (the part of the change across the way they're going is cut, the more the faster they go: wide turns at speed)
  if (v > .5) { const ux = p.vx / v, uy = p.vy / v, al = ax * ux + ay * uy, k = 1 - SC_RUN.turn * Math.min(1, v / top) * (1 - scGxN(p, 'grip')); ax = al * ux + (ax - al * ux) * k; ay = al * uy + (ay - al * uy) * k; }
  const need = hyp(ax, ay), braking = ax * p.vx + ay * p.vy < 0, mx = scAccel(p, braking) * dt;
  if (need > mx) { ax *= mx / need; ay *= mx / need; }
  p.vx += ax; p.vy += ay;
  scGlide(p, dt);
}
function scGlide(p, dt) {
  p.x = clamp(p.x + p.vx * dt, -3, SC_RULES.len + 3); p.y = clamp(p.y + p.vy * dt, -SC_RULES.wid / 2 - 3, SC_RULES.wid / 2 + 3);
  const v = hyp(p.vx, p.vy); if (v > .6) { p.fx = p.vx / v; p.fy = p.vy / v; }
  p.run = (p.run || 0) + v * dt * 1.4;
  // stamina: running hard spends it (less with stamina), walking gets it back
  // (a power's speed, or a slow on them, doesn't change what running costs: it's against their own top speed now)
  const full = (SC_RUN.top + p.r.pace * SC_RUN.topK) * scFxP(p, 'spd') * SC_FXS[1 - p.side].slow, f = v / full;
  // (by the match minute: scStaPace, 10-squad.js; pressing high, without the ball, costs more)
  const pace = scStaPace();
  if (f > .45) p.sta = Math.max(SC_STA.floor, p.sta - SC_STA.run * f * f * (1.3 - p.r.stam * .05) * pace * (G && G.tac && G.poss !== p.side ? scTac(p.side).sta : 1) * scFxP(p, 'tire') * SC_FXS[1 - p.side].drain * scLate(p) * dt);
  else p.sta = Math.min(1, p.sta + SC_STA.rest * (.6 + p.r.stam * .07) * pace * dt);
}
// nobody stands inside anybody else: a sweep along the pitch (sorted by x), so only near neighbours are compared
function scSeparate() {
  const pl = L.pl, ix = L.ix || (L.ix = pl.map((_, i) => i));
  for (let a = 1; a < ix.length; a++) { const v = ix[a]; let b = a - 1; while (b >= 0 && pl[ix[b]].x > pl[v].x) { ix[b + 1] = ix[b]; b--; } ix[b + 1] = v; }
  for (let a = 0; a < ix.length; a++) {
    const A = pl[ix[a]]; if (A.off) continue;
    for (let b = a + 1; b < ix.length; b++) {
      const B = pl[ix[b]]; if (B.x - A.x >= SC_BODY) break; if (B.off) continue;
      const dx = B.x - A.x, dy = B.y - A.y, d = hyp(dx, dy);
      if (d < SC_BODY && d > .001) { const k = (SC_BODY - d) / 2 / d; A.x -= dx * k; A.y -= dy * k; B.x += dx * k; B.y += dy * k; }
    }
  }
}

/* ---------- the keeper ---------- */
// where side's keeper stands for a ball at (x, y): on the line from the middle of the goal to it, coming off the line
// further the further away it is
function scKeeperSpot(side, x, y) {
  const gx = scHomeX(side), out = scDir(side), dx = (x - gx) * out, d = hyp(dx, y) || 1;
  if (dx < .5) return [gx + out * .6, clamp(y, -SC_RULES.goal / 2 + .3, SC_RULES.goal / 2 - .3)];
  const off = clamp(1.2 + d * .055, 1.2, 5.5);
  return [gx + out * dx / d * off, clamp(y / d * off, -SC_RULES.goal / 2 - 1, SC_RULES.goal / 2 + 1)];
}
function scKeeper(g, i, dt) {
  const B = L.ball, E = L.eye[g.side], lag = .34 - g.r.keep * .013;
  E[0] += (B.x - E[0]) * Math.min(1, dt / lag); E[1] += (B.y - E[1]) * Math.min(1, dt / lag);
  if (scHand() === i) { g.vx *= .8; g.vy *= .8; scGlide(g, dt); g.x = clamp(g.x, .4, SC_RULES.len - .4); return; }
  // (a loose ball in their box that they get to first: they come for it)
  if (L.chase[g.side] === i && B.st === 'free') { const m = scMeet(g, i); return scMove(g, i, m[0], m[1], dt); }
  const [tx, ty] = scKeeperSpot(g.side, E[0], E[1]), d = hyp(tx - g.x, ty - g.y);
  if (d > 3) return scMove(g, i, tx, ty, dt);
  const sp = (2.2 + g.r.keep * .22) * (g.stun > 0 ? .3 : 1), st = Math.min(d, sp * dt);
  if (d > 1e-4) { g.vx = (tx - g.x) / d * st / dt; g.vy = (ty - g.y) / d * st / dt; g.x += (tx - g.x) / d * st; g.y += (ty - g.y) / d * st; } else g.vx = g.vy = 0;
  g.fx = scDir(g.side); g.fy = 0;
}
// 1 when the keeper is where they should be for a shot from (x, y), down to 0 two yards and more out of place
function scSet(g, x, y) { const [tx, ty] = scKeeperSpot(g.side, x, y); return clamp(1 - hyp(tx - g.x, ty - g.y) / 2.2, 0, 1); }

/* ---------- one step ---------- */
function scStep(dt) {
  L.t += dt;
  for (const p of L.pl) { if (p.stun > 0) p.stun -= dt; if (p.cd > 0) p.cd -= dt; if (p.actT > 0 && (p.actT -= dt) <= 0) p.act = ''; }
  const h = scHand();
  if (G.yard) scYardStep();
  // (the CPU keeps its hands off a player you are playing)
  if (h >= 0 && !scYoursNow(h)) { L.think -= dt; if (L.think <= 0) { L.think = (.18 + R() * .18) * (G.skill[L.pl[h].side] === 0 ? 1.25 : 1); if (G.yard) scYardThink(h); else scThink(h); if (GD.ph !== 'live') return; } }
  scHandsStep(dt);
  if ((L.chaseT -= dt) <= 0) { L.chaseT = .1; scChase(); }
  if ((L.markT -= dt) <= 0) { L.markT = .3; scLines(); scMarks(); scRuns(); }
  L.pl.forEach((p, i) => {
    if (p.off) return;
    if (scIsGk(p)) return scKeeper(p, i, dt);
    if (p.act === 'slide' || p.stun > 0) { p.vx *= 1 - Math.min(1, dt * 3); p.vy *= 1 - Math.min(1, dt * 3); return scGlide(p, dt); }
    const mine = scYoursNow(i), tg = mine ? scSteerAim(p, i) : scAim(p, i); scMove(p, i, tg[0], tg[1], dt, G.ground && !mine ? (tg[2] || 1) * scGndCap(p, i) : tg[2]);
  });
  scSeparate();
  scTackles(); scSpStep(); scTmStep(dt); if (G.powers) scPowersStep(dt); if (G.ground) scGndStep(dt);
  if (GD.ph !== 'live') return;
  scBall(dt);
  if (GD.ph === 'live') G.possT[G.poss] += dt;
}

/* ---------- where each player is going ---------- */
// the second-last opponent's line, up the pitch from side's own goal: where side's forwards must stay behind (L.line)
function scLines() {
  for (const s of [0, 1]) {
    let a = 0, b = 0;
    for (const p of scOn(1 - s)) { const u = scUp(s, p.x); if (u > a) { b = a; a = u; } else if (u > b) b = u; }
    L.line[s] = Math.max(SC_RULES.len / 2, b);
  }
}
// who each side sends at a ball nobody has: the player who can get to it soonest (L.chase); keepers only in their box
function scChase() {
  const B = L.ball; L.chase = [-1, -1];
  if (B.st !== 'free' || B.k === 'shot') return;
  const S = scBallPath();
  for (const s of [0, 1]) {
    if (B.to >= 0 && L.pl[B.to].side === s && !L.pl[B.to].off) { L.chase[s] = B.to; continue; }
    let b = -1, bt = 1e9;
    L.pl.forEach((p, i) => {
      if (p.side !== s || p.off || p.stun > 0) return;
      if (scIsGk(p) && !scInBox(s, B)) return;
      const t = scMeetT(p, i, S) - (L.chase0 && L.chase0[s] === i ? .2 : 0); if (t < bt) { bt = t; b = i; }
    });
    L.chase[s] = b;
  }
  L.chase0 = L.chase.slice();
}
// where the ball will be over the next three seconds, every fifth of one: [x, y, z, t] (a ball in the air is takeable
// once it's below head height)
function scBallPath() {
  const B = L.ball, out = []; let x = B.x, y = B.y, z = B.z, vx = B.vx, vy = B.vy, vz = B.vz;
  for (let t = .2; t <= 3.01; t += .2) {
    for (let k = 0; k < 4; k++) {
      const h = .05; x += vx * h; y += vy * h;
      if (z > 0 || vz > 0) { z += vz * h; vz -= SC_GRAV * h; if (z <= 0) { z = 0; vz = Math.abs(vz) > 2.5 ? -vz * .35 : 0; vx *= .7; vy *= .7; } }
      else { const v = hyp(vx, vy), nv = Math.max(0, v - scDrag(v) * h); if (v > 1e-6) { vx *= nv / v; vy *= nv / v; } }
    }
    out.push([clamp(x, 0, SC_RULES.len), clamp(y, -SC_RULES.wid / 2, SC_RULES.wid / 2), z, t]);
  }
  return out;
}
function scMeetT(p, i, S) { const top = scTop(p, i); for (const [x, y, z, t] of S) if (z < 2.4 && hyp(x - p.x, y - p.y) <= top * t * .9 + .5) return t; return 4 + hyp(S[S.length - 1][0] - p.x, S[S.length - 1][1] - p.y) / top; }
function scMeet(p, i) { const S = scBallPath(), top = scTop(p, i); for (const [x, y, z, t] of S) if (z < 2.4 && hyp(x - p.x, y - p.y) <= top * t * .9 + .5) return [x, y]; const e = S[S.length - 1]; return [e[0], e[1]]; }
// the defender of side who closes the carrier down: the nearest, with a lean to whoever was already doing it
function scPresser(side, c) {
  let b = -1, bd = 1e9;
  L.pl.forEach((p, i) => { if (p.side !== side || p.off || scIsGk(p) || p.stun > 0) return; const d = hyp(p.x - c.x, p.y - c.y) - (L.press[side] === i ? 2 : 0); if (d < bd) { bd = d; b = i; } });
  L.press[side] = b; return b;
}
// does side close the carrier down where they are now? (the CPU's skill: 06-cpu.js, scPressOn)
function scAim(p, i) {
  const B = L.ball, h = scHand(), s = p.side;
  if (i === h) return L.carry || scAt(s, SC_RULES.len, 0);
  if (B.st === 'free' && B.k !== 'shot') {
    if (B.to === i || L.chase[s] === i) { const m = scMeet(p, i); return [m[0], m[1]]; }
  }
  if (h >= 0) {
    const c = L.pl[h];
    if (c.side !== s) {
      const C = scCpu(s);
      // the presser goes at the carrier (an Archmage's from the goal side, cutting off the way to goal)
      if (scPressOn(s, c)) { const pi = scPresser(s, c); if (pi === i || ((G.skill[s] === 0 || scTac(s).second) && scSecond(s, c, pi) === i)) { const gx = scHomeX(s), d = hyp(gx - c.x, c.y) || 1; return [c.x + c.vx * .25 + (gx - c.x) / d * C.cover, c.y + c.vy * .25 - c.y / d * C.cover]; } }
      const m = L.mark[i];
      // a marker stands goal-side of their man (an Archmage's leans into the line from the ball, to cut the pass out)
      if (m != null && m >= 0 && !L.pl[m].off) { const a = L.pl[m], gx = scHomeX(s), d = hyp(gx - a.x, a.y) || 1, mx = a.x + (gx - a.x) / d * 2.2, my = a.y - a.y / d * 2.2; return [lerp(mx, lerp(a.x, c.x, .3), C.lane), lerp(my, lerp(a.y, c.y, .3), C.lane), scLegs(p, i)]; }
    } else if (L.runs[i] && L.runs[i].t > L.t) return [L.runs[i].x, L.runs[i].y];
  }
  const f = scForm(p); f.push(scLegs(p, i)); return f;
}
// a Squire's side sends a second player at the carrier
function scSecond(side, c, pi) { let b = -1, bd = 1e9; L.pl.forEach((p, i) => { if (p.side !== side || p.off || scIsGk(p) || i === pi) return; const d = hyp(p.x - c.x, p.y - c.y); if (d < bd) { bd = d; b = i; } }); return bd < 10 ? b : -1; }
// the shape: where p stands by their spot, by which side has the ball and where it is
const SC_PUSH = { keeper: 0, defender: 12, midfielder: 15, forward: 14 };
const SC_SHIFT = { keeper: 0, defender: .55, midfielder: .62, forward: .5 };
const SC_ULIM = { keeper: [0, 20], defender: [6, 70], midfielder: [12, 86], forward: [24, 93] };
function scForm(p) {
  const s = p.side, B = L.ball, F = SC_FORM[G.teams[s].form][p.k], att = G.poss === s, bu = scUp(s, B.x), bv = B.y * scDir(s), role = p.role;
  // (the tactic: where the line sits without the ball, how many push on with it, and a counter's forwards staying up)
  const T = scTac(s);
  let u = F[2] + (att ? (SC_PUSH[role] + (F[4] || 0)) * (role === 'defender' ? T.push : 1) : T.line + (role === 'forward' ? T.hold : 0)) + (bu - SC_RULES.len / 2) * SC_SHIFT[role];
  if (!att && role === 'defender') u = Math.min(u, Math.max(8, bu - 5));
  if (att && role !== 'defender') u = Math.min(u, L.line[s] - .8);
  // (a counter's forwards wait on the last defender's shoulder, onside, for the ball to be won)
  if (!att && role === 'forward' && T.hold) u = Math.min(u, L.line[s] - 1);
  u = clamp(u, SC_ULIM[role][0], SC_ULIM[role][1]);
  const v = clamp(F[3] * (att ? 1.18 : .82 * T.narrow) + bv * (role === 'defender' ? .32 : .28) + Math.sin(L.t * .7 + p.k * 1.7) * .8, -SC_RULES.wid / 2 + 1.5, SC_RULES.wid / 2 - 1.5);
  return scAt(s, u, v);
}
// who marks whom: each defending outfield player takes the attacker nearest their place in the shape (not the carrier,
// who is the presser's), within twelve yards of it
function scMarks() {
  L.mark = L.pl.map(() => -1);
  const h = scHand(); if (h < 0) return;
  const att = L.pl[h].side, d = 1 - att, taken = {};
  L.pl.forEach((p, i) => {
    if (p.side !== d || p.off || scIsGk(p)) return;
    const [fx, fy] = scForm(p); let b = -1, bd = 12;
    L.pl.forEach((a, j) => { if (a.side !== att || a.off || scIsGk(a) || j === h || taken[j]) return; const dd = hyp(a.x - fx, a.y - fy); if (dd < bd) { bd = dd; b = j; } });
    if (b >= 0) { L.mark[i] = b; taken[b] = 1; }
  });
}
// runs beyond the line: with a teammate on the ball in the middle of the pitch, a forward (or a wide midfielder) now and
// then runs into the space behind the last defender, for a through ball (L.runs: { x, y, t })
function scRuns() {
  const h = scHand(); if (h < 0) return;
  const c = L.pl[h], s = c.side, cu = scUp(s, c.x);
  for (const k in L.runs) if (L.runs[k].t <= L.t) delete L.runs[k];
  if (cu < 30 || cu > 85 || G.skill[s] === 0) return;
  L.pl.forEach((p, i) => {
    if (p.side !== s || p.off || i === h || L.runs[i] || (p.role !== 'forward' && !(p.role === 'midfielder' && Math.abs(SC_FORM[G.teams[s].form][p.k][3]) > 15))) return;
    if (R() > (p.role === 'forward' ? .22 : .08)) return;
    const pu = scUp(s, p.x), pv = p.y * scDir(s);
    if (pu < L.line[s] - 12) return;
    const [x, y] = scAt(s, Math.min(L.line[s] + 12 + R() * 8, SC_RULES.len - 8), clamp(pv * .7, -22, 22));
    L.runs[i] = { x, y, t: L.t + 1.8 + R(), t0: L.t };
  });
}

/* ---------- tackles ---------- */
function scTackles() {
  const h = scHand(); if (h < 0) return;
  const c = L.pl[h]; if (scIsGk(c) && scInBox(c.side, c)) return;
  for (let i = 0; i < L.pl.length; i++) {
    const d = L.pl[i];
    if (d.side === c.side || d.off || scIsGk(d) || d.cd > 0 || d.stun > 0 || scYoursNow(i)) continue;
    const dx = c.x - d.x, dy = c.y - d.y, dist = hyp(dx, dy); if (dist > SC_TACKLE.slideAt) continue;
    const cv = hyp(c.vx, c.vy) || 1, behind = (dx * c.vx + dy * c.vy) / (dist * cv) > .55 && cv > 3;
    // (out of reach, a slide or nothing: the choice is made a few times a second, not every step)
    if (dist > SC_TACKLE.reach) { if (!scSlideWant(d, c, dist, behind)) { d.cd = .3; continue; } return scTackle(i, h, 'slide', dist, behind); }
    return scTackle(i, h, scSlideWant(d, c, dist, behind) ? 'slide' : 'stand', dist, behind);
  }
}
// a tackle: won (to the tackler, or loose), missed, or a foul (scFoulCall)
function scTackle(di, ci, kind, dist, behind) {
  const d = L.pl[di], c = L.pl[ci], tired = 1 - d.sta;
  d.cd = SC_TACKLE.cd + R() * .5;
  // (powers: the tackler's side's tk, the carrier's guard; a guard of -1 or less and no tackle takes it)
  const gd = scFxP(c, 'guard'), pw = gd <= -1 ? 0 : clamp((kind === 'slide' ? SC_TACKLE.slide - (dist - SC_TACKLE.reach) * .12 : SC_TACKLE.stand) + (d.r.tackle - c.r.touch) * SC_TACKLE.k - (behind ? .08 : 0) + scFxP(d, 'tk') + gd, gd < 0 ? .01 : .06, .82);
  // (in their own box a defender goes in with care: fewer fouls there, so penalties are rare)
  const pf = clamp((kind === 'slide' ? SC_FOULS.slide : SC_FOULS.stand) + (behind ? SC_FOULS.behind : 0) + tired * SC_FOULS.tired - (d.r.tackle - 6) * .008, .01, .6) * (scInBox(d.side, c) ? SC_FOULS.box : 1) * scFxP(d, 'foul');
  // (a slide on ice goes further than meant, and is more often a foul: 15-ground.js)
  const ice = kind === 'slide' && !!G.ground && scOnIce(d.x, d.y), go = ice ? SC_GND.slideGo : 1; if (ice) G.ground.tally.iceSlides++;
  if (kind === 'slide') { d.act = 'slide'; d.actT = .7; d.stun = .6; d.vx = (d.vx * .5 + (c.x - d.x) * 2) * go; d.vy = (d.vy * .5 + (c.y - d.y) * 2) * go; } else { d.act = 'tackle'; d.actT = .3; }
  const won = R() < pw;
  // (a slide that wins the ball cleanly isn't a foul, unless it came from behind; a miss can still take them down)
  if (R() < (won ? (behind ? pf * .5 : pf * .15) : pf) * (ice ? SC_GND.slideFoul : 1)) { if (ice) G.ground.tally.iceFouls++; return scFoulCall(di, ci, kind === 'slide' ? (behind ? 'behind' : 'slide') : behind ? 'behind' : 'slide', behind); }
  if (!won) { scEv('tacklemiss', d.n, c.n); return; }
  G.stat[d.side][d.ri].tk++; scEv('tackle', d.n, c.n); scSongEv(d.side, 'tackle');
  c.stun = .35 * (1 - scGxN(c, 'knock'));
  if (kind === 'stand' && R() < .55) return scGain(di, 'tackle');
  scLoose(c.x, c.y, R() * Math.PI * 2, 3 + R() * 5, ci, d.side);
}
// a foul by player di on ci (k: one of SC_FOUL): the rules give the free kick or the penalty, and the card
function scFoulCall(di, ci, k, behind) {
  const d = L.pl[di], c = L.pl[ci], at = { x: clamp(c.x, 0, SC_RULES.len), y: clamp(c.y, -SC_RULES.wid / 2, SC_RULES.wid / 2) };
  // the card: a bad one is a yellow, a very bad one (from behind, the last man) now and then a straight red
  const last = scUp(d.side, d.x) < 40 && scOn(d.side).filter(p => !scIsGk(p) && scUp(d.side, p.x) < scUp(d.side, d.x) - 1).length === 0;
  const pr = SC_FOULS.red * (behind ? 2 : 1) * (last ? 2.5 : 1), py = SC_FOULS.yellow + (behind ? SC_FOULS.yBehind : 0) + (last ? .2 : 0);
  const roll = R(), card = roll < pr ? 'r' : roll < pr + py ? 'y' : null;
  const r = scFoul({ side: d.side, ri: d.ri, at, k, card });
  if (!r.ok) return;
  // (a red card that leaves the side too short to go on ends the match there: no whistle for a restart that isn't coming)
  if (G.over) { G.fouls[d.side]++; G.stat[d.side][d.ri].fo++; G.stat[d.side][d.ri].rc++; G.cards.r[d.side]++; if (r.card && r.card.second) G.cards.y2[d.side]++; scSendOff(di); GD.msg = `${d.n} is sent off, and ${G.teams[d.side].name} are down to ${G.on[d.side]}: too few to go on.`; GD.big = { k: 'red' }; scEndMatch(); return; }
  G.fouls[d.side]++; G.stat[d.side][d.ri].fo++; c.stun = .6; c.act = 'down'; c.actT = .6;
  scEv('foul', d.n, k);
  if (r.card) { const rc = r.card.card === 'r'; G.stat[d.side][d.ri][rc ? 'rc' : 'yc']++; G.cards[rc ? 'r' : 'y'][d.side]++; if (rc && r.card.second) G.cards.y2[d.side]++; scEv(rc ? 'red' : 'yellow', d.n, r.card.second ? 'second' : ''); if (rc) scSendOff(di); }
  const red = r.card && r.card.card === 'r';
  scWhistle(`${r.pen ? `Penalty! ${d.n} brings down ${c.n} in the box.` : `Foul by ${d.n} on ${c.n}: ${SC_FOUL[k]}. A free kick.`}${red ? ` ${r.card.second ? 'A second yellow, and' : 'A straight red:'} ${d.n} is off.` : r.card ? ` A yellow card for ${d.n}.` : ''}`, red ? 'red' : r.pen ? 'penalty' : 'foul');
}
// a player sent off leaves the pitch for good
function scSendOff(i) { const p = L.pl[i]; p.off = true; p.x = SC_RULES.len / 2; p.y = -SC_RULES.wid / 2 - 4; p.vx = p.vy = 0; scFxNow(); }

/* ---------- the ball ---------- */
// how fast a rolling ball slows, yards a second each second: some always, more the faster it goes (snow is slow)
const scDrag = v => 3.6 + v * .07;
function scLoose(x, y, a, v, skip, side) {
  Object.assign(L.ball, { st: 'free', h: -1, x, y, z: 0, vx: Math.cos(a) * v, vy: Math.sin(a) * v, vz: 0, k: 'loose', from: -1, to: -1, go: 0, tried: [], shot: null, skip: skip == null ? -1 : skip, head: [] });
  if (side != null) L.last = side;
  L.carry = null; scMoveEnd();
}
function scMoveEnd() { L.move = { side: G.poss, n: 0, sw: 0 }; }
function scBall(dt) {
  const B = L.ball;
  // (a keeper holds it in their hands, at their body; anyone else has it a stride ahead)
  if (B.st === 'feet') { const p = L.pl[B.h], held = scIsGk(p) && scInBox(p.side, p); B.x = p.x + (held ? 0 : p.fx * .8); B.y = p.y + (held ? 0 : p.fy * .8); B.z = 0; B.vx = p.vx; B.vy = p.vy; return scBallOut(); }
  if (B.st !== 'free') return;
  const sp = hyp(B.vx, B.vy), n = Math.max(1, Math.ceil(sp * dt / .5)), h = dt / n;
  for (let k = 0; k < n; k++) {
    B.x += B.vx * h; B.y += B.vy * h; B.go += hyp(B.vx, B.vy) * h;
    if (B.k === 'shot') { if (scShotFly(h)) return; continue; }
    if (B.z > 0 || B.vz > 0) {
      B.z += B.vz * h; B.vz -= SC_GRAV * h;
      if (B.z <= 0) { B.z = 0; if (Math.abs(B.vz) > 2.5) B.vz = -B.vz * .35; else B.vz = 0; B.vx *= .7; B.vy *= .7; }
    } else { const v = hyp(B.vx, B.vy), nv = G.ground ? scGndRoll2(B.x, B.y, v, h) : Math.max(0, v - scDrag(v) * h); if (v > 1e-6) { B.vx *= nv / v; B.vy *= nv / v; } }
    // (a pass that has all but stopped is anybody's ball)
    if (B.k === 'pass' && B.z <= 0 && B.vz === 0 && hyp(B.vx, B.vy) < 3) { B.k = 'loose'; B.to = -1; B.tried = []; }
    if (scBallOut()) return;
    if (scPickup()) return;
  }
}
// over a line: the rules say what follows (a throw-in, a goal kick, a corner, or a goal between the posts)
function scBallOut() {
  const B = L.ball;
  if (B.x > 0 && B.x < SC_RULES.len && Math.abs(B.y) < SC_RULES.wid / 2) return false;
  const r = scOut({ x: B.x, y: B.y, last: L.last, high: B.z > SC_BAR });
  if (!r.ok) return false;
  if (r.goal) { G.og[1 - r.side]++; return scGoalNow(r, null), true; }
  if (r.restart.k === 'corner') G.corners[r.restart.side]++;
  scEv('out', r.restart.k, r.restart.side);
  scWhistle(`${SC_RESTART[r.restart.k][0].toUpperCase()}${SC_RESTART[r.restart.k].slice(1)} to ${G.teams[r.restart.side].name}.`, r.restart.k);
  return true;
}
// who, if anyone, takes a free ball this step
function scPickup() {
  const B = L.ball, no = B.go < 2 ? B.skip : -1, sp = hyp(B.vx, B.vy);
  if (B.z > 2.9) return false;
  // a keeper in their box takes what comes to them: a ball at their feet, or one in the air they claim
  for (const s of [0, 1]) {
    const gi = scGk(s), g = L.pl[gi]; if (g.off || gi === no || !scInBox(s, B)) continue;
    const d = hyp(g.x - B.x, g.y - B.y); if (d > (B.z > .3 ? 1.8 : 1.4)) continue;
    if (B.k !== 'loose' && B.from >= 0 && L.pl[B.from].side === s && B.to !== gi) continue;
    // (a corner to the far post asks the keeper to come for it: a short keeper reaches less; the near post is crowded)
    const reach = B.sp === 'far' ? g.siz * SC_CORNER.far : B.sp === 'near' ? SC_CORNER.near : 1;
    if (B.z > .3 && R() > clamp((.5 + g.r.keep * .035) * reach, .2, .95)) { if (!B.tried.includes(gi)) { B.tried.push(gi); scEv('punch', g.n); scLoose(B.x, B.y, Math.atan2(-B.y, (SC_RULES.len / 2 - B.x)) + (R() - .5) * 1.2, 9 + R() * 6, gi, s); } return true; }
    scEv('claim', g.n); scGain(gi, 'claim'); return true;
  }
  // at head height: a header
  if (B.z > 1.1) return scHeaders();
  const near = [];
  for (let i = 0; i < L.pl.length; i++) {
    const p = L.pl[i]; if (p.off || scIsGk(p) || p.stun > 0 || i === no) continue;
    const d = hyp(p.x - B.x, p.y - B.y); if (d < (i === B.to ? 1.4 : SC_REACH)) near.push([i, d]);
  }
  if (!near.length) return false;
  if (B.k === 'pass') {
    const from = L.pl[B.from];
    for (const [i] of near) {
      const p = L.pl[i];
      if (p.side === from.side) { if (i === B.from && B.go < 3) continue; return scReceive(i); }
      if (B.tried.includes(i)) continue;
      B.tried.push(i);
      if (R() < clamp(.12 + scFormEdge(p.side) * SC_FORM_EDGE.cut + p.r.tackle * .02 + p.r.vision * .015 - (sp - 14) * .012 + SC_FXS[p.side].cut + SC_FXS[from.side].safe, .04, .72)) {
        G.stat[p.side][p.ri].int++; scEv('cut', p.n, from.n);
        if (R() < .6) return scGain(i, 'cut');
        scLoose(B.x, B.y, Math.atan2(B.vy, B.vx) + (R() - .5) * 2, sp * .4, i, p.side); return true;
      }
    }
    return false;
  }
  const sides = new Set(near.map(([i]) => L.pl[i].side));
  let win = near.sort((a, b) => a[1] - b[1])[0][0];
  if (sides.size > 1) { const w = {}; for (const [i, d] of near) { const p = L.pl[i]; w[i] = (p.r.touch + 4) * p.siz * (1.4 - d); } win = +wpick(w); scEv('contest', L.pl[win].n); }
  return scReceive(win, true);
}
// a ball at head height: whoever is under it heads it (head and size), once each
function scHeaders() {
  const B = L.ball, near = [];
  L.pl.forEach((p, i) => { if (p.off || scIsGk(p) || p.stun > 0 || B.head.includes(i)) return; const d = hyp(p.x - B.x, p.y - B.y); if (d < 1.3) near.push([i, d]); });
  if (!near.length) return false;
  for (const [i] of near) B.head.push(i);
  const w = {}; for (const [i, d] of near) { const p = L.pl[i]; w[i] = (p.r.head + 3) * p.siz * (1.5 - d) * scFxP(p, 'head'); }
  const win = +wpick(w), p = L.pl[win], s = p.side;
  // (a shove in the challenge, now and then: a foul on whoever was going for it)
  const rival = near.find(([j]) => L.pl[j].side !== s);
  if (rival && R() < SC_FOULS.shove) return scFoulCall(win, rival[0], 'shove', false), true;
  const crossing = B.from >= 0 && L.pl[B.from].side === s && B.cross, dist = hyp(scGoalX(s) - p.x, p.y);
  if (crossing && dist < 16 + scFxP(p, 'reach')) { scShoot(win, 'head'); return true; }
  if (scUp(s, p.x) < 40 || (B.from >= 0 && L.pl[B.from].side !== s)) {
    // a clearance: up and away from their own goal
    const a = Math.atan2(-p.y * .3, scDir(s) * 1) + (R() - .5) * 1.4; L.last = s;
    // (judged for offside as a pass is: the teammate nearest where it comes down)
    const T = 2 * 5 / SC_GRAV, lx = B.x + Math.cos(a) * 15 * T, ly = B.y + Math.sin(a) * 15 * T;
    if (!scLongJudged(win, lx, ly)) return true;
    Object.assign(B, { st: 'free', h: -1, vx: Math.cos(a) * 15, vy: Math.sin(a) * 15, vz: 5, k: 'loose', from: win, to: -1, go: 0, tried: [], shot: null, skip: win });
    scEv('header', p.n, 'clear'); scMoveEnd(); return true;
  }
  scEv('header', p.n, 'down'); return scReceive(win);
}
// the odds of a poor first touch for p, a ball at sp yards a second and z high, the nearest opponent nd away
const scBadTouch = (p, sp, z, nd, loose) => clamp(SC_TOUCH.bad - (p.r.touch - 6) * SC_TOUCH.k + Math.max(0, sp - 16) * SC_TOUCH.fast + (z > .4 ? SC_TOUCH.high : 0) + (nd < 2.5 ? SC_TOUCH.press : 0) - (loose ? .04 : 0) + scFxP(p, 'touch') - scGxN(p, 'touch'), .02, .5) * (scGrease(p.side) ? 0 : 1);
// player i receives the ball: their first touch settles it, or a poor one knocks it loose
function scReceive(i, loose) {
  const B = L.ball, p = L.pl[i], sp = hyp(B.vx, B.vy), [, nd] = scNearest(p.x, p.y, scOn(1 - p.side));
  const bad = scBadTouch(p, sp, B.z, nd, loose);
  const pass = B.k === 'pass' && B.from >= 0 && L.pl[B.from].side === p.side ? B.from : -1;
  if (G.yard && G.yard.cur && G.yard.cur.k === 'touch' && i === SC_YARD.me) scYardResult(R() >= bad, 'the first touch');
  if (R() < bad) { scEv('touch', p.n); L.last = p.side; Object.assign(B, { st: 'free', h: -1, z: 0, vz: 0, vx: B.vx * .3 + (R() - .5) * 8, vy: B.vy * .3 + (R() - .5) * 8, k: 'loose', from: -1, to: -1, go: 0, tried: [], skip: i, head: [] }); if (pass >= 0) scPassDone(pass, i); return true; }
  if (pass >= 0) scPassDone(pass, i);
  return scGain(i, pass >= 0 ? 'pass' : 'loose');
}
// a pass from a reached teammate b: the move grows, and a switch of play is counted
function scPassDone(a, b) {
  const p = L.pl[a], q = L.pl[b];
  if (G.yard && G.yard.cur && G.yard.cur.k === 'pass' && b === SC_YARD.mate) scYardResult(true, 'found the teammate');
  G.stat[p.side][p.ri].pa++; G.passes[p.side]++;
  if (L.move.side !== p.side) L.move = { side: p.side, n: 0, sw: 0 };
  L.move.n++; if (p.y * q.y < 0 && Math.abs(p.y - q.y) > 22) L.move.sw++;
  // (flow for every pass, more in a move of three and more; the song when a move reaches three: 13-powers.js)
  if (G.powers) { scFlowAdd(p.side, SC_FLOW.pass + (L.move.n >= 3 ? SC_FLOW.move : 0)); if (L.move.n === 3) scSongEv(p.side, 'move'); }
  L.lastPass = { side: p.side, ri: p.ri, t: L.t };
}
// player i has the ball
function scGain(i, how) {
  const p = L.pl[i], B = L.ball;
  Object.assign(B, { st: 'feet', h: i, z: 0, vz: 0, k: '', from: -1, to: -1, go: 0, tried: [], shot: null, skip: -1, head: [] });
  L.carry = null; L.got = L.t; L.think = .1 + R() * .15; L.last = p.side;
  if (G.yard && G.yard.cur && G.yard.cur.st === 'go' && p.side === 1) scYardResult(false, 'the keeper has it');
  if (p.side !== G.poss) { G.poss = p.side; scMoveEnd(); L.lastPass = null; L.regain = L.t; scEv('change', how, p.n); if (G.tac && scTac(p.side).long) { scCounterRuns(p.side); if (!scIsGk(p)) { L.think = .03; L.counterNow = p.side; } } }
  if (how !== 'pass' && how !== 'loose' && how !== 'restart') L.move = { side: p.side, n: 0, sw: 0 };
  return true;
}

/* ---------- passing ---------- */
// player h plays the ball to teammate j: kind 'feet' (to where they're going), 'through' (into the space at (tx, ty)
// for them to run onto) or 'air' (lofted to (tx, ty): a long ball, a switch, a cross with cross set). The rules judge
// offside at the pass, and a pass takes the restart that's waiting. Returns false when the play has stopped.
function scPassTo(h, j, kind, tx, ty, o) {
  const p = L.pl[h], q = L.pl[j], O = o || {}, s = p.side;
  const r = scPass({ side: s, ball: { x: L.ball.x, y: L.ball.y }, to: { x: q.x, y: q.y }, opp: scOn(1 - s).map(d => ({ x: d.x, y: d.y })) });
  if (!r.ok) return true;
  if (r.took) G.taken[r.took]++;
  G.stat[s][p.ri].pt++; G.passTry[s]++;
  if (kind !== 'feet' || hyp(q.x - p.x, q.y - p.y) >= 28) G.longP[s]++;
  if (r.offside) { G.offs[s]++; scEv('offside', q.n); scWhistle(`Offside: ${q.n} was beyond the last defender.`, 'offside'); return false; }
  if (kind === 'feet') { tx = q.x; ty = q.y; for (let k = 0; k < 3; k++) { const d0 = hyp(tx - p.x, ty - p.y), T = d0 / ((scPassV(d0) + SC_PASS.arrive) / 2); tx = q.x + q.vx * T; ty = q.y + q.vy * T; } }
  const d = hyp(tx - L.ball.x, ty - L.ball.y) || 1, tired = 1 - p.sta, err = (.045 - p.r.pass * .0028 + d * .0007 + tired * .03 + scPressK(p) * SC_PRESS.pass + (O.err || 0)) * gauss();
  const a = Math.atan2(ty - L.ball.y, tx - L.ball.x) + err, B = L.ball;
  if (kind === 'air') {
    const T = clamp(.55 + d / 26, .7, 2.5) * (O.flat || 1), hv = d * (1 + gauss() * .05) / T;
    Object.assign(B, { st: 'free', h: -1, vx: Math.cos(a) * hv, vy: Math.sin(a) * hv, z: .2, vz: SC_GRAV * T / 2, k: 'pass', from: h, to: j, tx, ty, go: 0, tried: [], shot: null, skip: h, head: [], cross: !!O.cross, sp: O.sp || '' });
  } else {
    // (in snow a Knight and up, and you, hit it harder for the drifts in its way: 15-ground.js)
    const V = (G.ground ? scGndPassV(h, d, tx, ty) : scPassV(d)) * (kind === 'through' ? 1.05 : 1);
    Object.assign(B, { st: 'free', h: -1, vx: Math.cos(a) * V, vy: Math.sin(a) * V, z: 0, vz: 0, k: 'pass', from: h, to: j, tx, ty, go: 0, tried: [], shot: null, skip: h, head: [], cross: false });
  }
  L.last = s; p.act = 'pass'; p.actT = .2; L.carry = null;
  if (kind === 'through') G.through[s]++;
  if (O.cross) G.crosses[s]++;
  scEv(kind === 'through' ? 'through' : O.cross ? 'cross' : 'pass', p.n, q.n);
  return true;
}
// a ground pass's pace for d yards: enough to get there with about SC_PASS.arrive yards a second left on it
const SC_PASS = { arrive: 8, drag: 4.6, max: 28 };
const scPassV = d => Math.min(SC_PASS.max, Math.sqrt(SC_PASS.arrive * SC_PASS.arrive + 2 * SC_PASS.drag * d));
/* a ball played long by player h to come down at (tx, ty), with nobody in particular in mind (a punt, a clearance, a
   headed clearance), goes through the rules as a pass does: to the teammate nearest where it comes down, judged for
   offside at the kick (and taking a goal kick that waits). False: offside, and the play has stopped */
function scLongJudged(h, tx, ty) {
  const p = L.pl[h], s = p.side; let q = null, qd = 1e9;
  for (const o of L.pl) { if (o.side !== s || o.off || o === p || scIsGk(o)) continue; const d = hyp(o.x - tx, o.y - ty); if (d < qd) { qd = d; q = o; } }
  if (!q) return true;
  const r = scPass({ side: s, ball: { x: L.ball.x, y: L.ball.y }, to: { x: q.x, y: q.y }, opp: scOn(1 - s).map(d => ({ x: d.x, y: d.y })) });
  if (!r.ok) return true;
  if (r.took) G.taken[r.took]++;
  if (r.offside) { G.offs[s]++; scEv('offside', q.n); scWhistle(`Offside: ${q.n} was beyond the last defender when it was played.`, 'offside'); return false; }
  return true;
}
// a long ball forward with nobody in mind: a clearance, or a keeper's punt, to (tx, ty)
function scBoot(h, tx, ty, why) {
  if (!scLongJudged(h, tx, ty)) return false;
  const p = L.pl[h], d = hyp(tx - L.ball.x, ty - L.ball.y) || 1, T = clamp(.8 + d / 28, 1, 2.6), a = Math.atan2(ty - L.ball.y, tx - L.ball.x) + gauss() * .12, hv = d / T;
  Object.assign(L.ball, { st: 'free', h: -1, vx: Math.cos(a) * hv, vy: Math.sin(a) * hv, z: .2, vz: SC_GRAV * T / 2, k: 'loose', from: h, to: -1, tx, ty, go: 0, tried: [], shot: null, skip: h, head: [], cross: false });
  L.last = p.side; p.act = 'pass'; p.actT = .2; L.carry = null; scMoveEnd();
  scEv('boot', p.n, why || '');
}

/* ---------- the shot ---------- */
/* what a shot of this kind ('shot', 'volley', 'head', 'fk', 'pen') by p from (x, y) is up against: { ok (in front of
   the goal line), dist, ang (0 dead on), onT (on target), q (on target, it beats the keeper), set (how set the keeper
   is, 0 to 1), block (the first defender in its lane: [index, yards along] or null), blockP } */
// (keepAt: the keeping a side's keeper usually has, the best of its eleven; above it a keeper saves more)
// (fkOnT, fkQ: a free kick struck at goal, the ball still and the wall to clear)
const SC_SHOT = { fkOnT: .08, fkQ: .09, keepAt: 8.5, onT: .5, onTd: .011, onTa: .2, onTk: .022, move: .09, volley: -.1, head: -.08, q: .43, qd: .011, qk: .02, keep: .024, unset: .4, sw: .15, swMax: .45, qVolley: .07, qHead: .02, block: .26, blockK: .02 };
function scShotOdds(p, kind, x, y) {
  const s = p.side, gx = scGoalX(s), dir = scDir(s), dx = (gx - x) * dir, dist = hyp(dx, y), ang = Math.atan2(Math.abs(y), Math.max(.01, dx));
  if (dx < .5) return { ok: false, dist, ang, onT: 0, q: 0, set: 1, block: null, blockP: 0 };
  const g = L.pl[scGk(1 - s)], tired = clamp(1 - p.sta / .7, 0, 1), sh = p.r.shoot, mv = L.move.side === s ? L.move : { n: 0, sw: 0 };
  if (kind === 'pen') return { ok: true, dist, ang, onT: clamp(.86 + (sh - 6) * .012, .6, .97), q: clamp(.8 + (sh - 6) * .015 - (g.r.keep - 6) * .02, .5, .95), set: 1, block: null, blockP: 0 };
  // the keeper: where they are against where they should be, and less set the more the move switched sides
  const set = g.off ? 0 : clamp(scSet(g, x, y) - Math.min(SC_SHOT.swMax, mv.sw * SC_SHOT.sw), 0, 1) * SC_FXS[s].blind;
  let block = null, blockP = 0;
  if (kind !== 'fk') for (let i = 0; i < L.pl.length; i++) {
    const d = L.pl[i]; if (d.side === s || d.off || scIsGk(d) || d.stun > 0) continue;
    const ax = gx - x, ay = -y, len = hyp(ax, ay) || 1, t = ((d.x - x) * ax + (d.y - y) * ay) / (len * len); if (t < .04 || t > .92) continue;
    if (Math.abs((d.x - x) * ay - (d.y - y) * ax) / len < .9 && (!block || t * len < block[1])) { const bk = scFxP(d, 'block'); block = [i, t * len]; blockP = clamp(SC_SHOT.block + d.r.tackle * SC_SHOT.blockK - (kind === 'volley' ? .06 : 0) + bk, .08, bk > 0 ? .97 : .65); }
  }
  const onT = clamp(SC_SHOT.onT - scPressK(p) * SC_PRESS.shot - dist * SC_SHOT.onTd - ang * SC_SHOT.onTa + (sh - 6) * SC_SHOT.onTk + (mv.n >= 3 ? SC_SHOT.move : 0) + (kind === 'volley' ? SC_SHOT.volley : kind === 'head' ? SC_SHOT.head + (p.r.head - 6) * .02 : 0) - tired * .06 + (kind === 'fk' ? SC_SHOT.fkOnT : 0) + scFxP(p, 'aim') - SC_FXS[1 - s].wild, .06, .92);
  const q = clamp(SC_SHOT.q + scFormEdge(s) * SC_FORM_EDGE.q - dist * SC_SHOT.qd + (sh - 6) * SC_SHOT.qk - (g.r.keep - SC_SHOT.keepAt) * SC_SHOT.keep + (1 - set) * SC_SHOT.unset + (kind === 'volley' ? SC_SHOT.qVolley : kind === 'head' ? SC_SHOT.qHead : 0) + (kind === 'fk' ? SC_SHOT.fkQ : 0) + scFxP(p, 'shot') - SC_FXS[1 - s].save - (g.off ? 0 : scGxN(g, 'hands') * SC_KIT.handsQ), .03, .95) * (SC_FXS[1 - s].wall > 0 && kind !== 'fk' ? .02 : 1);
  return { ok: true, dist, ang, onT, q, set, block, blockP };
}
// a shot's worth to the CPU: on target and past the keeper, less what a block takes off
const scShotEv = O => O.ok ? (1 - (O.block ? O.blockP : 0)) * O.onT * O.q : 0;
// the strike: settled now (blocked, wide, over, saved and held, pushed wide, saved and loose, or in); the flight shows it
/* o (by hand and the penalty): { aim: -1 | 0 | 1 (a post or the middle, in the kicker's frame), pow (0 to 1: power
   against accuracy), res (a penalty settled by SC_PEN: 'goal', 'save' or 'miss') } */
// the odds a keeper g holds a save of a shot of this kind (keeper's mittens: 14-kit.js)
const scHold = (g, kind) => clamp(.42 + (g.r.keep - SC_SHOT.keepAt) * .04 - (kind === 'pen' ? .25 : 0) + scGxN(g, 'hands'), .1, .85 + scGxN(g, 'hands'));
function scShoot(i, kind, o) {
  const p = L.pl[i], s = p.side, O = scShotOdds(p, kind, p.x, p.y), gx = scGoalX(s), dir = scDir(s), g = L.pl[scGk(1 - s)], H = o || {};
  // (no shot from on or behind the goal line: it's knocked back across instead)
  if (!O.ok) return scLoose(p.x, p.y, Math.atan2(-p.y, -dir * 6), 8, i, s);
  // by hand: the corner against where the keeper stands (the far post open, the near one shut), and power against accuracy
  if (H.aim != null && O.ok && kind !== 'pen') {
    const ay = H.aim * dir * 2.9, open = clamp(Math.abs(ay - g.y) / SC_RULES.goal, 0, 1), pw = H.pow == null ? .6 : H.pow;
    O.q = clamp(O.q * (.55 + open * .95) + (pw - .6) * .2, .02, .96); O.onT = clamp(O.onT - (H.aim ? .05 : 0) - (pw - .6) * .3, .05, .95);
  }
  let res;
  const hold = scHold(g, kind), saved = () => R() < hold ? 'hold' : R() < .45 ? 'parry' : 'reb';
  if (H.res) res = H.res === 'goal' ? 'goal' : H.res === 'save' ? saved() : R() < .5 ? 'wide' : 'over';
  else if (O.block && R() < O.blockP) res = 'block';
  else if (R() > O.onT) res = R() < .6 ? 'wide' : 'over';
  else if (R() < O.q || g.off) res = 'goal';
  else res = saved();
  const side = H.aim ? H.aim * dir : R() < .5 ? -1 : 1, aimY = H.aim != null ? H.aim * dir * 2.9 + (H.aim ? 0 : (R() - .5) * 1.4) : null;
  const ty = res === 'wide' ? side * (SC_RULES.goal / 2 + .6 + R() * 3) : res === 'goal' ? (aimY != null ? aimY : clamp(-g.y * .5 + side * (1.5 + R() * 2), -3.6, 3.6)) : clamp((aimY != null ? aimY : g.y) + (R() - .5) * 1.2, -3.6, 3.6);
  const d = hyp(gx - p.x, ty - p.y) || 1, V = SC_V.shot + p.r.shoot * SC_V.shotK, T = d / V;
  Object.assign(L.ball, { st: 'free', h: -1, x: p.x + (gx - p.x) / d * .5, y: p.y + (ty - p.y) / d * .5, vx: (gx - p.x) / d * V, vy: (ty - p.y) / d * V, z: kind === 'head' ? 1.8 : .1,
    vz: res === 'over' ? (SC_BAR + 1 + R() * 2) / T + SC_GRAV * T / 2 : kind === 'head' ? -.5 : SC_GRAV * T / 2 * .7, k: 'shot', from: i, to: -1, go: 0, tried: [], skip: i, head: [],
    shot: { i, side: s, kind, res, gx, dir, by: O.block ? O.block[0] : -1, blockD: O.block ? O.block[1] : 0, dist: Math.round(O.dist * 10) / 10, q: Math.round(O.q * 100) / 100, onT: Math.round(O.onT * 100) / 100, set: Math.round(O.set * 100) / 100, move: L.move.side === s ? L.move.n : 0, pass: L.lastPass && L.lastPass.side === s && L.t - L.lastPass.t < 6 ? L.lastPass.ri : -1 } });
  L.last = s; p.act = 'shoot'; p.actT = .3; L.carry = null; scSpShot(s);
  G.shots[s]++; G.stat[s][p.ri].sh++; if (kind === 'head') G.headers[s]++;
  scEv('shot', p.n, kind);
}
// the shot in flight: blocked where it meets the blocker, saved at the keeper, in or out at the goal line
function scShotFly(h) {
  const B = L.ball, S = B.shot;
  if (S.res !== 'over') { B.z = Math.max(0, B.z + B.vz * h); B.vz -= SC_GRAV * h; if (B.z <= 0) B.vz = Math.abs(B.vz) * .3; } else { B.z += B.vz * h; B.vz -= SC_GRAV * h; }
  if (S.res === 'block' && B.go >= S.blockD) {
    const d = L.pl[S.by]; scEv('block', d.n, L.pl[S.i].n); G.blocks[d.side]++;
    scLoose(B.x, B.y, Math.atan2(-B.vy, -B.vx) + (R() - .5) * 2.4, 4 + R() * 8, S.by, d.side); return true;
  }
  const past = (B.x - S.gx) * S.dir;
  if ((S.res === 'hold' || S.res === 'parry' || S.res === 'reb') && past >= -1.2) return scSaved(S), true;
  // (anything that leaves the pitch some other way is out: the rules say what follows)
  if (past < 0) { if (B.x > 0 && B.x < SC_RULES.len && Math.abs(B.y) < SC_RULES.wid / 2) return false; L.last = S.side; B.k = 'loose'; B.shot = null; return scBallOut(); }
  if (S.res === 'goal') {
    const p = L.pl[S.i]; G.sot[S.side]++; G.stat[S.side][p.ri].sot++;
    // (the move it ended: its completed passes, kept on the goal's log line, phase 13's medal for a move of ten)
    const r = scGoal(S.side, { ri: p.ri, assist: S.pass >= 0 && S.pass !== p.ri ? S.pass : undefined, move: L.move && L.move.side === S.side ? L.move.n : 0 });
    if (r.ok) { G.stat[S.side][p.ri].g++; if (S.pass >= 0 && S.pass !== p.ri) G.stat[S.side][S.pass].a++; scGoalNow(r, S); }
    return true;
  }
  // wide or over: out over the goal line, off the shooter (a goal kick)
  L.last = S.side; B.k = 'loose'; B.shot = null;
  scEv(S.res, L.pl[S.i].n);
  return scBallOut();
}
function scSaved(S) {
  const B = L.ball, gi = scGk(1 - S.side), g = L.pl[gi], p = L.pl[S.i];
  G.sot[S.side]++; G.stat[S.side][p.ri].sot++; G.saves[1 - S.side]++; G.stat[g.side][g.ri].sv++; scSongEv(S.side, 'sot'); scSongEv(g.side, 'save');
  g.act = 'save'; g.actT = .4; B.shot = null; B.z = 0; B.vz = 0;
  if (G.yard) scYardResult(false, 'saved');
  if (S.res === 'hold') { scEv('save', g.n, p.n); return scGain(gi, 'save'); }
  if (S.res === 'parry') {
    // pushed round the post: out over the goal line off the keeper (a corner)
    scEv('parry', g.n, p.n); L.last = g.side;
    B.x = S.gx + S.dir * .2; B.y = (B.y < 0 ? -1 : 1) * (SC_RULES.goal / 2 + 1.5); B.k = 'loose';
    return scBallOut();
  }
  scEv('rebound', g.n, p.n);
  scLoose(g.x - S.dir * .6, g.y, (S.dir > 0 ? Math.PI : 0) + (R() - .5) * 2.2, 5 + R() * 7, gi, g.side);
}
