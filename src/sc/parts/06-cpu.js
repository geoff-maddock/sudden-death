/* The Hoarfrost Pitch: the CPU (issue #122, phase 1). A few times a second the player on the ball weighs what they
   could do, and picks by weight (so it isn't the same every time):
   - shoot: what the shot is worth from here (scShotOdds), against the look it's waiting for;
   - pass: to the teammate it helps most (how dangerous their place is, how far up the pitch it gets the ball), less
     the opponents near the line; a through ball into the space ahead of a runner; a long ball switching the play;
   - cross: from wide in the final third, into the box where its forwards are;
   - carry: up the pitch through the open side, toward the box, or to the byline when wide;
   - clear: in its own third with an opponent on them and nobody safe, a long ball up and away.
   The keeper with the ball rolls it to an open defender or kicks it long.
   The skills (G.skill, SC_SKILL): 0 Squire: plays to feet, shoots from anywhere, chases the ball with two and drifts out
   of shape; 1 Knight: plays through balls, keeps its shape and presses high when ahead; 2 Archmage: also switches play,
   picks its shots and saves its legs, jogging back into shape, until the last half hour (SC_CPU). */
const SC_SKILL = ['Squire', 'Knight', 'Archmage'];
const SC_CPU = [
  { at: .022, range: 40, noise: .5, through: false, switch: false, press: 'all', legs: 1, cross: .8, shootK: 34, slide: .3, boxSlide: 1, top: 5, sharp: .8, cover: 0, lane: 0, short: 0, aim: false },
  { at: .052, range: 30, noise: .22, through: true, switch: false, press: 'ahead', legs: 1, cross: 1, shootK: 40, slide: .22, boxSlide: .25, top: 3, sharp: 1, cover: 0, lane: 0, short: .6, aim: false },
  { at: .055, range: 30, noise: .1, through: true, switch: true, press: 'smart', legs: .82, cross: 1.15, shootK: 46, slide: .18, boxSlide: .15, top: 2, sharp: 2, cover: 2, lane: .6, short: .9, aim: true },
];
// the weights every skill shares: how many passes are weighed, how much each is worth, going forward
const SC_THINK = { base: .05, passK: 4, fwd: .004, carry: 1.3, touch: .5, wide: 1.6 };
const scCpu = s => SC_CPU[G.skill[s]] || SC_CPU[1];
// the minute the Archmage stops saving its legs
const SC_LEGS_AT = 60;
// the cap on a player's pace off the ball: an Archmage's side jogs back into shape until the last half hour
function scLegs(p, i) {
  const c = scCpu(p.side); if (c.legs >= 1) return 1;
  // (only going forward: without the ball every player runs back into shape)
  const late = scMinute() >= SC_LEGS_AT || scInEt(), B = L.ball, near = hyp(B.x - p.x, B.y - p.y) < 18;
  return late || near || G.poss !== p.side ? 1 : c.legs;
}
// does side close the carrier c down where c is now? (a Squire anywhere; a Knight in its own half, and anywhere when
// ahead; an Archmage in its own half, and high when behind or late)
// (the tactic's zone: a high press meets the carrier anywhere, sitting deep only near its own box, a counter in its own
// half; a Squire presses wherever its tactic says, and sends two)
function scPressOn(side, c) { return scUp(side, c.x) < scTac(side).zone; }
// does defender d go to ground for the ball? More from out of reach and from behind (the carrier getting away), less in
// their own box (a Knight's, much less an Archmage's), more near their goal (SC_CPU's slide)
function scSlideWant(d, c, dist, behind) {
  const C = scCpu(d.side);
  let p = C.slide * (dist > SC_TACKLE.reach ? 1 : .45) * (behind ? 1.3 : 1) * (scUp(d.side, c.x) < 30 ? 1.3 : 1);
  if (scInBox(d.side, c)) p *= C.boxSlide;
  return R() < p;
}
// the opponents near the line from (x, y) to (tx, ty): 0 clear, more for each one close to it
function scLaneRisk(side, x, y, tx, ty, air) {
  const ax = tx - x, ay = ty - y, len = hyp(ax, ay) || 1; let risk = 0;
  for (const d of L.pl) {
    if (d.side === side || d.off || d.stun > 0) continue;
    const t = ((d.x - x) * ax + (d.y - y) * ay) / (len * len); if (t < .06 || t > 1.02) continue;
    const off = Math.abs((d.x - x) * ay - (d.y - y) * ax) / len, w = air ? (t > .85 ? 1.6 : 0) : 2.4;
    if (off < w) risk += (w - off) * (air ? .12 : .16) * (scIsGk(d) ? .5 : 1);
  }
  return risk;
}
// how much a place is worth to side: its look at goal, and how far up the pitch it is
function scSpotVal(side, x, y) {
  const gx = scGoalX(side), d = hyp(gx - x, y), ang = Math.atan2(Math.abs(y), Math.max(.5, Math.abs(gx - x)));
  return Math.pow(Math.max(0, (34 - d) / 34), 1.6) * (1 - ang * .45) * .5 + scUp(side, x) / SC_RULES.len * .18;
}
// the room around a place: the nearest opponent's distance
const scRoom = (side, x, y) => scNearest(x, y, scOn(1 - side))[1];
function scThink(h) {
  const p = L.pl[h], s = p.side, C = scCpu(s);
  if (scIsGk(p)) return scKeeperThink(h);
  if (p.stun > 0) return;
  // (the offside line as it is now, for the passes it weighs)
  scLines();
  // (a short corner's receiver cuts it back along the ground to whoever is nearest the edge of the box)
  if (L.cutback && L.cutback.side === s && L.t - L.cutback.t < 3) {
    L.cutback = null; const gx = scGoalX(s), dir = scDir(s), tx = gx - dir * 14;
    const j = L.pl.reduce((b, q, k) => q.side === s && !q.off && k !== h && !scIsGk(q) && hyp(q.x - tx, q.y) < 12 && (b < 0 || hyp(q.x - tx, q.y) < hyp(L.pl[b].x - tx, L.pl[b].y)) ? k : b, -1);
    if (j >= 0) return scPassTo(h, j, 'feet');
  }
  // (a counter: the ball just won goes long at once, first time, when there's a forward to find)
  if (L.counterNow === s) { L.counterNow = null; if (scUp(s, p.x) < 70 && R() < scTac(s).first) return scCounterBall(h); }
  const up = scUp(s, p.x), gx = scGoalX(s), dir = scDir(s), dist = hyp(gx - p.x, p.y), nd = scRoom(s, p.x, p.y), held = L.t - L.got;
  // (a sharper skill leans harder toward its best option: each weight is raised to its power)
  const opts = [], add = (w, f) => { if (w > 0) opts.push([Math.pow(w * (1 + (R() - .5) * C.noise * 2), C.sharp), f]); };
  // the shot
  const O = scShotOdds(p, 'shot', p.x, p.y), ev = dist < C.range ? scShotEv(O) : 0;
  if (ev > 0) add(ev > C.at ? (ev - C.at * .5) * C.shootK + (dist < 14 ? 1.5 : 0) : 0, () => scShoot(h, L.lastPass && L.lastPass.side === s && L.t - L.got < .15 ? 'volley' : 'shot'));
  // the passes
  // (each pass is valued, and only the best few are weighed: a player doesn't dither between ten)
  const here = scSpotVal(s, p.x, p.y), pc = [], padd = (v, f) => pc.push([v, f]);
  // (the snow, read by skill: a ground pass weighed for the drifts, scGndPassV; more crosses in heavy snow: 15-ground.js)
  const GR = G.ground ? scGndRead(s) : null;
  L.pl.forEach((q, j) => {
    if (q.side !== s || q.off || j === h || q.stun > 0) return;
    const d = hyp(q.x - p.x, q.y - p.y); if (d < 4 || d > 45) return;
    const qu = scUp(s, q.x), onside = qu <= L.line[s] || qu <= up;
    if (scIsGk(q) && (up > 35 || nd > 6)) return;
    // to feet
    if (onside || G.skill[s] === 0) {
      const v = scSpotVal(s, q.x, q.y) - here + (qu - up) * SC_THINK.fwd * scTac(s).fwd + Math.min(scRoom(s, q.x, q.y), 8) * .012 - scLaneRisk(s, p.x, p.y, q.x, q.y) - (d > 30 ? .08 : 0) + (nd < 3 ? .06 : 0);
      padd(v, () => scPassTo(h, j, 'feet'));
    }
    // through, into the space ahead of a runner who is onside
    if (C.through && onside && (q.role === 'forward' || L.runs[j]) && qu > up - 5) {
      const lead = 7 + R() * 7, [tx, ty] = scAt(s, Math.min(qu + lead, SC_RULES.len - 6), clamp(q.y * dir * .8, -20, 20)), td = hyp(tx - p.x, ty - p.y);
      if (td < 45) {
        const v = scSpotVal(s, tx, ty) - here + Math.min(scRoom(s, tx, ty), 8) * .015 - scLaneRisk(s, p.x, p.y, tx, ty) * 1.2 - .04;
        padd(v - .02 + (scTac(s).through - 1) * .05, () => scPassTo(h, j, 'through', tx, ty));
      }
    }
    // a switch of play, in the air to the far side
    if (C.switch && onside && Math.abs(q.y - p.y) > 25 && d > 22 && scRoom(s, q.x, q.y) > 7) padd(scSpotVal(s, q.x, q.y) - here + .03, () => scPassTo(h, j, 'air', q.x, q.y));
  });
  pc.sort((a, b) => b[0] - a[0]);
  for (const [v, f] of pc.slice(0, C.top)) add(Math.max(0, v + SC_THINK.base) * SC_THINK.passK, f);
  // the cross
  if (up > 72 && Math.abs(p.y) > 15) {
    const inBox = L.pl.filter(q => q.side === s && !q.off && q !== p && scInBox(1 - s, q)).length;
    if (inBox) {
      const post = R() < .5 ? -1 : 1, [tx, ty] = scAt(s, SC_RULES.len - 7 - R() * 5, post * (2 + R() * 4)), mate = L.pl.reduce((b, q, j) => q.side === s && !q.off && j !== h && !scIsGk(q) && (b < 0 || hyp(q.x - tx, q.y - ty) < hyp(L.pl[b].x - tx, L.pl[b].y - ty)) ? j : b, -1);
      if (mate >= 0) add((.18 + inBox * .1) * C.cross * (up > 85 ? 1.6 : 1) * (GR ? 1 + GR.cross * G.ground.fall : 1), () => scPassTo(h, mate, 'air', tx, ty, { cross: true, err: .02, flat: .8 }));
    }
  }
  // the clearance
  // (out wide under pressure, a Knight and up puts it out for a throw rather than risk it)
  if (up < 25 && nd < 3.5) add(.6 + (up < 12 ? .8 : 0), () => Math.abs(p.y) > 16 && G.skill[s] >= 1 && R() < SC_THINK.touch ? scBoot(h, p.x + dir * 12, Math.sign(p.y) * (SC_RULES.wid / 2 + 8), 'touch') : scLong(h, 'clear'));
  // (and closed down out wide in its own half, it plays safe: off a leg and out for a throw)
  if (up < 55 && up >= 25 && Math.abs(p.y) > 13 && nd < 3.4 && G.skill[s] >= 1) add(SC_THINK.wide, () => scBoot(h, p.x + dir * 8, Math.sign(p.y) * (SC_RULES.wid / 2 + 6), 'touch'));
  // (a counter: the ball just won, it goes long and early into the space)
  const T = scTac(s); if (T.long && L.regain != null && L.t - L.regain < SC_READ.regain && up < 70) add(T.long, () => scCounterBall(h));
  // the carry
  add((nd > 6 ? 1 : nd > 3 ? .55 : .2) * SC_THINK.carry * T.carry * (held < .5 ? 1.4 : 1), () => scCarry(h));
  // (on the ball too long: the best pass, whatever else is on)
  if (held > 3 && pc.length) return pc[0][1]();
  if (!opts.length) return scCarry(h);
  let sum = 0; for (const o of opts) sum += o[0];
  let r = R() * sum; for (const o of opts) { r -= o[0]; if (r <= 0) return o[1](); }
  return opts[opts.length - 1][1]();
}
// where the carrier runs with it: up the pitch away from the nearest opponent in front; in the final third toward the
// box, or to the byline from wide
function scCarry(h) {
  const p = L.pl[h], s = p.side, dir = scDir(s), up = scUp(s, p.x), gx = scGoalX(s), [nd, ndd] = scNearest(p.x + dir * 3, p.y, scOn(1 - s));
  let tx, ty;
  if (up < 70) { const ahead = nd && (nd.x - p.x) * dir > 0 && ndd < 8, sd = ahead ? Math.sign(p.y - nd.y) || (R() < .5 ? -1 : 1) : 0; tx = p.x + dir * 10; ty = clamp(p.y + sd * 5, -28, 28); }
  else if (Math.abs(p.y) > 16 && up < 92) { tx = gx - dir * 4; ty = p.y * .9; }
  else { tx = gx - dir * 6; ty = p.y * .4; }
  // (where they were going is where they are: a new angle, across the box and a step back)
  if (hyp(tx - p.x, ty - p.y) < 2.5 || (L.carry && hyp(L.carry[0] - p.x, L.carry[1] - p.y) < 1.5)) { tx = p.x - dir * (1 + R() * 3); ty = clamp(p.y + (p.y > 0 ? -1 : 1) * (6 + R() * 6), -22, 22); }
  // (a Knight and up steers the ball round the ice: 15-ground.js)
  if (G.ground && scGndRead(s).ice && (scOnIce(tx, ty) || scOnIce((tx + p.x) / 2, (ty + p.y) / 2))) { for (const dy of [7, -7, 12, -12]) { const ny = clamp(ty + dy, -28, 28); if (!scOnIce(tx, ny) && !scOnIce((tx + p.x) / 2, (ny + p.y) / 2)) { ty = ny; break; } } }
  L.carry = [tx, ty];
}
// the keeper has it: an open defender close by (a Knight and up), or a long kick upfield
function scKeeperThink(h) {
  const g = L.pl[h], s = g.side;
  if (L.t - L.got < .8) return;
  if (G.skill[s] >= 1) {
    let b = -1, bv = -1e9;
    L.pl.forEach((q, j) => { if (q.side !== s || q.off || j === h || q.role !== 'defender') return; const room = scRoom(s, q.x, q.y), v = room - scLaneRisk(s, g.x, g.y, q.x, q.y) * 20 - hyp(q.x - g.x, q.y - g.y) * .1; if (room > 9 && v > bv) { bv = v; b = j; } });
    if (b >= 0 && R() < scCpu(s).short) return scPassTo(h, b, 'feet');
  }
  if (L.t - L.got < 1.4 && R() < .5) return;
  scLong(h, 'punt');
}
// a counter's long ball: in the air into the space ahead of the furthest forward who is onside (a long kick when none is)
function scCounterBall(h) {
  // (onside now, as the rules will judge it: the other side's players where they are this moment)
  const p = L.pl[h], s = p.side, dir = scDir(s), opp = scOn(1 - s).map(d => ({ x: d.x, y: d.y })), ball = { x: L.ball.x, y: L.ball.y }; let b = -1, bu = -1;
  L.pl.forEach((q, j) => { if (q.side !== s || q.off || j === h || scIsGk(q) || q.role === 'defender') return; const u = scUp(s, q.x); if (u > bu && !scOffside(s, ball, q, opp)) { bu = u; b = j; } });
  if (b < 0) return scLong(h, 'counter');
  const q = L.pl[b], tx = clamp(q.x + dir * (8 + R() * 6), 2, SC_RULES.len - 2), ty = clamp(q.y * .85, -SC_RULES.wid / 2 + 3, SC_RULES.wid / 2 - 3);
  return scPassTo(h, b, 'air', tx, ty, { flat: .85 });
}
/* a long ball upfield (a clearance, a punt, a goal kick): a Knight's and a Squire's go anywhere up the pitch; an
   Archmage's are aimed, in the air, at its own player with the most room in the other half. Returns as scPassTo does */
function scLong(h, why) {
  const p = L.pl[h], s = p.side, dir = scDir(s);
  if (scCpu(s).aim) {
    let b = -1, bv = -1e9;
    L.pl.forEach((q, j) => { if (q.side !== s || q.off || j === h || scIsGk(q)) return; const u = scUp(s, q.x); if (u < 45 || u > L.line[s]) return; const v = Math.min(scRoom(s, q.x, q.y), 12) + u * .05; if (v > bv) { bv = v; b = j; } });
    if (b >= 0) { const q = L.pl[b]; return scPassTo(h, b, 'air', q.x + dir * 3, q.y); }
  }
  const [tx, ty] = scAt(s, 55 + R() * 18, (p.y * dir < 0 ? -1 : 1) * (R() * 24));
  scBoot(h, tx, ty, why); return true;
}
