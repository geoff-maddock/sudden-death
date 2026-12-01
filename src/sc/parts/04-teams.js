/* The Hoarfrost Pitch: teams (issue #122, phase 1). Eleven a side, a keeper and ten.
   Ratings, 1 to 12 (SC_STATS): pace (top speed and getting to it), touch (first touch, dribbling, holding off a
   challenge), pass (accuracy and weight), vision (seeing the run, reading a pass to cut out), shoot (power and aim),
   tackle (winning the ball cleanly), head (crosses, both ends), keep (the keeper's reach, reflexes and handling) and
   stam (how long the legs last). SC_KIND is provisional: one row for every kind until phase 3 gives each kind its own.
   A kind's size (SC_SIZE, 1 for all until then) weighs in a loose ball and a header.
   The formation (SC_FORM) names the eleven spots and where each stands: u, yards up the pitch from its own goal line,
   and v, across (negative on the side's left as it attacks), for the shape out of possession with the ball on
   halfway. 4-4-2 is the only one until phase 3; each spot has its role (keeper, defender, midfielder, forward).
   A team: { name, short, color, light, form, roster: [{ n, kind, num, r, siz }], spot: [11 roster indexes, in the
   formation's order] }. A longer roster sits the rest on the bench (phase 3). */
const SC_STATS = ['pace', 'touch', 'pass', 'vision', 'shoot', 'tackle', 'head', 'keep', 'stam'];
const SC_RCAP = 12;
const SC_KIND = { _: [6, 6, 6, 6, 6, 6, 6, 6, 6] };
const SC_SIZE = { _: 1 };
const SC_ROLES = ['keeper', 'defender', 'midfielder', 'forward'];
// each spot: [name, role, u, v]
const SC_FORM = {
  '4-4-2': [['GK', 'keeper', 1.5, 0], ['LB', 'defender', 26, -21], ['LCB', 'defender', 22, -7], ['RCB', 'defender', 22, 7], ['RB', 'defender', 26, 21],
    ['LM', 'midfielder', 42, -21], ['LCM', 'midfielder', 39, -7], ['RCM', 'midfielder', 39, 7], ['RM', 'midfielder', 42, 21], ['LF', 'forward', 55, -7], ['RF', 'forward', 55, 7]],
};
const SC_FORM0 = '4-4-2';
function scRate(kind) { const k = scOwn(SC_KIND, kind) ? SC_KIND[kind] : SC_KIND._; return Object.fromEntries(SC_STATS.map((s, i) => [s, k[i]])); }
const scSize = kind => scOwn(SC_SIZE, kind) ? SC_SIZE[kind] : SC_SIZE._;
// the two clubs a match uses when the Realm doesn't send its own
const SC_CLUBS = {
  home: { name: 'Rimewatch', short: 'RIM', color: '#3a6ab8', light: '#e2eeff', kinds: ['golem', 'troll', 'dwarf', 'minotaur', 'ogre', 'werewolf', 'vampire', 'witch', 'lich', 'harpy', 'wraith', 'zombie', 'skeleton'] },
  away: { name: 'Visitors', short: 'VIS', color: '#b8443a', light: '#ffe6e0', kinds: ['spider', 'gorgon', 'kobold', 'goblin', 'skeleton', 'elf', 'dwarf', 'troll', 'witch', 'harpy', 'vampire', 'werewolf', 'zombie'] },
};
// a spot list that names eleven different players of the roster
const scSpotOk = (m, n) => Array.isArray(m) && m.length === SC_RULES.side && m.every(i => Number.isInteger(i) && i >= 0 && i < n) && new Set(m).size === m.length;
// a team from { name, short, color, light, form, roster: [{ n, kind, num, r? }] } or { ..., kinds: [11 or more kinds] }
function scTeam(t) {
  t = t || {};
  const src = Array.isArray(t.roster) && t.roster.length >= SC_RULES.side ? t.roster : (t.kinds || SC_CLUBS.home.kinds).map((kind, i) => ({ kind, n: kind[0].toUpperCase() + kind.slice(1), num: i + 1 }));
  const roster = src.map((p, i) => {
    const r = scRate(p.kind), own = p.r || {};
    for (const s of SC_STATS) if (Number.isFinite(own[s])) r[s] = clamp(Math.round(own[s]), 1, SC_RCAP);
    return { n: String(p.n || p.kind || 'Player'), kind: String(p.kind || '_'), num: Number.isInteger(p.num) ? p.num : i + 1, r, siz: scSize(p.kind) };
  });
  const form = scOwn(SC_FORM, t.form) ? t.form : SC_FORM0;
  // (the keeper: the best keeping of the first eleven, the rest in roster order)
  const first = roster.slice(0, SC_RULES.side).map((_, i) => i), gk = first.slice().sort((a, b) => roster[b].r.keep - roster[a].r.keep || a - b)[0];
  let spot = [gk].concat(first.filter(i => i !== gk));
  if (scSpotOk(t.spot, roster.length)) spot = t.spot.slice();
  return { name: String(t.name || 'Club'), short: String(t.short || 'CLB'), color: t.color || '#888', light: t.light || '#eee', form, roster, spot };
}
