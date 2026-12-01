/* The Hoarfrost Pitch: by hand (issue #122, phase 2). In 'play' (GD.mode) you play your side (GD.you): with the ball
   whoever has it, without it the player you're on (L.me: the one nearest the ball each time it changes feet, until you switch). The keeper is
   always the CPU's.
   With the ball:
   - steer them (WASD or the arrows); let go and they slow to a stop. Leave the keys for SC_HANDS.idle seconds and they
     play on by themselves, as the CPU would;
   - pass (J): a tap passes to feet, to the teammate most the way you steer (or the best one when you aren't); held, a
     through ball into the space ahead of them, further the longer it's held (SC_HANDS.through). While you hold it, the
     runs your teammates are making show as faint lines, sooner the better your player's vision;
   - shoot (Space): hold to wind up (the bar fills: more power, less accuracy), and let go. The way you steer as you let
     go picks the corner (up the screen for one post, down for the other, nothing for the middle): the keeper covers
     the side they stand on. Held too long, it goes on its own;
   - cross or lob (L): from wide in the final third, into the box; anywhere else a lofted ball the way you steer.
   Without the ball:
   - a standing tackle (J): safe, and often misses; a slide (Space): wins it more often from further, but late (from
     behind, or tired) it's a foul, and in your own box a penalty; press (Shift, held): your player closes the carrier
     down hard, and tires faster; switch (E) to the next of yours nearest the ball.
   Set pieces of yours stop the game on a small card (GD.choice) until you pick: a corner (near post, far post, short),
   a free kick (shoot, cross, short), a throw-in (short, long), a penalty (a corner and a power, against a keeper who
   guesses). In Watch your side's CPU picks, as before.
   The shoot-out (and every penalty) is SC_PEN's: the kicker picks a corner and a power, the keeper a way to dive,
   early or late. By hand your kick is your aim and power, and their kick your dive; the CPU's choices are drawn by the
   same odds, and a CPU kicker who sees an early dive may put it the other way (better the higher its skill). SCI is your
   keys (not saved). */
const SC_HANDS = { idle: 2, tap: .2, through: [6, 22, .9], full: .9, late: 1.3, press: 1.12, pressSta: 2.2, slideCd: .9, tackleCd: .6, aimHold: .4 };
const SCI = { steer: [0, 0], aim: [0, 0], aimAt: -99, shoot: false, shootAt: 0, pass: false, passAt: 0, lob: false, press: false, last: -99, now: 0 };
// the penalty: on target by power; saved when the keeper went the right way (more for an early dive), or stayed for one down the middle
// (an early dive that's right reaches the corner, save.early, but a kicker who sees it go may switch, read by skill: about
// even against a Knight, a good gamble against a Squire, a poor one against an Archmage; staying in the centre is never early)
const SC_PEN = { aims: ['left', 'centre', 'right'], onT: { placed: .93, blast: .82 }, save: { early: .7, late: .42, mid: .72 }, blastK: .55, cpuAim: [.4, .2, .4], placed: .6, dive: [.4, .2, .4], early: .5, read: [.25, .4, .55], shootK: .012, keepK: .025 };
const scHandsOn = () => !!GD && GD.mode === 'play';
// you're at the keys: something pressed or held in the last few seconds
const scActive = () => scHandsOn() && (SCI.now - SCI.last < SC_HANDS.idle || SCI.shoot || SCI.pass || SCI.press || !!(SCI.steer[0] || SCI.steer[1]));
const scMine = i => i >= 0 && !!L && !!L.pl[i] && L.pl[i].side === GD.you && !scIsGk(L.pl[i]) && !L.pl[i].off;
// the player you play now (an index in L.pl), or -1
function scMe() {
  if (!L || !scHandsOn()) return -1;
  const h = scHand(), B = L.ball;
  if (scMine(h)) return h;
  if (B.st === 'free' && B.k === 'pass' && scMine(B.to) && B.from >= 0 && L.pl[B.from].side === GD.you) return B.to;
  // (at the kick-about wall you're always your player)
  if (G.yard) return SC_YARD.me;
  // (each time the ball changes feet, you're on whoever of yours is nearest it; E switches from there)
  if (!scMine(L.me == null ? -1 : L.me) || L.meAt !== L.got) { L.me = scNearMine(-1); L.meAt = L.got; }
  return L.me;
}
// your player nearest the ball, after the one at `after` in that order (E: switch)
function scNearMine(after) {
  const B = L.ball, mine = L.pl.map((p, i) => i).filter(scMine).sort((a, b) => hyp(L.pl[a].x - B.x, L.pl[a].y - B.y) - hyp(L.pl[b].x - B.x, L.pl[b].y - B.y));
  if (!mine.length) return -1;
  return mine[(mine.indexOf(after) + 1) % mine.length];
}
// is player i yours and are you playing them right now (so the CPU keeps its hands off)
const scYoursNow = i => i >= 0 && scActive() && scMe() === i;
// the way you steer now, or a moment ago (for a release just after you let go of the keys)
function scSteerNow() { return SCI.steer[0] || SCI.steer[1] ? SCI.steer : SCI.now - SCI.aimAt < SC_HANDS.aimHold ? SCI.aim : [0, 0]; }
// where your player runs while you steer: a few yards the way you push; with Press held and no steer, at the carrier
// from the goal side (or where the CPU would send them, when the other side hasn't the ball); otherwise they stop
function scSteerAim(p, i) {
  const [sx, sy] = SCI.steer, n = hyp(sx, sy);
  if (!n && SCI.press) {
    const h = scHand(), c = h >= 0 ? L.pl[h] : null;
    if (c && c.side !== p.side) { const gx = scHomeX(p.side), d = hyp(gx - c.x, c.y) || 1; return [c.x + c.vx * .25 + (gx - c.x) / d * 1.1, c.y + c.vy * .25 - c.y / d * 1.1, SC_HANDS.press]; }
    const t = scAim(p, i); return [t[0], t[1], SC_HANDS.press];
  }
  if (!n) return [p.x, p.y, .4];
  return [p.x + sx / n * 5, p.y + sy / n * 5, SCI.press ? SC_HANDS.press : 1];
}
const scBallMine = () => GD.ph === 'live' && scHand() >= 0 && scHand() === scMe();
/* your keys: { steer: [x, y], pass: true | false (J), shoot: true | false (Space), lob: true (L), press: true | false
   (Shift), act: 'switch' }. Returns what happened, or '' */
function scInput(o) {
  if (!scHandsOn() || !L) return '';
  SCI.last = SCI.now;
  if (o.steer) { SCI.steer = [clamp(+o.steer[0] || 0, -1, 1), clamp(+o.steer[1] || 0, -1, 1)]; if (SCI.steer[0] || SCI.steer[1]) { SCI.aim = SCI.steer.slice(); SCI.aimAt = SCI.now; } }
  if ('press' in o) SCI.press = !!o.press;
  let r = '';
  if ('shoot' in o) {
    if (o.shoot && !SCI.shoot) { SCI.shoot = true; SCI.shootAt = SCI.now; r = scShootDown(); }
    else if (!o.shoot && SCI.shoot) { SCI.shoot = false; r = GD.meter ? scLetGo() : ''; }
  }
  if ('pass' in o) {
    // (a release passes only when the press began with the ball at your feet: J held through a tackle that wins it, or
    // until a pass reaches you, lets go of nothing)
    if (o.pass && !SCI.pass) { SCI.pass = true; SCI.passAt = SCI.now; SCI.passBall = scBallMine(); if (!SCI.passBall && GD.ph === 'live') r = scHandTackle('stand'); else if (SCI.passBall) GD.hold = { i: scHand(), t: 0 }; }
    else if (!o.pass && SCI.pass) { SCI.pass = false; const t = SCI.now - SCI.passAt; GD.hold = null; if (scBallMine() && SCI.passBall) r = scHandPass(t >= SC_HANDS.tap ? t : 0); SCI.passBall = false; }
  }
  if (o.lob) r = scBallMine() ? scHandLob() : '';
  if (o.act === 'switch' && GD.ph === 'live' && !scBallMine()) { L.me = scNearMine(scMe()); L.meAt = L.got; r = 'switch'; }
  // (a power: your player's (Q), the ultimate (R), a situation power that fits (M); 13-powers.js)
  if (o.cast) { const why = scCastMine(o.cast); r = why ? 'no: ' + why : 'cast'; if (why) GD.msg = why; }
  return r;
}
function scInputClear() {
  Object.assign(SCI, { steer: [0, 0], aim: [0, 0], aimAt: -99, shoot: false, pass: false, lob: false, press: false, last: -99 });
  if (GD) { GD.meter = null; GD.hold = null; }
}
function scShootDown() {
  if (GD.meter || GD.ph !== 'live') return '';
  if (scBallMine()) { const me = scMe(); GD.meter = { i: me, t: 0 }; L.pl[me].act = 'wind'; L.pl[me].actT = 9; return 'wind'; }
  const h = scHand(); if (h >= 0 && L.pl[h].side !== GD.you) return scHandTackle('slide');
  return '';
}
// the wind-up and the pass held move on (each step of a live play); a wind-up held too long goes on its own
function scHandsStep(dt) {
  SCI.now += 0;
  const M = GD.meter;
  if (M) { if (GD.ph !== 'live' || scHand() !== M.i) { GD.meter = null; const p = L.pl[M.i]; if (p && p.act === 'wind') { p.act = ''; p.actT = 0; } } else { M.t += dt; if (M.t >= SC_HANDS.late) scLetGo(); } }
  if (GD.hold) { if (scHand() !== GD.hold.i) GD.hold = null; else GD.hold.t += dt; }
  // pressing tires your player faster
  const me = scMe(); if (SCI.press && me >= 0 && scActive()) { const p = L.pl[me]; p.sta = Math.max(SC_STA.floor, p.sta - SC_STA.run * SC_HANDS.pressSta * scStaPace() * dt); }
}
// the corner from the way you steer: -1 one post (up the screen), 1 the other, 0 the middle; in the kicker's own frame
function scAimOf(side) { const [, sy] = scSteerNow(); return Math.abs(sy) < .3 ? 0 : (sy < 0 ? -1 : 1) * scDir(side); }
function scLetGo() {
  const M = GD.meter; GD.meter = null; if (!M) return '';
  const p = L.pl[M.i]; if (p.act === 'wind') { p.act = ''; p.actT = 0; }
  if (GD.ph !== 'live' || scHand() !== M.i) return '';
  const pow = clamp(M.t / SC_HANDS.full, .25, 1), aim = scAimOf(p.side);
  scShoot(M.i, L.lastPass && L.lastPass.side === p.side && L.t - L.got < .3 ? 'volley' : 'shot', { aim, pow });
  GD.rel = { kind: 'shot', aim, pow: Math.round(pow * 100) / 100 };
  return 'shot';
}
// a pass: a tap to feet (the teammate most the way you steer), held for t seconds a through ball ahead of them
function scHandPass(t) {
  const h = scHand(), p = L.pl[h], [sx, sy] = scSteerNow(), n = hyp(sx, sy);
  const mates = L.pl.map((q, j) => j).filter(j => j !== h && L.pl[j].side === p.side && !L.pl[j].off && !scIsGk(L.pl[j]));
  if (!mates.length) return '';
  const pick = j => { const q = L.pl[j], dx = q.x - p.x, dy = q.y - p.y, d = hyp(dx, dy) || 1; return n ? (dx * sx + dy * sy) / (d * n) - d * .01 : scSpotVal(p.side, q.x, q.y) - d * .004; };
  const j = mates.reduce((b, k) => pick(k) > pick(b) ? k : b, mates[0]), q = L.pl[j];
  if (!t) { scPassTo(h, j, 'feet'); GD.rel = { kind: 'pass', to: j }; return 'pass'; }
  // the through ball: ahead of them, up the pitch and the way they run, further the longer it was held
  const [a, b, full] = SC_HANDS.through, lead = a + (b - a) * clamp(t / full, 0, 1), dir = scDir(p.side), v = hyp(q.vx, q.vy);
  const ux = v > 2 ? (q.vx / v + dir) / 2 : dir, uy = v > 2 ? q.vy / v / 2 : 0, un = hyp(ux, uy) || 1;
  const tx = clamp(q.x + ux / un * lead, 1, SC_RULES.len - 1), ty = clamp(q.y + uy / un * lead, -SC_RULES.wid / 2 + 1, SC_RULES.wid / 2 - 1);
  scPassTo(h, j, 'through', tx, ty); GD.rel = { kind: 'through', to: j, lead: Math.round(lead * 10) / 10 };
  return 'through';
}
// a cross from wide in the final third (into the box, to the far side of it the way you steer), or a lofted ball
function scHandLob() {
  const h = scHand(), p = L.pl[h], s = p.side, dir = scDir(s), [sx, sy] = scSteerNow(), up = scUp(s, p.x);
  if (up > 66 && Math.abs(p.y) > 12) {
    const [tx, ty] = scAt(s, SC_RULES.len - 8, clamp(-Math.sign(p.y * dir) * 3 + sy * dir * 4, -8, 8));
    const j = L.pl.reduce((b, q, k) => q.side === s && !q.off && k !== h && !scIsGk(q) && (b < 0 || hyp(q.x - tx, q.y - ty) < hyp(L.pl[b].x - tx, L.pl[b].y - ty)) ? k : b, -1);
    if (j < 0) return '';
    scPassTo(h, j, 'air', tx, ty, { cross: true, err: .02, flat: .8 }); GD.rel = { kind: 'cross', to: j }; return 'cross';
  }
  const n = hyp(sx, sy), ux = n ? sx / n : dir, uy = n ? sy / n : 0, tx = clamp(p.x + ux * 28, 2, SC_RULES.len - 2), ty = clamp(p.y + uy * 28, -SC_RULES.wid / 2 + 2, SC_RULES.wid / 2 - 2);
  const j = L.pl.reduce((b, q, k) => q.side === s && !q.off && k !== h && !scIsGk(q) && (b < 0 || hyp(q.x - tx, q.y - ty) < hyp(L.pl[b].x - tx, L.pl[b].y - ty)) ? k : b, -1);
  if (j < 0) return '';
  scPassTo(h, j, 'air', tx, ty); GD.rel = { kind: 'lob', to: j }; return 'lob';
}
// your tackle: standing (J) up close, or a slide (Space) from a little further; each the same tackle the CPU makes
function scHandTackle(kind) {
  if (GD.ph !== 'live') return '';
  const me = scMe(), d = L.pl[me], h = scHand(); if (!d || d.stun > 0 || d.cd > 0) return '';
  if (h < 0 || L.pl[h].side === d.side) { d.cd = .3; d.act = kind === 'slide' ? 'slide' : 'tackle'; d.actT = .4; if (kind === 'slide') { d.stun = .5; d.vx += d.fx * 4; d.vy += d.fy * 4; } return 'miss'; }
  const c = L.pl[h], dist = hyp(c.x - d.x, c.y - d.y), cv = hyp(c.vx, c.vy) || 1, behind = ((c.x - d.x) * c.vx + (c.y - d.y) * c.vy) / ((dist || 1) * cv) > .55 && cv > 3;
  if (dist > (kind === 'slide' ? SC_TACKLE.slideAt + .4 : SC_TACKLE.reach + .2)) { d.cd = kind === 'slide' ? SC_HANDS.slideCd : SC_HANDS.tackleCd; d.act = kind === 'slide' ? 'slide' : 'tackle'; d.actT = .4; if (kind === 'slide') d.stun = .6; return 'miss'; }
  const before = scHand();
  scTackle(me, h, kind, Math.min(dist, kind === 'slide' ? SC_TACKLE.slideAt : SC_TACKLE.reach), behind);
  return GD.ph !== 'live' ? 'foul' : scHand() !== before ? 'won' : 'miss';
}

/* ---------- set pieces by hand ---------- */
const SC_CHOICES = { corner: ['near', 'far', 'short'], free: ['shoot', 'cross', 'short'], throw: ['short', 'long'], penalty: ['left', 'centre', 'right'] };
// a free kick in your own half is short or long (no shot, no cross from there)
const scChoiceOpts = r => r.k === 'free' && scUp(r.side, r.at.x) < SC_RULES.len / 2 ? ['short', 'long'] : SC_CHOICES[r.k].slice();
// a restart of yours waits for your pick (07-game.js asks, in You play)
const scChoiceFor = r => scHandsOn() && r && r.side === GD.you && scOwn(SC_CHOICES, r.k);
/* your pick: { pick } (one of SC_CHOICES[k]; a penalty's also { pow: 'placed' | 'blast' }). Returns '' when it was
   taken, or why not */
function scChoose(o) {
  const C = GD && GD.choice; o = o || {};
  if (!C) return 'Nothing to choose.';
  if (!C.opts.includes(o.pick)) return `Pick one of: ${C.opts.join(', ')}.`;
  if (C.k === 'penalty' && o.pow != null && !scOwn(SC_PEN.onT, o.pow)) return 'The power is placed or blast.';
  GD.choice = null; GD.picked = { k: C.k, pick: o.pick, pow: o.pow || null };
  scTakeNow({ pick: o.pick, pow: o.pow || 'placed' });
  scCommit('pick');
  return '';
}

/* ---------- the penalty and the shoot-out ---------- */
const scPick3 = w => { const r = R(); return r < w[0] ? 'left' : r < w[0] + w[1] ? 'centre' : 'right'; };
/* a penalty by kicker p against keeper g: o { aim, pow } (the kicker's, drawn when not given), d { dive, early } (the
   keeper's, drawn when not given). A CPU kicker who sees an early dive may switch to the other side (SC_PEN.read by
   skill). Returns { res: 'goal' | 'save' | 'miss', aim, pow, dive, early } */
function scPenKick(p, g, o, d, first) {
  o = o || {}; d = d || {};
  let aim = SC_PEN.aims.includes(o.aim) ? o.aim : SC_PEN.aims.includes(first) ? first : scPick3(SC_PEN.cpuAim), pow = scOwn(SC_PEN.onT, o.pow) ? o.pow : R() < SC_PEN.placed ? 'placed' : 'blast';
  // (a CPU keeper guesses; an Archmage's goes to the kicker's side's usual side, when it has one)
  const dive = SC_PEN.aims.includes(d.dive) ? d.dive : (G.habit ? scPenRead(g.side, p.side) : null) || scPick3(SC_PEN.dive), early = dive !== 'centre' && (d.early != null ? !!d.early : R() < SC_PEN.early);
  if (!o.aim && early && dive === aim && R() < SC_PEN.read[G.skill[p.side]] ) aim = dive === 'centre' ? (R() < .5 ? 'left' : 'right') : dive === 'left' ? 'right' : 'left';
  // (From the Spot, 13-powers.js: the kick surer and harder to save)
  const spot = scSpotTake(p.side);
  const onT = clamp(SC_PEN.onT[pow] + (p.r.shoot - 6) * SC_PEN.shootK - (1 - p.sta) * .05 - scPressK(p) * SC_PRESS.pen + (spot ? SC_SPOT.onT : 0), .5, spot ? .99 : .98);
  let res = R() < onT ? 'goal' : 'miss';
  if (res === 'goal' && dive === aim) { const sv = aim === 'centre' ? SC_PEN.save.mid : early ? SC_PEN.save.early : SC_PEN.save.late; if (R() < clamp(sv * (pow === 'blast' ? SC_PEN.blastK : 1) + (g.r.keep - SC_SHOT.keepAt) * SC_PEN.keepK - (spot ? SC_SPOT.save : 0), spot ? .02 : .05, .95)) res = 'save'; }
  if (G.habit) G.habit[p.side].pen[aim]++;
  return { res, aim, pow, dive, early };
}
const scAimNum = a => a === 'left' ? -1 : a === 'right' ? 1 : 0;
// the shoot-out's next kick: by hand it waits for your aim and power, or your dive (GD.so.wait), then plays out
function scSoNext() {
  const s = scSoTurn(), O = GD.so.order[s], i = O[GD.so.n[s] % O.length], g = scGk(1 - s);
  GD.so.cur = { side: s, i, g, st: 'ready', t: 0, pick: null, k: null };
  if (scHandsOn()) GD.so.wait = s === GD.you ? 'kick' : 'dive';
  else GD.so.wait = null;
  // the kicker on the spot, the keeper on the line, everyone else watching from the halfway line
  const sp = scSoSpot();
  L.pl.forEach((p, k) => { p.vx = p.vy = 0; p.act = ''; if (k === i) { p.x = sp.x - 2.5; p.y = 0; p.fx = 1; p.fy = 0; } else if (k === g) { p.x = SC_RULES.len - .4; p.y = 0; p.fx = -1; p.fy = 0; } else if (!p.off) { p.x = SC_RULES.len / 2 + 4 + (k % 11) * .9; p.y = (p.side ? 1 : -1) * (3 + (k % 11) * 2.2); } });
  scBallAt(sp.x, 0);
  GD.msg = `Penalties: ${L.pl[i].n} for ${G.teams[s].name}, against ${L.pl[g].n}.${GD.so.wait === 'kick' ? ' Pick your corner and power.' : GD.so.wait === 'dive' ? ' Pick which way to dive, early or late.' : ''}`;
}
/* your pick in the shoot-out: { aim, pow } for your kick, { dive, early } for theirs. Returns '' or why not */
function scSoPick(o) {
  const C = GD && GD.so && GD.so.cur; o = o || {};
  if (!C || !GD.so.wait || C.st !== 'ready') return 'Nothing to pick.';
  if (GD.so.wait === 'kick') { if (!SC_PEN.aims.includes(o.aim)) return 'Aim left, centre or right.'; C.pick = { aim: o.aim, pow: scOwn(SC_PEN.onT, o.pow) ? o.pow : 'placed' }; }
  else { if (!SC_PEN.aims.includes(o.dive)) return 'Dive left, stay in the centre, or dive right.'; C.pick = { dive: o.dive, early: !!o.early }; }
  GD.so.wait = null; GD.t = 0;
  scCommit('so pick');
  return '';
}
// the kick, settled as the run-up starts and played out over SC_PACE.so seconds (the ball flies, the keeper dives)
function scSoKickNow() {
  const C = GD.so.cur, p = L.pl[C.i], g = L.pl[C.g], s = C.side, mine = scHandsOn() && C.pick;
  if (G.powers) scCpuSits();
  const k = scPenKick(p, g, mine && s === GD.you ? C.pick : null, mine && s !== GD.you ? C.pick : null);
  C.k = k; C.st = 'kick'; GD.so.n[s]++; GD.t = 0;
  const r = scSoKick(k.res === 'goal', s);
  GD.so.last = { side: s, i: C.i, ri: p.ri, res: k.res, aim: k.aim, dive: k.dive, early: k.early, pow: k.pow };
  GD.so.goals = r.goals; C.win = r.win;
  GD.msg = `Penalties: ${p.n} ${k.res === 'goal' ? `scores, ${k.aim === 'centre' ? 'down the middle' : `${k.aim} side`}` : k.res === 'save' ? `is saved: ${g.n} went ${k.dive === 'centre' ? 'nowhere, and stood up' : k.dive}${k.early ? ', early' : ''}` : `misses, ${k.pow === 'blast' ? 'blazed over' : 'wide'}`}. ${G.teams[0].short} ${r.goals[0]}, ${G.teams[1].short} ${r.goals[1]}.`;
  GD.big = { k: k.res === 'goal' ? 'goal' : k.res === 'save' ? 'saved' : 'miss' };
  scEv('so', p.n, k.res);
  // (each kick saved as it settles; the deciding one with the match over, settled at load if the page goes first)
  scCommit('kick');
}
function scSoTick() {
  const C = GD.so.cur;
  if (!C) { if (GD.t >= SC_PACE.soGap) { GD.t = 0; scSoNext(); } return; }
  if (C.st === 'ready') { if (!GD.so.wait && GD.t >= SC_PACE.soReady) scSoKickNow(); return; }
  if (C.st === 'kick' && GD.t >= SC_PACE.so) { if (C.win != null) return scEndMatch(); GD.so.cur = null; GD.t = 0; }
}
function scSetMode(m) {
  if (!GD || !['watch', 'play', 'manage'].includes(m)) return GD ? GD.mode : null;
  GD.mode = m; scInputClear();
  // (a card waiting for you in Play is the CPU's in Watch and Manage, and the other way round from the next one)
  if (m !== 'play' && GD.choice) { GD.choice = null; scTakeNow(); }
  if (m !== 'play' && GD.so && GD.so.wait) GD.so.wait = null;
  // (and the change card: in Watch, or Manage with Auto subs on, your side's CPU makes the change)
  if (!scYourSubs() && GD.sub) { GD.sub = null; if (scStopped()) scCpuSubs(); }
  return m;
}
