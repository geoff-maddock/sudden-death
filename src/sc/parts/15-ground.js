/* The Hoarfrost Pitch: the ground's own ways (issue #122, phase 8), as the Pond Rink's and the Tilting Lists' are
   theirs. A match has them when started with { ground: true } (the Realm's matches at the Pitch do; the bare engine,
   its tests and the labs don't, unless asked; the kick-about wall never). With them off nothing here acts and nothing
   draws from the seeded stream, so a match plays exactly as before.
   - The falling snow. It comes and goes through a match (G.ground.fall, 0 to 1, drifting toward a new strength drawn
     from the seeded stream every SC_GND.every seconds of play: often none, sometimes heavy). As it falls, drifts build
     where it settles, along the touchlines and in the goalmouths (G.ground.drift: { x, y, rx, ry, d }, d 0 to 1, deeper
     the more it snows), and a layer lies over the whole pitch (G.ground.lay, half a drift's at most). A ball rolled through a drift slows (SC_GND.drag at full depth) and, deep and slow, stops dead;
     a ball in the air flies true. Sister Hogline rolls the pitch at half time (and before extra time): the drifts go,
     and the second half starts clear.
   - The ice patches. Where the snow is packed hardest (G.ground.ice: { x, y, r, g }) it turns to glass as it snows (g
     builds, and a patch is ice from SC_GND.iceAt). On ice a player running fast may slip (SC_GND.slip a second, less
     with a good touch and much less in Spiked Boots' grip, 14-kit.js): down for a moment, and a carrier loses the ball;
     a rolled ball skids on (SC_GND.skid of the drag); a slide goes further than meant (SC_GND.slideGo) and is more often
     a foul (SC_GND.slideFoul). Rolling packs it: the ice stays through half time.
   - The CPU reads both by skill (SC_GND.read; a lofted ball over the drifts was tried, and lost more than the drifts cost): a Squire doesn't (its ground passes are weighed as on clear grass, and die
     in the drifts); a Knight hits a ground pass harder for the snow in its way (scGndPassV, as you do by hand), crosses
     more in heavy snow and steers the ball round ice; an Archmage also keeps its players off a sprint on ice. A side can be kept from reading it in the lab (ground: { noRead: [a, b] }).
   It is drawn: the snow falling, the drifts as soft white banks, the ice as a pale blue sheen; the panel names the snow.
   G.ground = { fall, want, next (seconds of play to the next change), drift, ice, said (Sister Hogline's line for the
   status line), tally: { slips: [2], skids, stops, iceSlides, iceFouls, rolls }, noRead: [2] }, plain JSON, so a
   snapshot keeps it. */
const SC_GND = { every: 25, none: .35, ease: .06, build: 1.6, goalW: 1.2, iceBuild: 1.4, iceAt: .25, drag: 9, stop: [.45, 2.5], skid: .35,
  slip: .2, slipAt: .8, lay: 2.2, layK: .5, touchK: .06, gripK: 9, slideGo: 1.4, slideFoul: 1.7,
  // by skill: lane (weighs a ground pass for the drifts in its way), the cross's lift in heavy snow, ice (steers the ball
  // round it), calm (keeps every player off a sprint on it)
  read: [{ lane: 0, cross: 0, ice: false, calm: false }, { lane: 1, cross: .35, ice: true, calm: false }, { lane: 1, cross: .5, ice: true, calm: true }] };
// on: false, true, or { noRead: [a, b] } (the lab)
function scGndStart(on) {
  if (!on) { G.ground = null; return; }
  const hw = SC_RULES.wid / 2, drift = [], ice = [];
  for (const sgn of [-1, 1]) for (let k = 0; k < 3; k++) drift.push({ x: 12 + k * 28 + R() * 16, y: sgn * (hw - 2.5), rx: 7 + R() * 4, ry: 2.6 + R() * 1.2, d: 0 });
  for (const gx of [2.5, SC_RULES.len - 2.5]) drift.push({ x: gx, y: (R() - .5) * 3, rx: 3.5, ry: 4.5, d: 0, goal: true });
  const spots = [[50, 0], [SC_RULES.len - 18, 0], [18, 0], [30 + R() * 40, (R() < .5 ? -1 : 1) * (8 + R() * 10)]];
  for (const [x, y] of spots) ice.push({ x: x + (R() - .5) * 6, y: y + (R() - .5) * 6, r: 2.6 + R() * 1.6, g: 0 });
  const nr = on && Array.isArray(on.noRead) ? on.noRead.map(Boolean) : [false, false];
  G.ground = { fall: 0, lay: 0, want: R() < SC_GND.none ? 0 : .3 + R() * .7, next: SC_GND.every, drift, ice, said: '', tally: { slips: [0, 0], skids: 0, stops: 0, iceSlides: 0, iceFouls: 0, rolls: 0 }, noRead: nr };
}
// play goes on dt seconds: the snow comes and goes, the drifts build, the snow packs to ice
function scGndStep(dt) {
  const D = G.ground; if (!D) return;
  if ((D.next -= dt) <= 0) { D.next = SC_GND.every; const was = D.want; D.want = R() < SC_GND.none ? 0 : .3 + R() * .7; if (was < .5 && D.want >= .6) D.said = 'Sister Hogline, from the stove: "Here it comes. Hit your passes harder, cross it, and mind the ice."'; else if (was > .2 && D.want === 0) D.said = 'Sister Hogline: "That\'s it stopping. The drifts will stay, mind."'; else D.said = ''; if (D.said && GD) GD.msg = D.said; }
  D.fall += (D.want - D.fall) * Math.min(1, SC_GND.ease * dt * 10);
  const k = D.fall * dt / G.plen;
  for (const z of D.drift) z.d = Math.min(1, z.d + k * SC_GND.build * (z.goal ? SC_GND.goalW : 1));
  D.lay = Math.min(1, (D.lay || 0) + k * SC_GND.lay);
  for (const z of D.ice) z.g = Math.min(1, z.g + k * SC_GND.iceBuild);
  // (a player running fast on ice may slip; the CPU's carrier and an Archmage's players keep off a sprint on it)
  for (let i = 0; i < L.pl.length; i++) {
    const p = L.pl[i]; if (p.off || p.stun > 0 || scIsGk(p) || p.act === 'slide' || !scOnIce(p.x, p.y)) continue;
    const v = hyp(p.vx, p.vy), full = (SC_RUN.top + p.r.pace * SC_RUN.topK) * scFxP(p, 'spd'); if (v < full * SC_GND.slipAt) continue;
    const pr = SC_GND.slip * dt * clamp(1 - (p.r.touch - 6) * SC_GND.touchK, .3, 1.6) * Math.max(.1, 1 - scGxN(p, 'grip') * SC_GND.gripK);
    if (R() < pr) scGndSlip(i);
  }
}
function scGndSlip(i) {
  const p = L.pl[i], D = G.ground; p.stun = .6; p.act = 'down'; p.actT = .6; D.tally.slips[p.side]++;
  scEv('slip', p.n);
  if (scHand() === i) scLoose(p.x, p.y, Math.atan2(p.vy, p.vx) + (R() - .5) * 1.5, Math.max(4, hyp(p.vx, p.vy) * .8), i, p.side);
  if (GD) GD.msg = `${p.n} slips on the ice!`;
}
// Sister Hogline rolls the pitch (half time, and before extra time): the drifts go; the ice stays, packed harder
function scGndRoll() { const D = G && G.ground; if (!D) return; for (const z of D.drift) z.d = 0; D.lay = 0; D.tally.rolls++; D.said = `Sister Hogline rolls the pitch flat at the break. The drifts are gone${D.ice.some(z => z.g >= SC_GND.iceAt) ? '; the ice is still there, mind' : ''}.`; }
// how deep the drift is at (x, y): 0 to 1
function scDrift(x, y) {
  const D = G && G.ground; if (!D) return 0;
  // (the snow lying everywhere, and deeper in a drift)
  let d = (D.lay || 0) * SC_GND.layK; for (const z of D.drift) { const u = (x - z.x) / z.rx, v = (y - z.y) / z.ry, q = u * u + v * v; if (q < 1) d = Math.max(d, z.d * (1 - q * .5)); }
  return d;
}
// is (x, y) on a patch that has turned to ice
function scOnIce(x, y) { const D = G && G.ground; if (!D) return false; for (const z of D.ice) if (z.g >= SC_GND.iceAt && hyp(x - z.x, y - z.y) < z.r) return true; return false; }
// a rolled ball's slowing at (x, y), going v: the grass's, more in a drift, less on ice; and whether it stops dead
function scGndRoll2(x, y, v, h) {
  const d = scDrift(x, y), ice = scOnIce(x, y), D = G.ground;
  let nv = Math.max(0, v - (scDrag(v) * (ice ? SC_GND.skid : 1) + d * SC_GND.drag) * h);
  if (d > SC_GND.stop[0] && nv < SC_GND.stop[1] && nv > 0) { nv = 0; D.tally.stops++; }
  if (ice && v > 3) D.tally.skids += h;
  return nv;
}
const scGndRead = s => G.ground && !G.ground.noRead[s] ? SC_GND.read[G.skill[s]] || SC_GND.read[1] : SC_GND.read[0];
// the cap on a CPU player's pace just now: a Knight's carrier and all an Archmage's players keep off a sprint on ice
function scGndCap(p, i) {
  const r = scGndRead(p.side); if (!r.ice || !(r.calm || i === scHand())) return 1;
  return scOnIce(p.x + p.vx * .3, p.y + p.vy * .3) ? .68 : 1;
}
// a ground pass's pace from h over d yards to (tx, ty) in snow: a reader (a Knight and up, or your own player) hits it
// harder for the snow along the way, to arrive as it would on clear grass; a Squire weighs it as on clear grass
function scGndPassV(h, d, tx, ty) {
  const p = L.pl[h]; if (!(scGndRead(p.side).lane > 0) && !scYoursNow(h) && !(scHandsOn() && p.side === GD.you)) return scPassV(d);
  let sum = 0; for (let k = 1; k <= 6; k++) { const t = k / 6; sum += scDrift(L.ball.x + (tx - L.ball.x) * t, L.ball.y + (ty - L.ball.y) * t); }
  const extra = sum / 6 * SC_GND.drag;
  return Math.min(SC_PASS.max * 1.3, Math.sqrt(SC_PASS.arrive * SC_PASS.arrive + 2 * (SC_PASS.drag + extra) * d));
}
// the snow in words, for the panel
const scSnowWord = () => { const f = G.ground ? G.ground.fall : 0; return f < .08 ? 'no snow' : f < .35 ? 'light snow' : f < .65 ? 'snow' : 'heavy snow'; };
