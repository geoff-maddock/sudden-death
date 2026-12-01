/* The Hoarfrost Pitch, drawn (issue #122, phase 2). The snow pitch below the abbey from above and a little to one side:
   the far touchline narrower than the near one, the lines chalked blue, a goal at each end standing up off the snow,
   the pines and the abbey behind, and the stove by the far touchline with its smoke. The players are the inked figures
   (src/figures/figures.js) in their side's colours, keepers in a jersey of their own; the ball has its shadow on the
   snow and rises off it in the air. The camera (SCT.cam) shows the whole pitch at a stoppage, follows the ball in play,
   and closes in on the goal for a shot, a corner or a penalty; in the shoot-out it stands behind the spot. It is drawing
   only: SCT, never G, and it stands still while the game is paused.
   The bar at the top: each side's name, score and shots, the period and the clock, and the move: the passes strung
   together by the side on the ball (green from three, when a shot is more accurate). Under the pitch, the herald's call (GD.msg). By hand your player has a
   marker, a wind-up has its bar and the corner it's going for on the goal, a through ball held shows where it will go,
   and the runs your teammates are making show as faint lines (sooner for a player with more vision). A goal, a
   penalty, offside, a red card, half time and full time put a word on the pitch for a moment. */
const SCT = { t: 0, bg: null, bgKey: '', cam: { k: 1, x: 480, y: 330, t: 0, g: null } };
// the figures' animation clock (src/figures/figures.js, the file every engine's scope loads)
function figClock() { return SCT.t; }
const SC_FONT = '"Alegreya Sans", system-ui, sans-serif';
// the score as shown: the result's once it's over (a short side's match is the award), the score as it stands before
const scShownScore = () => G.over ? G.over.score : G.score;
// the pitch on the canvas: x along, y across (the far touchline narrower, SC_TILT), z up
const SC_PX = 8.4, SC_PY = 5.4, SC_PZ = 7, SC_X0 = 480, SC_Y0 = 344, SC_TILT = .14;
const scK = y => 1 - SC_TILT + SC_TILT * (y + SC_RULES.wid / 2) / SC_RULES.wid;
const scScr = (x, y, z) => ({ x: SC_X0 + (x - SC_RULES.len / 2) * SC_PX * scK(y), y: SC_Y0 + y * SC_PY - (z || 0) * SC_PZ * scK(y), k: scK(y) });
/* the camera: k times the size, centred on (x, y) in canvas pixels; the picture is the canvas under the bar */
const SC_CAM = { mid: 1.45, near: 1.95, so: 2.3, rate: 1.4, pan: 3.5, top: 64, h: 536 };
const SCC = { k: 1, left: 0, top: 64 };
// where a pitch point is on the canvas, through the camera (the tests' handle)
const scScrCam = (x, y, z) => { const p = scScr(x, y, z); return { x: (p.x - SCC.left) * SCC.k, y: SC_CAM.top + (p.y - SCC.top) * SCC.k }; };
function scCamStep() {
  const C = SCT.cam; if (C.g !== G) { C.g = G; C.k = 1; C.x = 480; C.y = SC_Y0; C.t = SCT.t; }
  const dt = clamp(SCT.t - C.t, 0, .25), ph = GD.ph, B = L.ball; C.t = SCT.t;
  let want = 1, at = scScr(B.x, B.y);
  if (ph === 'so') { want = SC_CAM.so; at = scScr(SC_RULES.len - 6, 0); }
  else if (ph === 'live' || ph === 'take' || ph === 'set' || ph === 'dead') {
    const near = B.k === 'shot' || Math.min(B.x, SC_RULES.len - B.x) < 20 && Math.abs(B.y) < 24, r = G.restart;
    want = near || (r && (r.k === 'corner' || r.k === 'penalty')) ? SC_CAM.near : SC_CAM.mid;
    if ((ph === 'set' || ph === 'take') && r) at = scScr(r.at.x, r.at.y);
    if (ph === 'set' && r && r.k === 'kickoff') want = 1;
  }
  C.k += (want - C.k) * Math.min(1, dt * SC_CAM.rate); C.x += (at.x - C.x) * Math.min(1, dt * SC_CAM.pan); C.y += (at.y - C.y) * Math.min(1, dt * SC_CAM.pan);
  const w = 960 / C.k, h = SC_CAM.h / C.k;
  SCC.k = C.k; SCC.left = clamp(C.x - w / 2, 0, 960 - w); SCC.top = clamp(C.y - h / 2, SC_CAM.top, SC_CAM.top + SC_CAM.h - h);
}
function scDraw(c) {
  c.fillStyle = '#0d1418'; c.fillRect(0, 0, 960, 600);
  if (!G || !GD || !L || !G.teams) return;
  const dens = c.getTransform().a || 1;
  scCamStep();
  c.save(); c.beginPath(); c.rect(0, 64, 960, 536); c.clip();
  c.translate(-SCC.left * SCC.k, SC_CAM.top - SCC.top * SCC.k); c.scale(SCC.k, SCC.k);
  scDrawBack(c, dens);
  if (G.ground) scDrawGround(c);
  scDrawSmoke(c);
  scDrawGoal(c, 0, true); scDrawGoal(c, 1, true);
  scDrawRuns(c);
  scDrawPlayers(c);
  scDrawBall(c);
  scDrawGoal(c, 0, false); scDrawGoal(c, 1, false);
  scDrawCues(c);
  c.restore();
  scDrawBig(c);
  scDrawHud(c);
  scDrawPowers(c);
  if (G.ground) scDrawSnow(c);
  if (G.hex) scDrawHex(c);
  scDrawMsg(c);
}
// what never moves (the sky, the pines, the abbey, the snow and the chalk) is drawn once into a canvas of its own
// (built again for another pixel density, or another match's board: G.sign, the one thing of a match's drawn into it)
function scDrawBack(c, dens) {
  const k = Math.min(3, dens * 1.6), key = `${k}|${(G && G.sign) || ''}`;
  if (SCT.bgKey !== key) {
    const cv = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(Math.round(960 * k), Math.round(600 * k)) : Object.assign(document.createElement('canvas'), { width: Math.round(960 * k), height: Math.round(600 * k) });
    const b = cv.getContext('2d'); b.setTransform(k, 0, 0, k, 0, 0); scDrawBank(b); scDrawPitch(b);
    SCT.bg = cv; SCT.bgKey = key;
  }
  c.drawImage(SCT.bg, 0, 0, 960, 600);
}
// the Pitch's ways (15-ground.js): the snow lying, the drifts as soft white banks, the ice as a pale blue sheen
function scDrawGround(c) {
  const D = G.ground;
  c.save();
  if (D.lay > .02) { scPitchPath(c, 0); c.fillStyle = `rgba(255,255,255,${Math.min(.35, D.lay * .35)})`; c.fill(); }
  for (const z of D.ice) {
    if (z.g < .05) continue;
    const s = scScr(z.x, z.y), on = z.g >= SC_GND.iceAt, rx = z.r * SC_PX * s.k, ry = z.r * SC_PY;
    c.fillStyle = on ? `rgba(150,205,240,${.3 + .35 * Math.min(1, z.g)})` : `rgba(170,210,235,${z.g * .5})`;
    c.beginPath(); c.ellipse(s.x, s.y, rx, ry, 0, 0, Math.PI * 2); c.fill();
    if (on) { c.strokeStyle = 'rgba(235,250,255,.8)'; c.lineWidth = 1.2; c.beginPath(); c.ellipse(s.x - rx * .2, s.y - ry * .25, rx * .45, ry * .25, -.3, 0, Math.PI); c.stroke(); }
  }
  for (const z of D.drift) {
    if (z.d < .03) continue;
    const s = scScr(z.x, z.y), rx = z.rx * SC_PX * s.k, ry = z.ry * SC_PY;
    for (const [m, a] of [[1.25, .35], [1, 1]]) { c.fillStyle = `rgba(255,255,255,${(.2 + .65 * z.d) * a})`; c.beginPath(); c.ellipse(s.x, s.y - ry * .15 * z.d, rx * m, ry * m * (.6 + .5 * z.d), 0, 0, Math.PI * 2); c.fill(); }
    c.strokeStyle = `rgba(150,175,195,${.25 * z.d})`; c.lineWidth = 1; c.beginPath(); c.ellipse(s.x, s.y + ry * .2, rx, ry * .5, 0, 0, Math.PI); c.stroke();
  }
  c.restore();
}
// the snow falling over the pitch, as heavy as it is, and a panel naming it
function scDrawSnow(c) {
  const D = G.ground, n = Math.round(D.fall * 160);
  c.save(); c.fillStyle = 'rgba(255,255,255,.85)';
  for (let i = 0; i < n; i++) { const a = (i * 97.13) % 1, b = (i * 57.31) % 1, x = ((a * 960 + Math.sin(SCT.t * .8 + i) * 18) % 960 + 960) % 960, y = 64 + ((b * 536 + SCT.t * (40 + (i % 5) * 12)) % 536); c.beginPath(); c.arc(x, y, 1.2 + (i % 3) * .6, 0, Math.PI * 2); c.fill(); }
  const ice = D.ice.filter(z => z.g >= SC_GND.iceAt).length, w = `${scSnowWord()[0].toUpperCase()}${scSnowWord().slice(1)}${ice ? ` · ice: ${ice} patch${ice > 1 ? 'es' : ''}` : ''}`;
  c.font = `700 12px ${SC_FONT}`; const tw = c.measureText(w).width + 16;
  rr(c, 480 - tw / 2, 70, tw, 18, 9); c.fillStyle = 'rgba(13,9,7,.75)'; c.fill();
  txt(c, w, 480, 83, `700 12px ${SC_FONT}`, D.fall > .5 ? '#ffffff' : '#cfe6f5', 'center');
  c.restore();
}
function scDrawBank(c) {
  const sky = c.createLinearGradient(0, 64, 0, 170); sky.addColorStop(0, '#1b2a3a'); sky.addColorStop(1, '#5a7488');
  c.fillStyle = sky; c.fillRect(0, 64, 960, 110);
  // the abbey on its hill, its bell tower lit
  c.fillStyle = '#26323e'; c.beginPath(); c.moveTo(560, 160); c.lineTo(600, 120); c.lineTo(700, 118); c.lineTo(760, 160); c.closePath(); c.fill();
  c.fillStyle = '#1a232c'; c.fillRect(620, 96, 70, 40); c.fillRect(640, 70, 22, 30); c.beginPath(); c.moveTo(636, 72); c.lineTo(651, 52); c.lineTo(666, 72); c.closePath(); c.fill();
  c.fillStyle = '#f0c060'; c.fillRect(647, 80, 8, 10); c.fillRect(630, 108, 7, 9); c.fillRect(674, 108, 7, 9);
  // the pines, two rows
  for (let row = 0; row < 2; row++) for (let i = 0; i < 26; i++) {
    const x = i * 38 + (row ? 19 : 0) - 10, h = 40 + ((i * 37 + row * 11) % 22), y = 168 + row * 8;
    c.fillStyle = row ? '#1f3a33' : '#284a40'; c.beginPath(); c.moveTo(x, y - h); c.lineTo(x - 15, y); c.lineTo(x + 15, y); c.closePath(); c.fill();
    c.fillStyle = 'rgba(235,244,248,.85)'; c.beginPath(); c.moveTo(x, y - h); c.lineTo(x - 6, y - h + 14); c.lineTo(x + 6, y - h + 14); c.closePath(); c.fill();
  }
  const snow = c.createLinearGradient(0, 170, 0, 600); snow.addColorStop(0, '#dfe9ef'); snow.addColorStop(1, '#b9cad6');
  c.fillStyle = snow; c.fillRect(0, 172, 960, 428);
}
// the pitch's outline (m yards in) as a path
function scPitchPath(c, m) {
  const L0 = SC_RULES.len, hw = SC_RULES.wid / 2, a = scScr(-m, -hw - m), b = scScr(L0 + m, -hw - m), d = scScr(L0 + m, hw + m), e = scScr(-m, hw + m);
  c.beginPath(); c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); c.lineTo(d.x, d.y); c.lineTo(e.x, e.y); c.closePath();
}
function scLine(c, pts) { c.beginPath(); pts.forEach(([x, y], i) => { const p = scScr(x, y); i ? c.lineTo(p.x, p.y) : c.moveTo(p.x, p.y); }); c.stroke(); }
function scDrawPitch(c) {
  const R0 = SC_RULES, L0 = R0.len, hw = R0.wid / 2;
  // the packed snow, a little darker in stripes where it was rolled
  scPitchPath(c, 2); c.fillStyle = 'rgba(160,184,200,.35)'; c.fill();
  scPitchPath(c, 0); c.fillStyle = '#eef4f7'; c.fill();
  c.save(); scPitchPath(c, 0); c.clip();
  for (let i = 0; i < 10; i++) { if (i % 2) continue; const a = scScr(i * 10, -hw), b = scScr(i * 10 + 10, -hw), d = scScr(i * 10 + 10, hw), e = scScr(i * 10, hw); c.fillStyle = 'rgba(190,210,224,.28)'; c.beginPath(); c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); c.lineTo(d.x, d.y); c.lineTo(e.x, e.y); c.closePath(); c.fill(); }
  c.restore();
  c.strokeStyle = 'rgba(58,120,200,.9)'; c.lineWidth = 2; c.lineJoin = 'round';
  scPitchPath(c, 0); c.stroke();
  scLine(c, [[L0 / 2, -hw], [L0 / 2, hw]]);
  const ring = (cx, cy, r, a0, a1) => { const pts = []; for (let k = 0; k <= 40; k++) { const a = a0 + (a1 - a0) * k / 40; pts.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]); } scLine(c, pts); };
  ring(L0 / 2, 0, R0.circle, 0, Math.PI * 2);
  for (const e of [0, 1]) {
    const gx = e ? L0 : 0, s = e ? -1 : 1, bw = R0.box.w / 2, sw = R0.six.w / 2;
    scLine(c, [[gx, -bw], [gx + s * R0.box.d, -bw], [gx + s * R0.box.d, bw], [gx, bw]]);
    scLine(c, [[gx, -sw], [gx + s * R0.six.d, -sw], [gx + s * R0.six.d, sw], [gx, sw]]);
    // the arc outside the box, ten yards from the spot
    const sx = gx + s * R0.spot, a = Math.acos((R0.box.d - R0.spot) / R0.circle);
    ring(sx, 0, R0.circle, e ? Math.PI - a : -a, e ? Math.PI + a : a);
    const p = scScr(sx, 0); c.fillStyle = 'rgba(58,120,200,.9)'; c.beginPath(); c.ellipse(p.x, p.y, 2.5, 1.8, 0, 0, Math.PI * 2); c.fill();
  }
  const m = scScr(L0 / 2, 0); c.fillStyle = 'rgba(58,120,200,.9)'; c.beginPath(); c.ellipse(m.x, m.y, 3, 2, 0, 0, Math.PI * 2); c.fill();
  // the stove by the far touchline, and the bench beside it
  const st = scScr(L0 / 2 + 8, -hw - 4);
  c.fillStyle = '#5a4030'; c.fillRect(st.x - 46, st.y - 6, 34, 6);
  c.fillStyle = '#26201c'; rr(c, st.x - 8, st.y - 18, 16, 18, 3); c.fill(); c.fillRect(st.x - 2, st.y - 34, 4, 16);
  c.fillStyle = '#ff9a3a'; c.fillRect(st.x - 4, st.y - 10, 8, 5);
  c.save(); c.font = `800 10px ${SC_FONT}`; c.textAlign = 'center'; c.fillStyle = 'rgba(40,60,80,.65)'; try { c.letterSpacing = '3px'; } catch (e) {} c.fillText(G.sign || 'THE HOARFROST PITCH', SC_X0, scScr(L0 / 2, hw).y + 22); c.restore();
}
// the stove's smoke, live
function scDrawSmoke(c) {
  const st = scScr(SC_RULES.len / 2 + 8, -SC_RULES.wid / 2 - 4);
  c.save();
  for (let i = 0; i < 6; i++) { const u = ((SCT.t * .35 + i / 6) % 1), x = st.x + Math.sin(u * 5 + i) * 6 + u * 14, y = st.y - 36 - u * 46; c.globalAlpha = (1 - u) * .45; c.fillStyle = '#c9d3da'; c.beginPath(); c.arc(x, y, 4 + u * 9, 0, Math.PI * 2); c.fill(); }
  c.restore();
}
// a goal: the net behind (back) and the frame in front, standing up off the snow; the net ripples after a goal
function scDrawGoal(c, end, back) {
  const gx = end ? SC_RULES.len : 0, s = end ? 1 : -1, hw = SC_RULES.goal / 2, H = SC_BAR, D = 2.2;
  const shake = GD.net && GD.net.end === end ? Math.max(0, 1 - (SCT.t - (GD.net.at == null ? (GD.net.at = SCT.t) : GD.net.at)) * 1.2) : 0;
  c.save();
  if (back) {
    const p = (x, y, z) => scScr(x, y, z);
    const a = p(gx, -hw, H), b = p(gx + s * D, -hw, H * .7), d = p(gx + s * D, hw, H * .7), e = p(gx, hw, H), f = p(gx + s * D, hw, 0), g = p(gx + s * D, -hw, 0);
    c.fillStyle = 'rgba(255,255,255,.35)'; c.beginPath(); c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); c.lineTo(d.x, d.y); c.lineTo(e.x, e.y); c.closePath(); c.fill();
    c.beginPath(); c.moveTo(b.x, b.y); c.lineTo(g.x, g.y); c.lineTo(f.x, f.y); c.lineTo(d.x, d.y); c.closePath(); c.fill();
    c.strokeStyle = 'rgba(120,140,160,.6)'; c.lineWidth = .7;
    for (let k = 0; k <= 8; k++) { const y = -hw + k * hw / 4, t = p(gx + s * D, y, H * .7), u = p(gx + s * D, y, 0); c.beginPath(); c.moveTo(t.x + Math.sin(SCT.t * 30 + k) * shake * 2, t.y); c.lineTo(u.x, u.y); c.stroke(); }
    c.restore(); return;
  }
  const lp = scScr(gx, -hw), rp = scScr(gx, hw), lt = scScr(gx, -hw, H), rt = scScr(gx, hw, H);
  c.strokeStyle = '#17100e'; c.lineWidth = 4.5; c.lineCap = 'round'; c.beginPath(); c.moveTo(lp.x, lp.y); c.lineTo(lt.x, lt.y); c.lineTo(rt.x, rt.y); c.lineTo(rp.x, rp.y); c.stroke();
  c.strokeStyle = '#f6f2e6'; c.lineWidth = 2.5; c.stroke();
  c.restore();
}
// by hand, while you hold a pass: the runs your teammates are making, sooner for a passer with more vision
function scDrawRuns(c) {
  if (!scHandsOn() || !GD.hold) return;
  const h = scHand(); if (h < 0) return;
  const p = L.pl[h], late = (1 - p.r.vision / SC_RCAP) * .8;
  c.save(); c.setLineDash([5, 5]); c.lineWidth = 1.5; c.strokeStyle = 'rgba(40,90,170,.45)';
  for (const k in L.runs) { const R0 = L.runs[k], q = L.pl[k]; if (!q || q.side !== p.side || L.t - (R0.t0 || 0) < late) continue; const a = scScr(q.x, q.y), b = scScr(R0.x, R0.y); c.beginPath(); c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); c.stroke(); }
  c.restore();
}
// a slide or a fall: low, legs out
const SC_DOWN = { drop: 4, lean: .9, legL: { a: 1.1, lift: .3 }, legR: { a: -.5, lift: 0 } };
const SC_KICK = { lean: -.15, legR: { a: -1, lift: .35 }, legL: { a: .15, lift: 0 } }, SC_WIND = { lean: .1, legR: { a: .7, lift: .25 }, legL: { a: -.1, lift: 0 } };
function scKeeperTeam(s) { const T = G.teams[s]; return { color: s ? '#4ab86a' : '#e0c23a', light: '#1c1612', short: T.short, shade: !!T.shade }; }
function scDrawPlayers(c) {
  const h = scHand(), me = scHandsOn() && (GD.ph === 'live' || GD.ph === 'take' || GD.ph === 'set') ? scMe() : -1, U = GD.ph === 'so' ? GD.so.cur : null;
  const list = L.pl.map((p, i) => ({ p, i })).filter(o => !o.p.off).sort((a, b) => a.p.y - b.p.y);
  for (const { p, i } of list) {
    let x = p.x, y = p.y;
    // (in the shoot-out the keeper dives: early from the start of the run-up, late as it's struck)
    if (U && U.k && i === U.g) { const go = clamp((GD.t - (U.k.early ? 0 : .3)) / .35, 0, 1), d = scAimNum(U.k.dive); y += d * 2.6 * go; }
    const s = scScr(x, y), k = s.k, T = scIsGk(p) ? scKeeperTeam(p.side) : G.teams[p.side], sp = hyp(p.vx, p.vy), down = p.act === 'slide' || p.act === 'down';
    c.save(); c.fillStyle = 'rgba(40,60,80,.22)'; c.beginPath(); c.ellipse(s.x, s.y, 9 * k, 3 * k, 0, 0, Math.PI * 2); c.fill(); c.restore();
    if (i === h) { c.save(); c.strokeStyle = G.teams[p.side].color; c.lineWidth = 2.5; c.beginPath(); c.ellipse(s.x, s.y, 13 * k, 5 * k, 0, 0, Math.PI * 2); c.stroke(); c.restore(); }
    if (i === me) { c.save(); c.strokeStyle = '#d8a400'; c.lineWidth = 2; c.setLineDash([4, 3]); c.beginPath(); c.ellipse(s.x, s.y, 16 * k, 6 * k, 0, 0, Math.PI * 2); c.stroke(); c.setLineDash([]); const ty = s.y - 46 * k + Math.sin(SCT.t * 5) * 2; c.fillStyle = '#ffd23a'; c.strokeStyle = '#17100e'; c.lineWidth = 1.2; c.beginPath(); c.moveTo(s.x - 5, ty); c.lineTo(s.x + 5, ty); c.lineTo(s.x, ty + 7); c.closePath(); c.fill(); c.stroke(); c.restore(); }
    // (a power going: a gold ring round whoever cast it, thicker and pulsing for an ultimate; a curse: a violet ring, and its name)
    if (G.powers) scDrawAura(c, p, i, s, k);
    // (a kick: the leg swings through; a keeper wears gloves; nobody else carries anything)
    const kick = p.act === 'shoot' || p.act === 'pass' ? SC_KICK : p.act === 'wind' ? SC_WIND : null;
    drawFig(c, p.kind, s.x, s.y, 34 * k, T, { num: p.num, run: sp > .8 && !kick ? p.run || 0 : 0, flip: p.fx < 0, mitt: scIsGk(p), lift: p.act === 'save' ? 4 : 0, alpha: p.stun > 0 && !down ? .85 : 1, pose: down ? SC_DOWN : kick || undefined });
  }
}
function scDrawAura(c, p, i, s, k) {
  const on = G.fxs.filter(e => e.i === i && e.ri === p.ri), cu = (G.curses || []).find(e => e.i === i && e.ri === p.ri);
  if (on.length) { const ult = on.some(e => e.k === 'ult'), pu = 1 + Math.sin(SCT.t * 7) * .12; c.save(); c.strokeStyle = ult ? '#e8b8ff' : '#ffd86a'; c.lineWidth = ult ? 4 : 2.5; c.globalAlpha = .85; c.beginPath(); c.ellipse(s.x, s.y, 18 * k * pu, 7 * k * pu, 0, 0, Math.PI * 2); c.stroke(); c.restore(); }
  if (cu) { c.save(); c.strokeStyle = '#a070e0'; c.lineWidth = 2; c.setLineDash([2, 3]); c.beginPath(); c.ellipse(s.x, s.y, 15 * k, 6 * k, 0, 0, Math.PI * 2); c.stroke(); c.setLineDash([]); c.restore(); txt(c, cu.w, s.x, s.y - 50 * k, `700 ${Math.round(10 * Math.max(.8, k))}px ${SC_FONT}`, '#d8b8ff', 'center'); }
}
// what is going now, under the scoreboard: each power with the seconds it has left, by side
function scDrawPowers(c) {
  if (!G.powers || !G.fxs.length || GD.ph === 'over') return;
  const n = [0, 0];
  for (const e of G.fxs) {
    const T = G.teams[e.side], w = `${e.k === 'ult' ? '★' : '✦'} ${e.n} ${Math.ceil(e.t)}s`; c.font = `700 12px ${SC_FONT}`;
    const tw = c.measureText(w).width + 14, x = e.side ? 940 - tw - n[1] : 20 + n[0], y = 70; n[e.side] += tw + 6;
    c.save(); rr(c, x, y, tw, 18, 9); c.fillStyle = 'rgba(13,9,7,.8)'; c.fill(); c.strokeStyle = e.k === 'ult' ? '#e8b8ff' : T.color; c.lineWidth = 1.5; c.stroke(); c.restore();
    txt(c, w, x + tw / 2, y + 13, `700 12px ${SC_FONT}`, e.k === 'ult' ? '#e8b8ff' : '#ffe9a8', 'center');
  }
}
function scDrawBall(c) {
  if (GD.ph === 'over' || GD.ph === 'break') return;
  const B = L.ball; let x = B.x, y = B.y, z = B.z;
  // (a shoot-out kick: the ball flies to its corner, over the bar or wide when it misses)
  const U = GD.ph === 'so' ? GD.so.cur : null;
  if (U && U.k) { const u = clamp(GD.t / .55, 0, 1), sp = scSoSpot(), ay = scAimNum(U.k.aim) * 2.9, miss = U.k.res === 'miss'; x = lerp(sp.x, SC_RULES.len + (miss ? 1.5 : .4), u); y = lerp(0, miss && U.k.pow !== 'blast' ? ay * 1.8 : U.k.res === 'save' ? ay * .9 : ay, u); z = lerp(.1, miss && U.k.pow === 'blast' ? SC_BAR + 1.5 : U.k.res === 'save' ? 1 : .9, u); }
  const g = scScr(x, y), b = scScr(x, y, z), r = 3.6 * g.k;
  c.save();
  c.fillStyle = `rgba(40,60,80,${clamp(.35 - z * .04, .1, .35)})`; c.beginPath(); c.ellipse(g.x, g.y + 1, r * (1 + z * .05), r * .45, 0, 0, Math.PI * 2); c.fill();
  if (B.st === 'free' && hyp(B.vx, B.vy) > 18) { c.strokeStyle = 'rgba(60,80,100,.25)'; c.lineWidth = 3; c.lineCap = 'round'; c.beginPath(); c.moveTo(b.x, b.y); c.lineTo(b.x - B.vx * .9, b.y - B.vy * .6); c.stroke(); }
  c.fillStyle = '#fbfaf4'; c.strokeStyle = '#17100e'; c.lineWidth = 1.2; c.beginPath(); c.arc(b.x, b.y, r, 0, Math.PI * 2); c.fill(); c.stroke();
  c.fillStyle = '#2a2a2a'; c.beginPath(); c.arc(b.x + r * .2, b.y - r * .1, r * .38, 0, Math.PI * 2); c.fill();
  c.restore();
}
// by hand: the wind-up's bar and the corner it's going for; a through ball held, where it will go
function scDrawCues(c) {
  if (!scHandsOn()) return;
  const M = GD.meter;
  if (M && L.pl[M.i]) {
    const p = L.pl[M.i], s = scScr(p.x, p.y), u = clamp(M.t / SC_HANDS.full, 0, 1), x = s.x + 16, y = s.y - 40, H = 32;
    c.save(); rr(c, x, y, 7, H, 3); c.fillStyle = 'rgba(13,9,7,.8)'; c.fill();
    c.fillStyle = u < .6 ? '#bfe8a8' : u < .9 ? '#ffd08a' : '#ff8a6a'; c.fillRect(x + 1.5, y + H - 1.5 - (H - 3) * u, 4, (H - 3) * u);
    const aim = scAimOf(p.side), gx = scGoalX(p.side), q = scScr(gx, aim * scDir(p.side) * 2.9, 1.2);
    c.strokeStyle = '#d8a400'; c.lineWidth = 2; c.beginPath(); c.arc(q.x, q.y, 5, 0, Math.PI * 2); c.stroke(); c.restore();
  }
  if (GD.hold && GD.hold.t >= SC_HANDS.tap) {
    const p = L.pl[GD.hold.i], [a, b, full] = SC_HANDS.through, lead = a + (b - a) * clamp(GD.hold.t / full, 0, 1), q = scScr(p.x + scDir(p.side) * lead, p.y);
    c.save(); c.strokeStyle = 'rgba(216,164,0,.8)'; c.lineWidth = 2; c.setLineDash([3, 3]); c.beginPath(); c.ellipse(q.x, q.y, 9, 4, 0, 0, Math.PI * 2); c.stroke(); c.restore();
  }
}
// a big moment in big letters on the pitch, for a moment; and at the end, the final
const SC_BIG = { goal: ['GOAL!', '#ffd08a', 1.8], penalty: ['PENALTY', '#ff8a6a', 1.4], offside: ['OFFSIDE', '#ffd08a', 1.1], red: ['RED CARD', '#ff6a5a', 1.5], saved: ['SAVED', '#bfe0ff', 1], miss: ['MISSED', '#ff8a6a', 1] };
function scDrawBig(c) {
  let word = null, col = '#ffd08a', sub = '', al = 1, sc = 1;
  if (GD.ph === 'over' && G.yard) { word = 'PRACTICE'; sub = scYardText(); }
  else if (GD.ph === 'over') { const S = scShownScore(); word = 'FULL TIME'; sub = `${G.teams[0].name} ${S[0]}, ${G.teams[1].name} ${S[1]}${G.over && G.over.by === 'so' ? ` (${G.over.so[0]}-${G.over.so[1]} on penalties)` : G.over && G.over.by === 'golden' ? ' (golden goal)' : ''}`; }
  else if (GD.ph === 'break') { word = G.half === 2 ? 'HALF TIME' : 'EXTRA TIME'; if (G.half === 3) sub = 'The next goal wins.'; }
  else if (GD.ph === 'so' && !GD.so.cur && !G.so.kicks[0].length) { word = 'PENALTIES'; sub = 'Five each, then one each until it is settled.'; }
  else if (GD.big && (SC_BIG[GD.big.k] || GD.big.w)) {
    if (GD.big.at == null) GD.big.at = SCT.t;
    // (a power's name, or an ultimate's: 13-powers.js)
    const [w, cl, len] = GD.big.w ? [String(GD.big.w).toUpperCase(), GD.big.k === 'ult' ? '#e8b8ff' : '#bfe8a8', GD.big.k === 'ult' ? 1.6 : 1.1] : SC_BIG[GD.big.k], a = SCT.t - GD.big.at; if (a > len) { GD.big = null; return; }
    word = w; col = cl; al = Math.min(1, a * 5, (len - a) * 2.5); sc = 1 + Math.max(0, .25 - a) * 1.6;
  }
  if (!word) return;
  c.save(); c.globalAlpha = al; c.translate(480, 320); c.scale(sc, sc);
  c.font = `900 50px ${SC_FONT}`; c.textAlign = 'center'; c.lineJoin = 'round';
  c.lineWidth = 8; c.strokeStyle = 'rgba(12,10,9,.85)'; c.strokeText(word, 0, 0); c.fillStyle = col; c.fillText(word, 0, 0);
  if (sub) { c.font = `700 22px ${SC_FONT}`; c.lineWidth = 5; c.strokeText(sub, 0, 32); c.fillStyle = '#f3ead6'; c.fillText(sub, 0, 32); }
  c.restore();
}
function scDrawHud(c) {
  c.fillStyle = '#0d0907'; c.fillRect(0, 0, 960, 64);
  const F = (n, w) => `${w} ${n}px ${SC_FONT}`, dim = 'rgba(243,234,214,.62)', live = GD.ph !== 'over';
  for (const s of [0, 1]) {
    const T = G.teams[s], al = s ? 'right' : 'left', X = x => s ? 960 - x : x, has = live && G.poss === s && GD.ph === 'live';
    c.fillStyle = T.color; c.fillRect(s ? 930 : 20, 10, 10, 44);
    let name = T.name; c.font = F(19, 800); while (name.length > 4 && c.measureText(name).width > 250) name = name.slice(0, -2).trimEnd() + '…';
    txt(c, name, X(40), 28, F(19, 800), '#f3ead6', al);
    txt(c, `Shots ${G.shots[s]} · on target ${G.sot[s]}${G.on[s] < 11 ? ` · ${G.on[s]} men` : ''}`, X(40), 49, F(12, 600), G.on[s] < 11 ? '#ffb070' : dim, al);
    txt(c, String(scShownScore()[s]), X(398), 47, F(40, 900), has ? T.light || '#fff' : '#f3ead6', 'center');
    if (has) { c.fillStyle = T.color; c.fillRect(X(398) - 16, 53, 32, 4); }
    // (the powers: flow, a pip a point, and the terrace's song, to the mark the ultimate takes)
    if (G.powers && G.powSides[s]) {
      const W = 150, x0 = s ? 960 - 40 - W : 40;
      for (let k = 0; k < SC_FLOW.max; k++) { const f = clamp(G.flow[s] - k, 0, 1); c.fillStyle = 'rgba(243,234,214,.15)'; c.fillRect(x0 + k * (W / SC_FLOW.max), 54, W / SC_FLOW.max - 2, 3); if (f > 0) { c.fillStyle = '#7ec8ff'; c.fillRect(x0 + k * (W / SC_FLOW.max), 54, (W / SC_FLOW.max - 2) * f, 3); } }
      c.fillStyle = 'rgba(243,234,214,.15)'; c.fillRect(x0, 59, W, 3); c.fillStyle = G.ultUsed[s] ? 'rgba(232,184,255,.35)' : G.song[s] >= SC_SONG.ult ? '#e8b8ff' : '#ffd86a'; c.fillRect(x0, 59, W * G.song[s] / SC_SONG.max, 3);
      c.fillStyle = '#f3ead6'; c.fillRect(x0 + W * SC_SONG.ult / SC_SONG.max, 58, 1.5, 5);
    }
  }
  c.save(); rr(c, 430, 6, 100, 54, 6); c.fillStyle = '#1c1512'; c.fill(); c.restore();
  const so = GD.ph === 'so' || !!G.so;
  txt(c, scPeriodName(), 480, 21, F(11, 700), dim, 'center');
  txt(c, so ? `${scSoGoals()[0]}–${scSoGoals()[1]}` : scClockText(), 480, 42, F(21, 900), '#ffd08a', 'center');
  // the move: the passes strung together by the side on the ball, a pip each
  const mv = L.move, n = mv && mv.side === G.poss && !so ? mv.n : 0;
  txt(c, n ? `Move: ${n} pass${n > 1 ? 'es' : ''}` : 'Move: –', 480, 56, F(10, 700), n >= 3 ? '#bfe8a8' : dim, 'center');
}
function scDrawMsg(c) {
  c.save(); rr(c, 120, 556, 720, 32, 6); c.fillStyle = 'rgba(13,9,7,.84)'; c.fill(); c.restore();
  let m = GD.msg || ''; c.font = `600 17px ${SC_FONT}`; while (m.length > 12 && c.measureText(m).width > 700) m = m.slice(0, -2).trimEnd() + '…';
  txt(c, m, 480, 578, `600 17px ${SC_FONT}`, '#f3ead6', 'center');
}
