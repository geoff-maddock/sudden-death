/* The Hoarfrost Pitch: teams (issue #122, phase 1). Eleven a side, a keeper and ten.
   Ratings, 1 to 12 (SC_STATS): pace (top speed and getting to it), touch (first touch, dribbling, holding off a
   challenge), pass (accuracy and weight), vision (seeing the run, reading a pass to cut out), shoot (power and aim),
   tackle (winning the ball cleanly), head (crosses, both ends), keep (the keeper's reach, reflexes and handling) and
   stam (how long the legs last). SC_KIND has a row for every league kind (phase 3; the superstars add theirs in phase
   9), each with a character: an ogre wins every header and tires, an elf sees every pass, a goblin is quick and slight,
   a golem or a spider in goal, a zombie runs all day. A kind's size (SC_SIZE) weighs in a loose ball and a header, and
   its nerve (SC_NERVE, 0 to 1: not one of the nine) is how little pressure costs it (10-squad.js).
   The formation (SC_FORM) names the eleven spots and where each stands: u, yards up the pitch from its own goal line,
   and v, across (negative on the side's left as it attacks), for the shape out of possession with the ball on
   halfway, and how much further a wing-back pushes on in possession (push). 4-4-2, 4-3-3, 3-5-2 and 5-3-2; each spot
   has its role (keeper, defender, midfielder, forward), and scFit says how well ratings suit a role.
   A team: { name, short, color, light, form, roster: [{ n, kind, num, r, siz }], spot: [11 roster indexes, in the
   formation's order] }. A longer roster sits the rest on the bench (phase 3). */
const SC_STATS = ['pace', 'touch', 'pass', 'vision', 'shoot', 'tackle', 'head', 'keep', 'stam'];
const SC_RCAP = 12;
//              pace touch pass vision shoot tackle head keep stam
const SC_KIND = { _: [6, 6, 6, 6, 6, 6, 6, 6, 6],
  goblin: [9, 8, 6, 6, 6, 4, 3, 4, 7], kobold: [8, 7, 6, 6, 7, 5, 4, 5, 6], werewolf: [9, 6, 5, 5, 7, 7, 6, 4, 9], dwarf: [4, 7, 7, 6, 6, 8, 5, 6, 8],
  ogre: [4, 3, 3, 3, 6, 7, 11, 5, 3], minotaur: [7, 5, 4, 4, 8, 8, 8, 4, 6], troll: [4, 4, 4, 4, 5, 9, 8, 6, 7], golem: [2, 5, 4, 5, 3, 7, 7, 11, 8],
  harpy: [11, 6, 6, 6, 6, 4, 9, 4, 6], elf: [8, 8, 10, 11, 7, 4, 4, 5, 6], wraith: [8, 9, 7, 7, 7, 5, 4, 6, 6], vampire: [8, 7, 7, 7, 8, 6, 6, 5, 7],
  lich: [4, 6, 9, 8, 8, 4, 4, 9, 5], zombie: [3, 4, 3, 3, 5, 7, 6, 5, 11], gorgon: [6, 6, 7, 7, 8, 6, 5, 7, 6], spider: [7, 7, 7, 7, 5, 8, 4, 10, 6],
  skeleton: [7, 6, 6, 6, 6, 6, 5, 6, 6], witch: [6, 7, 8, 8, 8, 4, 4, 6, 5] };
const SC_SIZE = { _: 1, goblin: .8, kobold: .8, werewolf: 1.05, dwarf: 1, ogre: 1.5, minotaur: 1.25, troll: 1.3, golem: 1.4, harpy: .9, elf: .85, wraith: .9, vampire: 1, lich: 1, zombie: 1.1, gorgon: 1, spider: 1, skeleton: .9, witch: .9 };
const SC_NERVE = { _: .5, goblin: .3, kobold: .35, werewolf: .5, dwarf: .7, ogre: .4, minotaur: .5, troll: .6, golem: .8, harpy: .4, elf: .6, wraith: .7, vampire: .7, lich: .9, zombie: .9, gorgon: .7, spider: .6, skeleton: .5, witch: .5 };
const SC_ROLES = ['keeper', 'defender', 'midfielder', 'forward'];
// each spot: [name, role, u, v, push (a wing-back's extra in possession)]
const SC_FORM = {
  '4-4-2': [['GK', 'keeper', 1.5, 0], ['LB', 'defender', 26, -21], ['LCB', 'defender', 22, -7], ['RCB', 'defender', 22, 7], ['RB', 'defender', 26, 21],
    ['LM', 'midfielder', 42, -21], ['LCM', 'midfielder', 39, -7], ['RCM', 'midfielder', 39, 7], ['RM', 'midfielder', 42, 21], ['LF', 'forward', 55, -7], ['RF', 'forward', 55, 7]],
  '4-3-3': [['GK', 'keeper', 1.5, 0], ['LB', 'defender', 26, -21], ['LCB', 'defender', 22, -7], ['RCB', 'defender', 22, 7], ['RB', 'defender', 26, 21],
    ['LCM', 'midfielder', 40, -12], ['CM', 'midfielder', 36, 0], ['RCM', 'midfielder', 40, 12], ['LW', 'forward', 54, -21], ['ST', 'forward', 57, 0], ['RW', 'forward', 54, 21]],
  '3-5-2': [['GK', 'keeper', 1.5, 0], ['LCB', 'defender', 23, -13], ['CB', 'defender', 20, 0], ['RCB', 'defender', 23, 13],
    ['LWB', 'midfielder', 38, -25], ['LCM', 'midfielder', 40, -9], ['CM', 'midfielder', 35, 0], ['RCM', 'midfielder', 40, 9], ['RWB', 'midfielder', 38, 25], ['LF', 'forward', 56, -7], ['RF', 'forward', 56, 7]],
  '5-3-2': [['GK', 'keeper', 1.5, 0], ['LWB', 'defender', 28, -25, 10], ['LCB', 'defender', 21, -12], ['CB', 'defender', 19, 0], ['RCB', 'defender', 21, 12], ['RWB', 'defender', 28, 25, 10],
    ['LCM', 'midfielder', 40, -10], ['CM', 'midfielder', 37, 0], ['RCM', 'midfielder', 40, 10], ['LF', 'forward', 55, -7], ['RF', 'forward', 55, 7]],
};
// how well ratings r suit a role (higher is better; on the same scale for every role)
const scFit = (r, role) => role === 'keeper' ? r.keep * 3 + r.head * .4 + r.vision * .3 - r.pace * .2 : role === 'defender' ? r.tackle * 1.6 + r.head + r.vision * .5 + r.pace * .5
  : role === 'midfielder' ? r.pass * 1.4 + r.vision * 1.1 + r.touch * .7 + r.stam * .4 : r.shoot * 1.5 + r.pace * .8 + r.touch * .7 + r.head * .4;
const scNerve = kind => scOwn(SC_NERVE, kind) ? SC_NERVE[kind] : SC_NERVE._;
const SC_FORM0 = '4-4-2';
function scRate(kind) { const k = scOwn(SC_KIND, kind) ? SC_KIND[kind] : SC_KIND._; return Object.fromEntries(SC_STATS.map((s, i) => [s, k[i]])); }
const scSize = kind => scOwn(SC_SIZE, kind) ? SC_SIZE[kind] : SC_SIZE._;
// the two clubs a match uses when the Realm doesn't send its own
const SC_CLUBS = {
  home: { name: 'Rimewatch', short: 'RIM', color: '#3a6ab8', light: '#e2eeff', kinds: ['golem', 'troll', 'dwarf', 'minotaur', 'ogre', 'werewolf', 'vampire', 'witch', 'gorgon', 'harpy', 'wraith', 'zombie', 'skeleton'] },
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
    // (the pair of powers each brings, 13-powers.js: as given, null for none, else the pair the name picks)
    const n = String(p.n || p.kind || 'Player');
    return { n, kind: String(p.kind || '_'), num: Number.isInteger(p.num) ? p.num : i + 1, r, siz: scSize(p.kind), nerve: Number.isFinite(p.nerve) ? clamp(p.nerve, 0, 1) : scNerve(p.kind), pw: p.pw !== undefined && scPwOk(p.pw) ? scPwNorm(p.pw) : scPwByName(n),
      // (a piece of gear: its name, and the effects the engine reads, 14-kit.js; the ratings above are the player's own)
      ...(p.gear && typeof p.gear === 'object' ? { gear: String(p.gear.name || p.gear.id || ''), gid: String(p.gear.id || ''), gx: scGx(p.gear.fx) } : {}),
      // (an ultimate of their own: 16-umbral.js)
      ...(typeof p.ult === 'string' ? { ult: p.ult } : {}) };
  });
  const form = scOwn(SC_FORM, t.form) ? t.form : SC_FORM0;
  // (left to the coach: the first eleven by role, the keeper first, then the defenders, the midfield and the forwards,
  // each spot the best fit left; the rest of the roster is the bench)
  let spot = scSpotOk(t.spot, roster.length) ? t.spot.slice() : scAutoSpots(roster, form);
  // (shade: an Umbral side, drawn in shadow: 16-umbral.js)
  return Object.assign({ name: String(t.name || 'Club'), short: String(t.short || 'CLB'), color: t.color || '#888', light: t.light || '#eee', form, roster, spot }, typeof t.tac === 'string' ? { tac: t.tac } : {}, t.shade ? { shade: 1 } : {});
}
// the coach's eleven for formation form from the first eleven of a roster: spot indexes in the formation's order
function scAutoSpots(roster, form) {
  const F = SC_FORM[scOwn(SC_FORM, form) ? form : SC_FORM0], left = new Set(roster.slice(0, SC_RULES.side).map((_, i) => i)), spot = [];
  for (const role of SC_ROLES) F.forEach(([, rl], k) => { if (rl !== role) return; let b = -1, bv = -1e9; for (const i of left) { const v = scFit(roster[i].r, role); if (v > bv) { bv = v; b = i; } } spot[k] = b; left.delete(b); });
  return spot;
}
