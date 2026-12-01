/* The Hoarfrost Pitch in the Umbral (issue #122, phase 11), as the Lists' 15-umbral.js and the rink's 16-umbral.js: the
   Lich, the hexes, and a player's own ultimate. Nothing here runs unless a match asks for it: with no hexes, no Lich and
   no player's own ultimate, the engine plays exactly as before (same seed, same match).
   The Lich (opts.skill 3 for a side). Its side's G.skill stays 2, an Archmage's, so every table read by skill keeps its
   three rows; G.lich[s] = 1 marks it (plain JSON, kept with the match). It chooses as an Archmage does (SC_LICH, through
   06-cpu.js's scCpu, is an Archmage's row: a sharper row of its own, and reading your side more often, both measured
   worse than the Archmage's with powers on), and its side plays with surer feet and hands (SC_LICH.fx, merged into
   the effects all match: shots on target more often, passes harder to cut out, its keeper a little surer), as the
   Lists' Lich rides with surer hands; on top of an Archmage's own sharper play (SC_SKILL_FX[2], phase 12), which every
   side of G.skill 2 has, the Lich's too.
   Hexes (opts.hexes: ids in SC_HEX; G.hex = { ids, on }, plain JSON, so a kept match keeps them). Each works against one
   side, G.hex.on (opts.hexOn, 0 by default: yours), merged into the effects every part reads (scFxNow: scHexFx), so
   Play, Manage, the CPU and Simulate all play with them:
     gravecold    Grave Cold: that side's players tire SC_HEX.gravecold.tire times as fast
     blindref     The Blind Referee: that side's tackles are fouls SC_HEX.blindref.foul times as often
     shroudgoal   The Shrouded Goal: that side's shots go in SC_HEX.shroudgoal.save less (the other side's keeper)
     graveturf    The Grave Turf: that side's passes are cut out SC_HEX.graveturf.cut more
   The hexes are named before the kick-off (the status line) and on the pitch all match, under the scoreboard.
   A player's own ultimate (a roster member sent with { ult: id }, an id in SC_ULT_OWN): cast in place of their kind's.
   The Rimed Pitch's champion brings one; so does the champion redeemed after the Seal.
   An umbral form (a team sent with shade: 1, 04-teams.js keeps it): that side's players are drawn in shadow
   (src/figures/figures.js), the keeper too. opts.sign names the ground on the board behind the far touchline (G.sign). */
// (an Archmage's choices, and its side's surer feet and hands all match, as the Lists' Lich rides with surer hands: raw,
// in the effects)
const SC_LICH = Object.assign({}, SC_CPU[2], { fx: { aim: .06, safe: -.06, save: .05 } });
// (an Archmage's side plays a little sharper than a Knight's, the Lich's included: phase 12, when with powers on an
// Archmage's choices alone beat a Knight's no more than a Knight's did)
const SC_SKILL_FX = { 2: { aim: .02, safe: -.02, save: .02 } };
const SC_HEX = {
  gravecold: { n: 'Grave Cold', d: 'The cold of the dark pitch gets into your legs: your players tire 30% faster.', tire: 1.3 },
  blindref: { n: 'The Blind Referee', d: 'The referee sees only what they want: your tackles are called as fouls nearly twice as often.', foul: 1.8 },
  shroudgoal: { n: 'The Shrouded Goal', d: 'A shroud hangs in their goalmouth: your shots go in less.', save: .06 },
  graveturf: { n: 'The Grave Turf', d: 'The ball dies on the dead grass: your passes are cut out more.', cut: .06 },
};
// a player's own ultimate (the Nadir champion's), apart from the kinds' SC_ULT
const SC_ULT_OWN = {
  whiteoutsc: scUl('whiteoutsc', 'The White-Out', 'A white-out comes down over their goal: their keeper can barely see, your shots are harder to keep out, and the striker who called it runs through anything.', { blind: .5, shot: .06 }, { guard: -1.2, spd: 1.1 }),
};
for (const id in SC_ULT_OWN) SC_ULT_BY[id] = SC_ULT_OWN[id];
const SC_W16 = { start: scStart };
scStart = function (opts) {
  const o = opts || {}, sk = Array.isArray(o.skill) ? o.skill : [o.skill, o.skill], lich = [0, 1].map(s => +sk[s] === 3 ? 1 : 0);
  const g = SC_W16.start(lich[0] || lich[1] ? Object.assign({}, o, { skill: sk.map(k => +k === 3 ? 2 : k) }) : o);
  if (!G || G.yard) return g;
  if (lich[0] || lich[1]) { G.lich = lich; scFxNow(); }
  // (the ground's name on the board behind the far touchline: the Rimed Pitch's, not the Hoarfrost's)
  if (typeof o.sign === 'string' && o.sign) G.sign = o.sign.toUpperCase().slice(0, 32);
  const hx = (Array.isArray(o.hexes) ? o.hexes : []).filter((k, i, a) => scOwn(SC_HEX, k) && a.indexOf(k) === i);
  if (hx.length) { G.hex = { ids: hx, on: o.hexOn === 1 ? 1 : 0 }; scFxNow(); GD.msg = `${GD.msg} Hexes on ${G.teams[G.hex.on].name}: ${scHexNames()}.`; }
  return g;
};
const scHexHas = id => !!(G && G.hex && G.hex.ids.includes(id));
const scHexNames = () => G && G.hex ? G.hex.ids.map(k => SC_HEX[k].n).join(', ') : '';
const scHexLine = () => G && G.hex && G.teams ? `Hexes on ${G.teams[G.hex.on].short || G.teams[G.hex.on].name}: ${scHexNames()}` : '';
// the Lich's sharper feet and hands, then the hexes, into the effects (raw, not a power's strength): a hex against
// G.hex.on, or for the other side against it
function scHexFx() {
  for (const s of [0, 1]) { const X = SC_SKILL_FX[G.skill[s]]; if (X) for (const k in X) SC_FXS[s][k] += X[k]; }
  if (G.lich) for (const s of [0, 1]) if (G.lich[s]) for (const k in SC_LICH.fx) SC_FXS[s][k] += SC_LICH.fx[k];
  if (!G.hex) return;
  const on = G.hex.on, F = SC_FXS[on], O = SC_FXS[1 - on], H = SC_HEX;
  if (scHexHas('gravecold')) F.tire *= H.gravecold.tire;
  if (scHexHas('blindref')) F.foul *= H.blindref.foul;
  if (scHexHas('shroudgoal')) O.save += H.shroudgoal.save;
  if (scHexHas('graveturf')) O.cut += H.graveturf.cut;
}
// the hexes on the pitch, under the scoreboard (08-draw.js calls it)
function scDrawHex(c) {
  if (!G.hex || GD.ph === 'over') return;
  const w = scHexLine(); c.font = `700 12px ${SC_FONT}`; const tw = c.measureText(w).width + 16, y = G.ground ? 92 : 70;
  c.save(); rr(c, 480 - tw / 2, y, tw, 18, 9); c.fillStyle = 'rgba(30,18,44,.85)'; c.fill(); c.strokeStyle = '#a080d0'; c.lineWidth = 1; c.stroke(); c.restore();
  txt(c, w, 480, y + 13, `700 12px ${SC_FONT}`, '#d8c8ff', 'center');
}
