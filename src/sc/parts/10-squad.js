/* The Hoarfrost Pitch: the bench, stamina and pressure (issue #122, phase 3).
   - Substitutions: three a match a side (SC_SUB.max), from the bench (the roster beyond the eleven), made at a stoppage
     (a whistle, the restart being set up, half time). The player coming on takes the spot, fresh. A player who has come
     off can't come back, and a player sent off can't be replaced: their side plays a man short (scSub says why not).
     The CPU subs by skill at each whistle (scCpuSubs, SC_SUB.cpu): a Squire late and only for the most tired, a Knight
     from the hour for anyone flagging, an Archmage a little earlier and to the best fit on the bench. In You play your
     side's subs are yours: a small card at a whistle (GD.sub) offers your tired players and your bench, and holds the
     game until you make the change or play on. In Watch your side's CPU subs.
   - Stamina (05-live.js): running hard spends it, walking gets it back; a tired player is slower, turns wider, goes in
     late (more fouls) and shoots worse. Half time and the break before extra time give some back.
   - Pressure (scPressure): the last ten minutes for a side behind, extra time, and the shoot-out. It costs a player
     accuracy, shooting and passing, by how little nerve they have. Nerve is the kind's character (SC_NERVE: a lich or a
     zombie doesn't feel it, a goblin does), not one of the nine ratings; gear may add to it (phase 7). */
/* how the formations meet (SC_FORM_EDGE.vs: +1 when the first beats the second, -1 the other way): three forwards and
   wingers stretch a back three (4-3-3 over 3-5-2); five in midfield outnumber four (3-5-2 over 4-4-2); two up front and
   wide midfielders pin a back five and get the crosses in (4-4-2 over 5-3-2); five at the back leave three forwards no
   room (5-3-2 over 4-3-3); 3-5-2 against 5-3-2 is even. The side with the edge makes a little more of its chances (q) and cuts out a few more of the
   other side's passes (cut). Measured in test/realm_pitch_eleven.py: each is the better pick against one. */
const SC_FORM_EDGE = { q: .035, cut: .03, vs: { '4-3-3': { '3-5-2': 1.8, '5-3-2': -.6 }, '3-5-2': { '4-4-2': .4, '4-3-3': -1.8 }, '4-4-2': { '5-3-2': .8, '3-5-2': -.4 }, '5-3-2': { '4-3-3': .6, '4-4-2': -.8 } } };
const scFormEdge = s => { if (!G || !G.teams) return 0; const a = G.teams[s].form, b = G.teams[1 - s].form, E = SC_FORM_EDGE.vs[a]; return E && scOwn(E, b) ? E[b] : 0; };
const SC_SUB = { max: 3, tired: .75, offerEvery: 8,
  // by skill: from which minute, below what stamina, and how many at one whistle
  cpu: [{ from: 65, below: .74, n: 1, fit: false }, { from: 58, below: .77, n: 1, fit: true }, { from: 52, below: .8, n: 2, fit: true }] };
/* stamina runs down by the match minute, whatever the half's length: a second of play is worth more of a minute in a
   short half (and an extra-time minute is shorter still), so the drain is scaled to the default half's seconds a minute */
const scMinSec = () => !G || !G.plen ? 1 : scInEt() ? G.etLen / SC_RULES.etShow : G.plen / SC_RULES.halfShow;
const scStaPace = () => !G || !G.plen ? 1 : (SC_RULES.mins * 60 / SC_RULES.halfShow) / scMinSec();
const SC_PRESS = { last: 10, shot: .14, pass: .035, pen: .1 };
// is side under pressure now? (behind in the last ten minutes, extra time, the shoot-out)
function scPressure(side) {
  if (!G || !G.teams) return false;
  if (G.so || scInEt()) return true;
  return G.half === 2 && G.clock >= G.plen * (1 - SC_PRESS.last / SC_RULES.halfShow) && G.score[side] < G.score[1 - side];
}
// what pressure costs player p now: 0 to 1 (1 - their nerve, under pressure; nothing otherwise)
// (a Steadying Tonic takes it off the side; a captain's armband adds to the wearer's nerve: 14-kit.js)
const scPressK = p => p && scPressure(p.side) && !scTonic(p.side) ? 1 - Math.min(1, (p.nerve == null ? SC_NERVE._ : p.nerve) + scGxN(p, 'nerve')) : 0;

/* ---------- the bench ---------- */
// side's bench: roster indexes not in the eleven and not already used (came off, or sent off)
function scBench(side) {
  const T = G.teams[side], on = new Set(G.lineup[side]), used = new Set(G.subOff[side]);
  return T.roster.map((_, i) => i).filter(i => !on.has(i) && !used.has(i));
}
// a stoppage: the ball is dead and play hasn't restarted
const scStopped = () => !!GD && ['dead', 'set', 'take', 'break'].includes(GD.ph);
/* side brings ri on for the player at spot k. '' when it's done, or why not */
function scSub(side, k, ri, why) {
  if (!G || !G.teams || G.over || G.so) return 'No substitutions now.';
  if (!scIsSide(side) || !Number.isInteger(k) || k < 0 || k >= SC_RULES.side) return 'Bring a player on for one of the eleven.';
  if (!scStopped()) return 'Substitutions are made at a stoppage.';
  if (G.subs[side] >= SC_SUB.max) return `All ${SC_SUB.max} substitutions are used.`;
  const i = side * SC_RULES.side + k, p = L.pl[i];
  // (the rules' list of who has been sent off, and the play's: either way, nobody takes their place)
  if (p.off || G.sent[side].includes(p.ri)) return `${p.n} was sent off: nobody can take their place.`;
  if (!scBench(side).includes(ri)) return 'That player isn\'t on the bench.';
  const m = G.teams[side].roster[ri], was = p.ri;
  G.subOff[side].push(was); G.lineup[side][k] = ri; G.subs[side]++;
  Object.assign(p, { ri, n: m.n, kind: m.kind, num: m.num, r: Object.assign({}, m.r), siz: m.siz, nerve: m.nerve, sta: 1, stun: 0, cd: 0, act: '' });
  G.subLog.push({ side, k, off: was, on: ri, min: scMinute(), why: why || '' });
  scEv('sub', m.n, G.teams[side].roster[was].n);
  // (who came off takes their curse and their own power with them: 13-powers.js)
  scFxNow();
  GD.msg = `A change for ${G.teams[side].name}: ${m.n} on for ${G.teams[side].roster[was].n}.`;
  return '';
}
// the best of side's bench for spot k (by fit for its role, or the freshest legs when fit is off)
function scBenchFor(side, k, fit) {
  const role = SC_FORM[G.teams[side].form][k][1], R0 = G.teams[side].roster;
  let b = -1, bv = -1e9;
  for (const ri of scBench(side)) { const v = fit ? scFit(R0[ri].r, role) : -ri; if (v > bv) { bv = v; b = ri; } }
  return b;
}
// side's tired players now, most tired first: [spot index, stamina]
const scTired = (side, below) => L.pl.map((p, i) => [p, i]).filter(([p]) => p.side === side && !p.off && p.sta < below).sort((a, b) => a[0].sta - b[0].sta).map(([p]) => [p.k, Math.round(p.sta * 100) / 100]);
// the CPU's subs at a whistle, by skill (not your side in You play: those are yours)
function scCpuSubs() {
  for (const s of [0, 1]) {
    if (scYourSubs() && s === GD.you) continue;
    const C = SC_SUB.cpu[G.skill[s]] || SC_SUB.cpu[1];
    if (scMinute() < C.from || G.subs[s] >= SC_SUB.max) continue;
    let n = 0;
    for (const [k] of scTired(s, C.below)) {
      if (n >= C.n || G.subs[s] >= SC_SUB.max) break;
      const ri = scBenchFor(s, k, C.fit); if (ri < 0) break;
      if (!scSub(s, k, ri, 'tired')) n++;
    }
  }
}
// in You play, at a whistle: the card offering your tired players and your bench (at most every few minutes)
function scSubOffer() {
  if (!scYourSubs() || G.over || G.so || G.subs[GD.you] >= SC_SUB.max || !scBench(GD.you).length) return;
  const tired = scTired(GD.you, SC_SUB.tired); if (!tired.length) return;
  if (GD.subAt != null && scMinute() - GD.subAt < SC_SUB.offerEvery) return;
  GD.subAt = scMinute();
  GD.sub = scSubCard();
}
/* the card: the tired, and everyone you could take off (the most tired first, the keeper last), the bench, subs left */
function scSubCard() {
  const s = GD.you, on = L.pl.filter(p => p.side === s && !p.off && !G.sent[s].includes(p.ri)).sort((a, b) => scIsGk(a) - scIsGk(b) || a.sta - b.sta).map(p => [p.k, Math.round(p.sta * 100) / 100]);
  return { tired: scTired(s, SC_SUB.tired), on, bench: scBench(s), left: SC_SUB.max - G.subs[s] };
}
/* your pick on the card: { out: spot index, in: roster index } makes the change (and the card stays up while you have
   subs and a bench, for another); null plays on. '' or why not */
function scSubChoose(o) {
  if (!GD || !GD.sub) return 'No change to make.';
  if (!o) { GD.sub = null; return ''; }
  // (only a player the card offers, and only someone on the bench: an empty pick is nobody, never the keeper)
  if (!Number.isInteger(o.out) || !GD.sub.on.some(([k]) => k === o.out)) return 'Pick a player to take off.';
  if (!Number.isInteger(o.in) || !GD.sub.bench.includes(o.in)) return 'Pick a player from the bench to bring on.';
  const why = scSub(GD.you, o.out, o.in, 'by hand'); if (why) return why;
  scCommit('sub');
  // (the card stays while someone is still tired and there are subs and a bench for them; else it closes)
  const C = scSubCard();
  GD.sub = C.left > 0 && C.bench.length && C.tired.length ? C : null;
  return '';
}
