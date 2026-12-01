/* The Hoarfrost Pitch: gear and potions (issue #122, phase 7), by #61's conventions; the Realm's side is
   w166-pitchkit.js.
   Gear: a player may wear one piece. A roster player sent with { gear: { id, name, fx } } keeps its name (gear) and the
   effects the engine reads (gx); the player's own ratings never change. What gx may hold: grip (spiked boots: they get
   going this much quicker, and turn as much tighter at speed; phase 8's ice reads it too), touch (taken off the odds
   of a poor first touch), hands (in goal: added to the odds of holding a save, and a little off the odds of a shot
   beating them), knock (shin guards: the knock a tackle that takes the ball off them gives them is this much shorter), nerve (added to
   the kind's nerve under pressure, 10-squad.js), late (from the hour on, they tire this much slower).
   Potions (SC_POTIONS): at a stoppage (a whistle, the restart being set, half time), one a side a stoppage
   (GD.potUsed). G.bags = [bag or null, ...] by side: a null bag is kept by the page (the Realm keeps yours and takes
   each one out as you give it), and a bag here ({ id: n }) is the CPU's, given by its coach at its skill at each
   whistle (scCpuPotion). Every use goes in G.pots ({ side, id, ri, min, why }) and the line under the pitch. What each
   does, all plain data in G: draught (the Stamina Draught): one player gets SC_POTIONS.draught.rest of their stamina
   back; sctonic (a Steadying Tonic): no pressure on the side for SC_POTIONS.sctonic.mins minutes of play (G.tonic: the
   minute it wears off; a shoot-out clears it, and the grease); sccider (Hogline's Hot Cider): at half time only, one player's legs all back; scgrease (Boot Grease):
   every first touch on the side sure for SC_POTIONS.scgrease.secs seconds of play (G.grease: when it wears off). */
const SC_POTIONS = {
  draught: { n: 'Stamina Draught', one: true, rest: .4, desc: 'One tired player gets two fifths of their stamina back.' },
  sctonic: { n: 'Steadying Tonic', mins: 12, desc: 'No pressure on your side for twelve minutes of play: no nerves late on or in extra time (it wears off as a shoot-out starts).' },
  sccider: { n: 'Hogline\'s Hot Cider', one: true, desc: 'At half time only: one player gets all their legs back.' },
  scgrease: { n: 'Boot Grease', secs: 60, desc: 'For a minute of play, every first touch on your side is sure.' },
};
// a CPU coach gives a potion worth this much (by skill: a Squire, now and then, whatever comes first)
const SC_KIT = { take: [99, 4, 3], squire: .25, handsQ: .15 };
const SC_GX0 = Object.freeze({});
function scGx(fx) { if (!fx || typeof fx !== 'object') return null; const o = JSON.parse(JSON.stringify(fx)); delete o.r; return Object.keys(o).length ? o : null; }
const scGxOf = p => { if (!p || !G || !G.teams) return SC_GX0; const m = G.teams[p.side] && G.teams[p.side].roster[p.ri]; return (m && m.gx) || SC_GX0; };
const scGxN = (p, k) => scGxOf(p)[k] || 0;
// a lucky scarf: from the hour on, its wearer tires this much slower
const scLate = p => { const v = scGxN(p, 'late'); return v && scMinute() >= 60 ? 1 - v : 1; };
function scKitStart(bags) {
  G.bags = [0, 1].map(s => bags && bags[s] ? Object.assign({}, bags[s]) : null);
  G.pots = []; G.tonic = [-1, -1]; G.grease = [-1, -1];
}
// no pressure on side: a Steadying Tonic still working
const scTonic = side => !!G && !!G.tonic && G.tonic[side] > scMinute();
// a sure first touch for side: Boot Grease still working
const scGrease = side => !!G && !!G.grease && !!L && G.grease[side] > L.t;
// side's player on the pitch for roster index ri, or null
const scOnRi = (side, ri) => L.pl.find(p => p.side === side && p.ri === ri && !p.off) || null;
// why side can't give potion id (to roster player ri) now, or '' when it can
function scPotionWhy(side, id, ri) {
  const P = SC_POTIONS[id]; if (!P) return 'No such potion.';
  if (!G || !G.teams || G.over || G.yard) return 'No match.';
  if (!scStopped() || G.so) return 'Only at a stoppage: a whistle, or half time.';
  if (GD.potUsed && GD.potUsed[side]) return 'One potion a stoppage.';
  if (P.one) {
    const p = scOnRi(side, ri); if (!p) return 'Pick a player on the pitch.';
    if (id === 'draught' && p.sta >= .95) return 'They\'re fresh.';
    if (id === 'sccider' && !(GD.ph === 'break' && G.half === 2)) return 'Only at half time.';
    if (id === 'sccider' && p.sta >= .98) return 'They\'re fresh.';
  }
  if (id === 'sctonic' && scTonic(side)) return 'Already steadied.';
  if (id === 'scgrease' && scGrease(side)) return 'Already greased.';
  return '';
}
// side gives potion id (to ri): its effect, the line and the record; the CPU's comes out of its bag here (yours, the page's)
function scPotionGive(side, id, ri, why) {
  const P = SC_POTIONS[id], T = G.teams[side], p = P.one ? scOnRi(side, ri) : null;
  if (id === 'draught') p.sta = Math.min(1, p.sta + P.rest);
  if (id === 'sccider') p.sta = 1;
  if (id === 'sctonic') G.tonic[side] = scMinute() + P.mins;
  if (id === 'scgrease') G.grease[side] = L.t + P.secs;
  if (G.bags[side]) { G.bags[side][id]--; if (G.bags[side][id] <= 0) delete G.bags[side][id]; }
  GD.potUsed = GD.potUsed || [false, false]; GD.potUsed[side] = true;
  G.pots.push({ side, id, ri: p ? ri : -1, min: scMinute(), why: why || '' });
  GD.msg = `${T.name}: ${P.n}${p ? ` for ${p.n}` : ''}${why ? ` (${why})` : ''}.`;
  scEv('potion', P.n, T.name);
}
// your potion now: '' when given (the page takes it out of your bag), or why not
function scPotion(id, ri) { const why = scPotionWhy(GD.you, id, ri); if (why) return why; scPotionGive(GD.you, id, ri); scCommit('potion'); return ''; }
/* what a potion would be worth now, and to whom: [{ id, ri, v, why }] for the potions in bag (a CPU's, or the advice for
   yours). The Draught for the most tired; the Tonic when the pressure is on, or coming; the Cider at half time for the
   most tired; the Grease in a close second half */
function scPotionValues(side, bag) {
  const out = [], T = G.teams[side], on = L.pl.filter(p => p.side === side && !p.off && !scIsGk(p)), lead = G.score[side] - G.score[1 - side], m = scMinute();
  if (!on.length) return out;
  const tired = on.slice().sort((a, b) => a.sta - b.sta)[0];
  if (bag.draught && tired.sta < .55) out.push({ id: 'draught', ri: tired.ri, v: (.65 - tired.sta) * 12, why: `${tired.n} is down to ${Math.round(tired.sta * 100)}%` });
  if (bag.sccider && GD.ph === 'break' && G.half === 2 && tired.sta < .75) out.push({ id: 'sccider', ri: tired.ri, v: (.85 - tired.sta) * 12 + 1, why: `half time, and ${tired.n} is down to ${Math.round(tired.sta * 100)}%` });
  const press = scPressure(side) || (lead < 0 && G.half === 2 && m >= 76) || (scInEt() && !G.so);
  if (bag.sctonic && press) out.push({ id: 'sctonic', ri: -1, v: 5, why: scInEt() ? 'extra time: the nerves' : 'behind late: the nerves' });
  if (bag.scgrease && G.half >= 2 && Math.abs(lead) <= 1 && m >= 55) out.push({ id: 'scgrease', ri: -1, v: 4, why: 'a close game in the second half' });
  return out.filter(o => !scPotionWhy(side, o.id, o.ri)).sort((a, b) => b.v - a.v);
}
// your bench's advice: the potion from your bag worth most now ({ id, ri, why }), or null
function scPotionAdvice(bag) { const o = G && GD && L ? scPotionValues(GD.you, bag || {})[0] : null; return o && o.v >= SC_KIT.take[1] ? { id: o.id, ri: o.ri, why: o.why } : null; }
// the CPU's coach at a stoppage: a Squire now and then whatever comes first; a Knight or an Archmage what's worth it.
// Never yours: your bag is your own, in You play and Manage (and the page's in Watch)
function scCpuPotion() {
  if (!G.bags) return;
  for (const side of [0, 1]) {
    const bag = G.bags[side]; if (!bag || !Object.keys(bag).length || (GD.potUsed && GD.potUsed[side])) continue;
    if (GD.mode !== 'watch' && side === GD.you) continue;
    const vals = scPotionValues(side, bag); if (!vals.length) continue;
    const sk = G.skill[side];
    if (!sk) { if (R() < SC_KIT.squire) scPotionGive(side, vals[0].id, vals[0].ri, vals[0].why); continue; }
    if (vals[0].v >= SC_KIT.take[sk]) scPotionGive(side, vals[0].id, vals[0].ri, vals[0].why);
  }
}
